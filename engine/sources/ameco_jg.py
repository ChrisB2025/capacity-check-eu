"""AMECO, the European Commission's macroeconomic database, for the Job
Guarantee modeller.

Three series from chapter 1 (population and employment):

- ``ZNAWRU``: the NAWRU, the unemployment rate the Commission's common method
  treats as consistent with stable wage growth. It feeds the potential output
  and structural balance estimates behind the EU fiscal rules;
- ``ZUTN``: the unemployment rate (Eurostat definition), for comparison;
- ``NLTN``: the labour force, to turn the NAWRU into a number of people.

Kept with the Job Guarantee loaders (``fetch --group jg``) and written as
``data/processed/jg_ameco.parquet``. The raw file is the Commission's zip,
unedited. The edition is the file's Last-Modified date, read before
downloading, so a new AMECO release is a new raw file. Reuse of Commission
data: Commission Decision 2011/833/EU (attribution).
"""

from __future__ import annotations

import io
import zipfile
from email.utils import parsedate_to_datetime

import pandas as pd

from engine.sources import eurostat
from engine.sources._common import (
    EU27,
    SourceError,
    download,
    http_session,
    record,
    write_parquet,
)
from engine.sources.oecd_jg import FROM_ISO3

PUBLISHER = "European Commission, DG ECFIN (AMECO)"
LICENCE = "Commission Decision 2011/833/EU (reuse with attribution)"
URL = "https://ec.europa.eu/economy_finance/db_indicators/ameco/documents/ameco1.zip"
SERIES = {"ZNAWRU": "nawru", "ZUTN": "unemployment_rate", "NLTN": "labour_force"}
FIRST_YEAR = 2009
# AMECO uses ISO 3166 alpha-3 codes, except ROM for Romania.
CODES = {**FROM_ISO3, "ROM": "RO"}


def _edition() -> str:
    resp = http_session().head(URL, timeout=60, allow_redirects=True)
    if resp.status_code != 200 or "Last-Modified" not in resp.headers:
        raise SourceError(f"ameco: no Last-Modified from {URL}")
    return parsedate_to_datetime(resp.headers["Last-Modified"]).date().isoformat()


def parse(raw: bytes, release_year: int) -> pd.DataFrame:
    """The three series for the 27 states, long: geo, series, year, value.
    Years from the release year on are the Commission's forecast, flagged
    ``f``."""
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        name = next(n for n in zf.namelist() if n.upper().endswith(".TXT"))
        text = zf.read(name).decode("utf-8", errors="replace")
    df = pd.read_csv(io.StringIO(text), sep=";", dtype=str, keep_default_na=False)
    df = df.loc[:, [c for c in df.columns if c and not c.startswith("Unnamed")]]
    parts = df["CODE"].str.split(".", expand=True)
    df = df.assign(iso3=parts[0], code=parts[5])
    df = df[df["code"].isin(SERIES) & df["iso3"].isin(CODES)]
    years = [c for c in df.columns if c.strip().isdigit()]
    long = df.melt(
        id_vars=["iso3", "code", "UNIT"], value_vars=years, var_name="year"
    ).assign(
        geo=lambda d: d["iso3"].map(CODES),
        series=lambda d: d["code"].map(SERIES),
        year=lambda d: d["year"].str.strip().astype(int),
        obs_value=lambda d: pd.to_numeric(
            d["value"].str.strip().replace({"NA": None, "": None}), errors="coerce"
        ),
        unit=lambda d: d["UNIT"].str.strip(),
    )
    long = long[long["year"] >= FIRST_YEAR].dropna(subset=["obs_value"])
    long = long.assign(
        obs_flag=["f" if y >= release_year else "" for y in long["year"]]
    )
    cols = ["geo", "series", "unit", "year", "obs_value", "obs_flag"]
    return long[cols].reset_index(drop=True)


def nawru(force=False) -> eurostat.Result:
    edition = _edition()
    raw = download("jg_ameco", URL, "ameco1", edition, "zip", force=force)
    df = parse(raw.path.read_bytes(), int(edition[:4]))
    if df.empty:
        raise SourceError("ameco: no rows for the 27 states")
    missing = sorted(set(EU27) - set(df.loc[df["series"] == "nawru", "geo"]))
    last = int(df.loc[df["series"] == "nawru", "year"].max())
    note = (
        f"EU27, ZNAWRU ZUTN NLTN, {FIRST_YEAR} to {last}"
        f" (from {edition[:4]} forecast, flag f)"
    )
    record(raw, PUBLISHER, LICENCE, note)
    out = write_parquet(df, "jg_ameco", [raw], filter=note)
    return eurostat.Result(raw, str(out), {"rows": len(df), "missing": missing})
