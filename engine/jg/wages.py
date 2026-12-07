"""The wage a Job Guarantee place pays, per member state, in euros a year.

Three options (``JGParams.wage``):

- ``minimum``: the national statutory minimum wage, twelve times the monthly
  rate Eurostat publishes (it already folds in a 13th or 14th month where
  one is paid). Austria, Denmark, Finland, Italy and Sweden have no
  statutory minimum; there the wage is the share of the median set by the
  ``wage_no_minimum`` assumption.
- ``median60``: 60% of the median full-time wage in every state, the
  reference value named in the Adequate Minimum Wages Directive.
- ``median_share``: a share of the median the reader chooses.

The median comes from the Structure of Earnings Survey (2022, firms of ten
or more), uprated to the run's year by the growth of wages and salaries per
person in work in the national accounts, and made annual with each state's
usual full-time hours.
"""

from __future__ import annotations

import pandas as pd

from engine.jg import assumptions, data
from engine.jg.params import JGParams

SES_YEAR = 2022
WEEKS = 52.0
THOUSAND = 1000.0
MILLION = 1e6


def _lookups() -> dict[str, data.Lookup]:
    return {
        "mw": data.lookup(
            "earn_mw_cur",
            (
                "geo",
                "currency",
                "time_period",
            ),
        ),
        "ses": data.lookup(
            "earn_ses_pub2s",
            (
                "geo",
                "sizeclas",
                "sex",
                "unit",
                "year",
            ),
        ),
        "na": data.lookup(
            "nama_10_gdp",
            (
                "geo",
                "na_item",
                "unit",
                "year",
            ),
        ),
        "emp": data.lookup(
            "lfsa_egan2",
            (
                "geo",
                "age",
                "nace_r2",
                "year",
            ),
        ),
        "hours": data.lookup(
            "lfsa_ewhun2",
            (
                "geo",
                "worktime",
                "year",
            ),
        ),
        "ratio": data.lookup(
            "earn_mw_avgr2",
            (
                "geo",
                "indic_se",
                "nace_r2",
                "year",
            ),
        ),
    }


def _num(v) -> float | None:
    return None if data.is_missing(v) else float(v)


def minimum_monthly(lk, geo: str, year: int) -> tuple[float | None, str]:
    """Mean of the year's two half-yearly values, in euros a month."""
    vals = [lk["mw"].get(geo=geo, currency="EUR", time_period=f"{year}-S{h}")
            for h in (1, 2)]  # fmt: skip
    vals = [v for v in vals if not data.is_missing(v)]
    if not vals:
        return None, ""
    return sum(vals) / len(vals), f"{year}"


def median_annual(lk, geo: str, year: int) -> dict:
    """Median full-time gross wage a year, uprated from the 2022 survey."""
    hourly = lk["ses"].get(geo=geo, sizeclas="GE10", sex="T", unit="EUR", year=SES_YEAR)
    hours = lk["hours"].get(geo=geo, worktime="FT", year=year)

    def per_worker(y):
        d11 = lk["na"].get(geo=geo, na_item="D11", unit="CP_MEUR", year=y)
        emp = lk["emp"].get(geo=geo, age="Y15-74", nace_r2="TOTAL", year=y)
        if data.is_missing(d11) or data.is_missing(emp) or not emp:
            return None
        return d11 * MILLION / (emp * THOUSAND)

    now, then = per_worker(year), per_worker(SES_YEAR)
    uprating = now / then if now and then else None
    out = {
        "median_hourly_2022": _num(hourly),
        "uprating": uprating,
        "fulltime_hours": _num(hours),
        "median_annual": None,
    }
    if None not in (out["median_hourly_2022"], uprating, out["fulltime_hours"]):
        out["median_annual"] = (
            out["median_hourly_2022"] * uprating * out["fulltime_hours"] * WEEKS
        )
    return out


def wages_table(params: JGParams, lk=None) -> pd.DataFrame:
    lk = lk or _lookups()
    fallback = float(assumptions.get("wage_no_minimum").value)
    rows = []
    for geo in params.countries:
        mw, mw_year = minimum_monthly(lk, geo, params.year)
        med = median_annual(lk, geo, params.year)
        ratio = lk["ratio"].get(
            geo=geo, indic_se="MMW_MED_ME_PP", nace_r2="B-S", year=params.year
        )
        mw_annual = None if mw is None else mw * 12
        if params.wage == "minimum" and mw_annual is not None:
            wage, basis = mw_annual, "statutory minimum wage"
        elif params.wage == "minimum":
            share = fallback
            wage = (
                None if med["median_annual"] is None else share * med["median_annual"]
            )
            basis = f"{share:.0%} of the median (no statutory minimum)"
        else:
            share = 0.6 if params.wage == "median60" else params.wage_share
            wage = (
                None if med["median_annual"] is None else share * med["median_annual"]
            )
            basis = f"{share:.0%} of the median"
        rows.append(
            {
                "country": geo,
                "name": data.name(geo),
                "wage_annual": wage,
                "wage_monthly": None if wage is None else wage / 12,
                "wage_basis": basis,
                "minimum_monthly": mw,
                "minimum_year": mw_year or None,
                **med,
                "minimum_to_median": None if data.is_missing(ratio) else ratio / 100,
                "wage_to_median": (
                    wage / med["median_annual"]
                    if wage and med["median_annual"]
                    else None
                ),
            }
        )
    return pd.DataFrame(rows)
