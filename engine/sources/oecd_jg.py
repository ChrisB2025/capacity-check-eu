"""OECD tax and benefit data for the Job Guarantee modeller.

Net replacement rates (``DSD_TAXBEN_NRR@DF_NRR``): net household income
while unemployed, as a share of net income in the previous job, for a single
person without children, by month of unemployment, from the OECD
tax-benefit model. It covers all 27 member states. The modeller uses it for
the benefits a participant stops receiving on taking a place.

Kept with the Job Guarantee loaders (``fetch --group jg``) and written as
``data/processed/jg_oecd_nrr.parquet``. The raw file is the publisher's CSV,
unedited. OECD data are licensed CC BY 4.0. The OECD API has no edition date
the loader can read cheaply, so the raw file is reused until fetched again
with ``--force``.
"""

from __future__ import annotations

import pandas as pd

from engine.sources import eurostat
from engine.sources._common import EU27, SourceError, download, record, write_parquet

PUBLISHER = "OECD"
LICENCE = "CC BY 4.0 (OECD terms and conditions, data)"
API = "https://sdmx.oecd.org/public/rest/data"
NRR_FLOW = "OECD.ELS.JAI,DSD_TAXBEN_NRR@DF_NRR,"
FIRST_YEAR = 2015

# Eurostat's two-letter codes against the OECD's three-letter ones.
ISO3 = {
    "AT": "AUT", "BE": "BEL", "BG": "BGR", "CY": "CYP", "CZ": "CZE", "DE": "DEU",
    "DK": "DNK", "EE": "EST", "EL": "GRC", "ES": "ESP", "FI": "FIN", "FR": "FRA",
    "HR": "HRV", "HU": "HUN", "IE": "IRL", "IT": "ITA", "LT": "LTU", "LU": "LUX",
    "LV": "LVA", "MT": "MLT", "NL": "NLD", "PL": "POL", "PT": "PRT", "RO": "ROU",
    "SE": "SWE", "SI": "SVN", "SK": "SVK",
}  # fmt: skip
FROM_ISO3 = {v: k for k, v in ISO3.items()}


def nrr(force=False) -> eurostat.Result:
    """Net replacement rates in unemployment, single person, no children,
    previous earnings at 67% of the average wage and at the minimum wage,
    with and without social assistance, without housing benefit."""
    areas = "+".join(ISO3[g] for g in EU27)
    key = f"{areas}.NHIDU..S_C0..AW67+MINW...YES+NO.NO.A"
    raw = download(
        "jg_oecd_nrr",
        f"{API}/{NRR_FLOW}/{key}",
        "oecd_taxben_nrr",
        "dataflow-1.0",
        "csv",
        params={"startPeriod": str(FIRST_YEAR), "format": "csvfile"},
        force=force,
    )
    df = pd.read_csv(raw.path, dtype=str, keep_default_na=False)
    df.columns = [c.lower() for c in df.columns]
    df = df.assign(
        geo=df["ref_area"].map(FROM_ISO3),
        year=df["time_period"].astype(int),
        month=df["unemp_duration"].str.removeprefix("M").astype(int),
        obs_value=pd.to_numeric(df["obs_value"].replace("", None), errors="coerce"),
        obs_flag="",
    )
    df = df[
        [
            "geo",
            "measure",
            "unit_measure",
            "income_prev",
            "soc_ass_benefit",
            "house_benefit",
            "month",
            "year",
            "obs_value",
            "obs_flag",
            "obs_status",
        ]
    ].dropna(subset=["geo"])
    if df.empty:
        raise SourceError("oecd nrr: no rows")
    missing = sorted(set(EU27) - set(df["geo"]))
    latest = df.groupby("geo")["year"].max()
    note = "latest year " + ", ".join(
        f"{y}: {', '.join(sorted(latest[latest == y].index))}"
        for y in sorted(latest.unique())
    )
    record(raw, PUBLISHER, LICENCE, f"EU27, single no children, from 2015; {note}")
    out = write_parquet(
        df, "jg_oecd_nrr", [raw], filter="EU27, S_C0, AW67 and MINW, from 2015"
    )
    return eurostat.Result(raw, str(out), {"rows": len(df), "missing": missing})
