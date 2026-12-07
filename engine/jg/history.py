"""The same Job Guarantee in every year from 2009 to the run's year.

Each year uses that year's labour force survey, wage floor, tax and benefit
figures, GDP and deficit, so the table shows the pool of people and the cost
swelling in a downturn and shrinking in a recovery: the programme as an
automatic stabiliser, state by state.

Participants are counted from 2009, the first year of the labour force
series held. Costs need Eurostat's tax and benefit model, the OECD's
replacement rates and social protection spending, which start in 2015:
before that the cost columns are blank, not estimated. Supply chains and
prices are not traced for past years (one input-output table, 2024).
The euro area is today's 21 states in every year.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from engine.jg import costing, fiscal, participants, wages
from engine.jg.params import JGParams

FIRST_YEAR = 2009
COST_FIRST_YEAR = 2015

PART_COLS = ("name", "slack_persons", "participants", "places", "places_share_elf")
COST_COLS = ("wage_annual", "gross_meur", "net_meur", "gross_pct_gdp", "net_pct_gdp")
FISCAL_COLS = ("fiscal_year", "deficit_pct_gdp")


def years(params: JGParams) -> range:
    return range(FIRST_YEAR, params.year + 1)


def history_table(params: JGParams) -> pd.DataFrame:
    rows = []
    for y in years(params):
        p = replace(params, year=y)
        groups = participants.groups_table(p)
        part = participants.participants_table(p, groups)
        costs = rules = None
        if y >= COST_FIRST_YEAR:
            costs = costing.costs_table(p, groups, wages.wages_table(p))
            rules = fiscal.fiscal_table(p, part, costs).set_index("country")
            costs = costs.set_index("country")
        for rec in part.to_dict("records"):
            geo = rec["country"]
            row = {"year": y, "country": geo, **{c: rec.get(c) for c in PART_COLS}}
            if costs is not None and geo in costs.index:
                row.update({c: costs.at[geo, c] for c in COST_COLS})
            if rules is not None and geo in rules.index:
                row.update({c: rules.at[geo, c] for c in FISCAL_COLS})
            row["history_note"] = (
                "" if y >= COST_FIRST_YEAR else f"costs from {COST_FIRST_YEAR}"
            )
            rows.append(row)
    out = pd.DataFrame(rows)
    for c in COST_COLS + FISCAL_COLS:
        if c not in out:
            out[c] = None
    return out.infer_objects()
