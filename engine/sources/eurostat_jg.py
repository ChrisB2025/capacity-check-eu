"""Eurostat sources for the Job Guarantee modeller.

Kept apart from ``engine.sources.eurostat`` on purpose: every file here is
written as ``data/processed/jg_<name>.parquet`` and every raw download is
labelled with its own dataset name, so nothing the capacity check reads can
change when these are fetched. ``python -m engine fetch --group jg`` runs
them; a plain ``fetch`` does not.

Each loader keeps the 27 member states plus Eurostat's EU and euro area
aggregates, from 2009 where the series allows (for the backcast), and records
the raw file in ``data/checksums.txt`` and ``docs/data-register.md``.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable

import pandas as pd

from engine.sources import eurostat
from engine.sources._common import (
    EU27,
    RAW_DIR,
    RawFile,
    SourceError,
    record,
    sha256_file,
    write_parquet,
)

PUBLISHER = eurostat.PUBLISHER
LICENCE = eurostat.LICENCE
AGGREGATES = ("EU27_2020", "EA21")
GEOS = EU27 + AGGREGATES
FIRST_YEAR = 2009


def _filtered(df: pd.DataFrame, regions: bool = False, **eq) -> pd.DataFrame:
    geo = df["geo"].astype(str)
    if regions:  # NUTS 2 regions of the member states
        keep = (geo.str.len() == 4) & geo.str[:2].isin(EU27)
    else:
        keep = geo.isin(GEOS)
    for col, allowed in eq.items():
        allowed = (allowed,) if isinstance(allowed, str) else allowed
        keep &= df[col].isin(allowed)
    return df[keep]


def _annual(df: pd.DataFrame, first: int = FIRST_YEAR) -> pd.DataFrame:
    df = df.assign(year=df.pop("time_period").astype(int)).drop(columns=["freq"])
    return df[df["year"] >= first]


def _load(
    code: str,
    force: bool,
    *,
    sdmx_key: str = "",
    filters: dict | None = None,
    first: int = FIRST_YEAR,
    annual: bool = True,
    label: str | None = None,
    note: str = "",
    regions: bool = False,
) -> eurostat.Result:
    """Fetch, filter, record and write ``jg_<code>.parquet``."""
    dataset = label or code
    raw = eurostat.fetch(
        f"jg_{code}",
        code,
        dataset=dataset,
        sdmx_key=sdmx_key,
        params={"startPeriod": str(first)} if annual else None,
        force=force,
    )
    df = eurostat.read_sdmx_csv(raw.path)
    df = _filtered(df, regions, **(filters or {}))
    if annual:
        df = _annual(df, first)
    if df.empty:
        raise SourceError(f"{code}: no rows left after filtering")
    missing = sorted(set(EU27) - set(df["geo"].astype(str).str[:2]))
    flags = eurostat.flag_summary(df)
    record(raw, PUBLISHER, LICENCE, f"{note or 'EU27 and aggregates'}: {flags}")
    out = write_parquet(df, f"jg_{code}", [raw], filter=note or "EU27 and aggregates")
    return eurostat.Result(raw, str(out), {"rows": len(df), "missing": missing})


# Who is available for work ----------------------------------------------------


def slack(force=False):
    """Labour market slack: unemployed, underemployed part-timers, available
    but not seeking, seeking but not available; by age; thousands and % of
    the extended labour force."""
    return _load(
        "lfsi_sla_a",
        force,
        filters={"sex": "T", "unit": ("THS_PER", "PC_ELF")},
        note="sex T, THS_PER and PC_ELF, from 2009",
    )


def long_term(force=False):
    """Long-term (12 months or more) and very long-term unemployment."""
    return _load(
        "une_ltu_a",
        force,
        filters={"sex": "T", "age": "Y15-74", "unit": ("THS_PER", "PC_ACT")},
        note="sex T, ages 15 to 74, from 2009",
    )


def durations(force=False):
    """Unemployment by duration band, for the 6 to 11 months group."""
    return _load(
        "lfsa_ugad",
        force,
        filters={"sex": "T", "age": ("Y15-74", "Y15-24")},
        note="sex T, ages 15 to 74 and 15 to 24, from 2009",
    )


def benefit_coverage(force=False):
    """Share of the unemployed receiving benefits, by duration."""
    return _load(
        "lfsa_ugadra",
        force,
        filters={"sex": "T", "age": "Y15-74"},
        first=2015,
        note="sex T, ages 15 to 74, from 2015",
    )


def slack_education(force=False):
    """Slack groups other than the unemployed, by education level."""
    return _load(
        "lfsa_sup_edu",
        force,
        filters={"sex": "T", "age": "Y15-74", "unit": "THS_PER"},
        note="sex T, ages 15 to 74, thousands, from 2009",
    )


def unemployed_education(force=False):
    """Unemployed by education level."""
    return _load(
        "une_educ_a",
        force,
        filters={"sex": "T", "age": "Y15-74", "unit": "THS_PER"},
        note="sex T, ages 15 to 74, thousands, from 2009",
    )


def hours(force=False):
    """Usual weekly hours of full-time and part-time workers."""
    return _load(
        "lfsa_ewhun2",
        force,
        sdmx_key="A.TOTAL.EMP.FT+PT.Y_GE15.T.HR.",
        note="all industries, employed, FT and PT, age 15+, from 2009",
    )


def neet(force=False):
    """Young people aged 15 to 29 neither in employment nor in education."""
    return _load(
        "edat_lfse_20",
        force,
        sdmx_key="A.T.Y15-29.NO_FE_NO_NFE.NEMP.PC.",
        note="NEET rate, ages 15 to 29, from 2009",
    )


def youth_employment(force=False):
    """Employment of 15 to 24 year olds in information and communication (J)
    and professional services (M), the industries the ECB names as exposed."""
    return _load(
        "lfsa_egan2",
        force,
        sdmx_key="A.THS_PER.T.Y15-24+Y15-74.J+M+TOTAL.",
        note="J, M and all industries, ages 15 to 24 and 15 to 74, from 2009",
    )


def vacancies(force=False):
    """Job vacancy counts, read from the vacancy file the capacity check
    already holds (no new download, so its checksum is unchanged)."""
    held = sorted(RAW_DIR.glob("jvs-q-nace2_*.csv.gz"))
    if not held:
        raise SourceError("jvs_q_nace2 raw file not held: fetch the capacity data")
    path = held[-1]
    stem = path.name.removesuffix(".csv.gz")
    _, edition, day = stem.split("_")
    raw = RawFile(
        "jvs_q_nace2",
        "jvs_q_nace2",
        edition,
        f"{eurostat.API}/data/jvs_q_nace2",
        dt.datetime.strptime(day, "%Y%m%d").date().isoformat(),
        path,
        sha256_file(path),
    )
    df = eurostat.read_sdmx_csv(path)
    df = _filtered(df, indic_em="JOBVAC", nace_r2="B-S")
    df = df.drop(columns=["freq"]).rename(columns={"time_period": "period"})
    out = write_parquet(
        df, "jg_jvs_q_nace2", [raw], filter="JOBVAC, B-S, both size classes"
    )
    return eurostat.Result(raw, str(out), {"rows": len(df)})


# Wages, taxes, benefits and the public accounts -----------------------------


def minimum_wages(force=False):
    """Statutory minimum wages, twice a year (1 January and 1 July)."""
    return _load(
        "earn_mw_cur",
        force,
        filters={"currency": ("EUR", "NAC")},
        annual=False,
        note="EUR and national currency, every half-year",
    )


def minimum_wage_ratio(force=False):
    """Minimum wage as a share of median and mean monthly earnings."""
    return _load(
        "earn_mw_avgr2",
        force,
        first=2015,
        note="from 2015",
    )


def median_earnings(force=False):
    """Median hourly earnings, Structure of Earnings Survey (four-yearly)."""
    return _load(
        "earn_ses_pub2s",
        force,
        filters={"sex": "T"},
        first=2014,
        note="sex T, firms with 10 or more employees",
    )


def net_earnings(force=False):
    """Gross and net earnings, tax and contributions, by household type."""
    return _load(
        "earn_nt_net",
        force,
        filters={"currency": ("EUR", "NAC")},
        first=2015,
        note="EUR and national currency, from 2015",
    )


def tax_wedge(force=False):
    """Tax wedge on labour costs for a low-wage earner."""
    return _load("earn_nt_taxwedge", force, first=2015, note="from 2015")


def social_spending(force=False):
    """ESSPROS spending on the unemployment and social exclusion functions."""
    return _load(
        "spr_exp_func",
        force,
        filters={"spfunc": ("UNE", "EXCL", "TOTAL"), "unit": ("MIO_EUR", "PC_GDP")},
        first=2015,
        note="UNE, EXCL and TOTAL, million EUR and % of GDP, from 2015",
    )


def deficit_debt(force=False):
    """Government deficit and debt (excessive deficit procedure notification)."""
    return _load(
        "gov_10dd_edpt1",
        force,
        filters={
            "sector": "S13",
            "na_item": ("B9", "GD", "B1GQ"),
            "unit": ("PC_GDP", "MIO_EUR"),
        },
        note="general government, B9 GD B1GQ, from 2009",
    )


def national_accounts(force=False):
    """GDP and its parts the costing needs (household consumption,
    compensation of employees, taxes on products), current prices. Saved
    under its own label so the capacity check's GDP file is untouched."""
    return _load(
        "nama_10_gdp",
        force,
        sdmx_key="A.CP_MEUR.B1GQ+P31_S14+D1+D11+D12+D21X31+D2X3.",
        label="nama_10_gdp_jg",
        note="B1GQ P31_S14 D1 D11 D12 D21X31 D2X3, million EUR, from 2009",
    )


def poverty_line(force=False):
    """At-risk-of-poverty threshold for a single adult (60% of median)."""
    return _load(
        "ilc_li01",
        force,
        filters={"hhcomp": "A1", "rskpovth": "B_60", "unit": ("EUR", "NAC")},
        first=2015,
        note="single adult, 60% of median, from 2015",
    )


def low_wage_share(force=False):
    """Low-wage earners (under two thirds of the national median gross hourly
    earnings) as a share of employees, Structure of Earnings Survey."""
    return _load(
        "earn_ses_pub1s",
        force,
        filters={"sex": "T", "sizeclas": "GE10"},
        first=2014,
        note="sex T, firms with 10 or more employees",
    )


def low_wage_by_activity(force=False):
    """Low-wage earners as a share of employees, by NACE section."""
    return _load(
        "earn_ses_pub1n",
        force,
        filters={"sizeclas": "GE10"},
        first=2014,
        note="firms with 10 or more employees, by NACE section",
    )


def ltu_regions(force=False):
    """Long-term unemployment (12 months or more) by NUTS 2 region (NUTS
    2024): rate in the active population and thousands of people."""
    return _load(
        "lfst_r_lfu2ltu",
        force,
        sdmx_key="A.TOTAL.T.Y15-74.PC_ACT+THS_PER.",
        filters={"isced11": "TOTAL", "sex": "T", "age": "Y15-74"},
        first=2015,
        note="NUTS 2 regions of the member states, ages 15 to 74",
        regions=True,
    )


def loaders(force: bool) -> dict[str, Callable[[], object]]:
    return {
        "jg_lfsi_sla_a": lambda: slack(force),
        "jg_une_ltu_a": lambda: long_term(force),
        "jg_lfsa_ugad": lambda: durations(force),
        "jg_lfsa_ugadra": lambda: benefit_coverage(force),
        "jg_lfsa_sup_edu": lambda: slack_education(force),
        "jg_une_educ_a": lambda: unemployed_education(force),
        "jg_lfsa_ewhun2": lambda: hours(force),
        "jg_edat_lfse_20": lambda: neet(force),
        "jg_lfsa_egan2": lambda: youth_employment(force),
        "jg_jvs_q_nace2": lambda: vacancies(force),
        "jg_earn_mw_cur": lambda: minimum_wages(force),
        "jg_earn_mw_avgr2": lambda: minimum_wage_ratio(force),
        "jg_earn_ses_pub2s": lambda: median_earnings(force),
        "jg_earn_nt_net": lambda: net_earnings(force),
        "jg_earn_nt_taxwedge": lambda: tax_wedge(force),
        "jg_spr_exp_func": lambda: social_spending(force),
        "jg_gov_10dd_edpt1": lambda: deficit_debt(force),
        "jg_nama_10_gdp": lambda: national_accounts(force),
        "jg_ilc_li01": lambda: poverty_line(force),
        "jg_earn_ses_pub1s": lambda: low_wage_share(force),
        "jg_earn_ses_pub1n": lambda: low_wage_by_activity(force),
        "jg_lfst_r_lfu2ltu": lambda: ltu_regions(force),
        "jg_oecd_nrr": lambda: _oecd_nrr(force),
        "jg_ameco": lambda: _ameco(force),
    }


def _oecd_nrr(force: bool):
    from engine.sources import oecd_jg

    return oecd_jg.nrr(force)


def _ameco(force: bool):
    from engine.sources import ameco_jg

    return ameco_jg.nawru(force)
