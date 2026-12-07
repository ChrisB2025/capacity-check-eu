"""What a Job Guarantee wage could do to prices: the unit labour cost
channel, traced through supply chains.

A place sets a wage floor. Where it pays no more than the floor already in
force (the statutory minimum wage, or for states without one the modeller's
stand-in floor), no employer has to raise pay to keep staff, and the
effect is zero by construction. Where it pays more, employers paying less
must match it or lose staff. Following the MMTUK paper's unit labour cost
formula, with no productivity offset (a one-off level change):

    pay bill rise in an industry = share of its employees affected
                                   x their average rise / average pay

Eurostat publishes no pay distribution by industry, only the share of
employees under the low-pay line (two thirds of the national median), by
NACE section (``earn_ses_pub1n``; national ``earn_ses_pub1s`` where a section
is missing). Employees under the line are taken as spread evenly between
the floor and the line. Workers between the line and a place's wage (when
it is higher) are not counted, so the estimate is then a lower bound; the
average pay used is the national median, which overstates the rise in
well-paid sections and understates it in low-paid ones. The pay bill rise
times each line's pay per euro of output is a direct cost rise, traced
through EU supply chains by ``engine.prices`` with every state's floor at
once, then priced in each state's household basket.

Cost pass-through estimates, not an inflation forecast.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from engine import concordance, prices
from engine.jg import assumptions, data
from engine.jg.params import JGParams
from engine.jg.participants import AGGREGATES

EDITION, YEAR = "2026", 2024  # as the capacity check's default runs
LOW_PAY_LINE = 2 / 3
NATIONAL = "B-S_X_O"


def _lookups():
    return {
        "nat": data.lookup("earn_ses_pub1s", ("geo", "year")),
        "sec": data.lookup("earn_ses_pub1n", ("geo", "nace_r2", "year")),
    }


def _latest(get, year: int):
    for y in range(year, year - 9, -1):
        v = get(y)
        if not data.is_missing(v):
            return float(v) / 100, y
    return None, None


def floor_annual(w: pd.Series) -> tuple[float, str]:
    """The floor already in force: the statutory minimum, else the stand-in
    the modeller uses for states without one."""
    if not pd.isna(w["minimum_monthly"]):
        return 12 * float(w["minimum_monthly"]), "statutory minimum wage"
    share = float(assumptions.get("wage_no_minimum").value)
    return (
        share * float(w["median_annual"]),
        f"{share:.0%} of the median (no statutory minimum)",
    )


def spillover(floor: float, line: float, wage: float, low_share: float):
    """(share of employees affected, their average rise, note) under the
    even-spread assumption."""
    if wage <= floor or low_share is None:
        return 0.0, 0.0, ""
    if floor >= line:
        # The floor is at or above the low-pay line: treat everyone under the
        # line as paid at the floor.
        return low_share, wage - floor, "floor at or above the low-pay line"
    top = min(wage, line)
    share = low_share * (top - floor) / (line - floor)
    rise = (top - floor) / 2 if wage <= line else wage - (floor + line) / 2
    note = "" if wage <= line else "wage above the low-pay line: a lower bound"
    return share, rise, note


def prices_table(params: JGParams, wages: pd.DataFrame, lk=None, trace=True):
    lk = lk or _lookups()
    theta = float(assumptions.get("price_pass_through").value)
    sections = concordance.load().set_index("figaro_code")["nace_section"]
    w = wages.set_index("country")
    pm = prices.model(EDITION, YEAR) if trace else None
    dc_all = np.zeros(pm.n) if trace else None
    dc_own, rows = {}, []
    for geo in params.countries:
        r = w.loc[geo]
        floor, basis = floor_annual(r)
        median = float(r["median_annual"])
        line = LOW_PAY_LINE * median
        wage = float(r["wage_annual"])
        nat, nat_year = _latest(lambda y, g=geo: lk["nat"].get(geo=g, year=y), 2022)
        share, rise, note = spillover(floor, line, wage, nat)
        pay_rise = share * rise / median if median else None
        notes = [note] if note else []
        if nat is None:
            notes.append("no low-wage share published")
        if trace:
            dc = np.zeros(pm.n)
            for ind in pm.industries:
                sec = sections.get(ind, "")
                s_sec, _ = _latest(
                    lambda y, g=geo, s=sec: lk["sec"].get(geo=g, nace_r2=s, year=y),
                    2022,
                )
                a, b, _ = spillover(floor, line, wage, nat if s_sec is None else s_sec)
                k = pm.position(geo, ind)
                dc[k] = pm.pay_share[k] * a * b / median
            dc_all += dc
            dc_own[geo] = dc
        rows.append(
            {
                "country": geo,
                "name": data.name(geo),
                "floor_annual": floor,
                "floor_basis": basis,
                "jg_wage_annual": wage,
                "low_pay_line": line,
                "low_wage_share": nat,
                "low_wage_year": nat_year,
                "affected_share": share,
                "average_rise": rise,
                "pay_bill_rise": pay_rise,
                "price_notes": "; ".join(notes),
            }
        )
    out = pd.DataFrame(rows)
    if trace:
        dp_all = prices.trace(pm, dc_all, theta)
        out["basket_change"] = [
            prices.basket_change(pm, g, dp_all) for g in params.countries
        ]
        out["basket_change_own"] = [
            (
                prices.basket_change(pm, g, prices.trace(pm, dc_own[g], theta))
                if dc_own[g].any()
                else 0.0
            )
            for g in params.countries
        ]
        out["household_spending_meur"] = [pm.basket_totals[g] for g in params.countries]
        aggs = []
        for agg in AGGREGATES:
            members = [
                g
                for g in params.countries
                if agg == "EU27_2020" or g in data.euro_members()
            ]
            sub = out[out["country"].isin(members)]
            wts = sub["household_spending_meur"]
            aggs.append(
                {
                    "country": agg,
                    "name": data.name(agg),
                    "basket_change": float(
                        (sub["basket_change"] * wts).sum() / wts.sum()
                    ),
                    "price_notes": "weighted by household spending",
                }
            )
        out = pd.concat([out, pd.DataFrame(aggs)], ignore_index=True)
    return out.infer_objects()
