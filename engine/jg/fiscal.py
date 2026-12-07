"""How a Job Guarantee's cost sits beside the EU fiscal rules, the
Commission's own estimate of unemployment it treats as necessary, and the
poverty line.

One row per member state (and the EU and euro area where the figures add
up). Every figure is either read from a source or a sum named here:

- deficit and debt: Eurostat's excessive deficit procedure notification
  (``gov_10dd_edpt1``), the latest year up to the run's year;
- the deficit with the net cost added: the latest deficit plus this run's
  first-year net cost, both as shares of GDP. A static sum to set the cost
  beside the 3% reference value, not a forecast of any budget;
- net expenditure, the rules' operational measure (Regulation (EU)
  2024/1263, Art. 2(2)), counts spending, not the balance: the upper figure
  is the gross cost; the lower takes off the benefits no longer paid, in
  case the Commission treats them as non-cyclical savings
  (``assumptions.yaml``: ``net_expenditure``);
- procedure status, the defence escape clause and the wording for euro and
  non-euro states: ``fiscal_rules.yaml``, hand-kept and dated;
- NAWRU: AMECO's ``ZNAWRU`` times its labour force (``NLTN``): the number of
  people the Commission's method treats as unemployed at stable wage growth;
- poverty line: Eurostat's at-risk-of-poverty threshold for a single adult
  (``ilc_li01``, 60% of the median), beside a participant's net pay.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import pandas as pd
import yaml

from engine.jg import data
from engine.jg.params import JGParams
from engine.jg.participants import AGGREGATES

HERE = Path(__file__).resolve().parent
RULES_YAML = HERE / "fiscal_rules.yaml"


@cache
def rules() -> dict:
    with open(RULES_YAML, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def clear_cache() -> None:
    rules.cache_clear()


def _lookups() -> dict:
    return {
        "gov": data.lookup("gov_10dd_edpt1", ("geo", "na_item", "unit", "year")),
        "ameco": data.lookup("ameco", ("geo", "series", "year")),
        "pov": data.lookup(
            "ilc_li01",
            ("geo", "year"),
            (("statinfo", "MED_EI"), ("hhcomp", "A1"), ("unit", "EUR")),
        ),
    }


def _latest(get, year: int, back: int = 3):
    for y in range(year, year - back - 1, -1):
        v = get(y)
        if not data.is_missing(v):
            return float(v), y, v.flag
    return None, None, ""


def _div(a, b):
    if a is None or b in (None, 0) or pd.isna(a) or pd.isna(b):
        return None
    return float(a) / float(b)


def wording(geo: str) -> str:
    """The sentence the pages use for a state's place under the rules."""
    w = rules()["wording"]
    if geo in AGGREGATES:
        return w["aggregate"]
    return w["euro"] if geo in data.euro_members() else w["non_euro"]


def fiscal_table(
    params: JGParams,
    participants: pd.DataFrame,
    costs: pd.DataFrame,
    lk=None,
) -> pd.DataFrame:
    lk = lk or _lookups()
    r = rules()
    ref_deficit = float(r["reference_values"]["deficit_pct_gdp"]) / 100
    ref_debt = float(r["reference_values"]["debt_pct_gdp"]) / 100
    edp = r["edp"]["states"] or {}
    clause = r["defence_clause"]["states"] or {}
    clause_max = float(r["defence_clause"]["max_pct_gdp"]) / 100
    part = participants.set_index("country")
    cost = costs.set_index("country")
    rows = []
    for geo in list(params.countries) + list(AGGREGATES):
        if geo not in cost.index:
            continue
        c, p = cost.loc[geo], part.loc[geo]
        b9, fy, b9_flag = _latest(
            lambda y, g=geo: lk["gov"].get(geo=g, na_item="B9", unit="PC_GDP", year=y),
            params.year,
        )
        gd, _, _ = _latest(
            lambda y, g=geo: lk["gov"].get(geo=g, na_item="GD", unit="PC_GDP", year=y),
            params.year,
        )
        deficit = None if b9 is None else -b9 / 100
        net, gross = c["net_pct_gdp"], c["gross_pct_gdp"]
        with_jg = None if deficit is None or pd.isna(net) else deficit + float(net)
        ne_lower = _div(c["gross_meur"] - c["benefits_saved_meur"], c["gdp_meur"])
        is_state = geo not in AGGREGATES
        nawru, ny, _ = _latest(
            lambda y, g=geo: lk["ameco"].get(geo=g, series="nawru", year=y),
            params.year,
        )
        urate, _, _ = _latest(
            lambda y, g=geo: lk["ameco"].get(geo=g, series="unemployment_rate", year=y),
            params.year,
        )
        lf, _, _ = _latest(
            lambda y, g=geo: lk["ameco"].get(geo=g, series="labour_force", year=y),
            params.year,
        )
        nawru_persons = None if nawru is None or lf is None else nawru / 100 * lf * 1e3
        pov, py, pov_flag = (
            _latest(lambda y, g=geo: lk["pov"].get(geo=g, year=y), params.year)
            if is_state
            else (None, None, "")
        )
        notes = []
        if b9_flag:
            notes.append(f"deficit flagged '{b9_flag}'")
        if pov_flag:
            notes.append(f"poverty line flagged '{pov_flag}'")
        rows.append(
            {
                "country": geo,
                "name": data.name(geo),
                "euro": geo in data.euro_members() or geo == "EA21",
                "fiscal_year": fy,
                "deficit_pct_gdp": deficit,
                "debt_pct_gdp": None if gd is None else gd / 100,
                "deficit_over_reference": (
                    None if deficit is None else deficit > ref_deficit
                ),
                "debt_over_reference": None if gd is None else gd / 100 > ref_debt,
                "net_pct_gdp": net,
                "gross_pct_gdp": gross,
                "deficit_with_jg_pct_gdp": with_jg,
                "room_to_reference_pct_gdp": (
                    None if deficit is None else ref_deficit - deficit
                ),
                "net_expenditure_upper_pct_gdp": gross,
                "net_expenditure_lower_pct_gdp": ne_lower,
                "edp": bool(is_state and geo in edp),
                "edp_opened": str(edp[geo]["opened"]) if geo in edp else "",
                "defence_clause": bool(is_state and geo in clause),
                "defence_clause_max_pct_gdp": clause_max if geo in clause else None,
                "nawru_year": ny,
                "nawru_rate": None if nawru is None else nawru / 100,
                "unemployment_rate_ameco": None if urate is None else urate / 100,
                "nawru_persons": nawru_persons if is_state else None,
                "long_term_unemployed": p["persons_une_12plus"],
                "poverty_line_year": py,
                "poverty_line": pov,
                "net_pay_annual": c["net_pay_annual"] if is_state else None,
                "net_pay_to_poverty_line": (
                    _div(c["net_pay_annual"], pov) if is_state else None
                ),
                "rules_wording": wording(geo),
                "fiscal_notes": "; ".join(notes),
            }
        )
    out = pd.DataFrame(rows)
    # Aggregates: NAWRU persons are a sum of the states where all are known.
    states = out[~out["country"].isin(AGGREGATES)].set_index("country")
    for agg in AGGREGATES:
        members = (
            list(params.countries)
            if agg == "EU27_2020"
            else [g for g in params.countries if g in data.euro_members()]
        )
        vals = states.reindex(members)["nawru_persons"]
        if len(members) and vals.notna().all():
            out.loc[out["country"] == agg, "nawru_persons"] = float(vals.sum())
    return out.infer_objects()
