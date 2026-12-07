"""Where places would be needed: long-term unemployment by NUTS 2 region.

Eurostat's regional labour force survey (``lfst_r_lfu2ltu``, NUTS 2024)
gives, for every NUTS 2 region of the member states, the people unemployed
for 12 months or more (thousands, ages 15 to 74) and their share of the
active population. That is the only group of the six published by region,
so the table counts the places that group would take at the run's uptake
rate for it (1 in every preset), not the whole run's places. Each region
uses the latest year up to the run's year with a figure. Values Eurostat
flags as of low reliability are kept with their flag; suppressed values are
missing, and the region is listed without a figure.

``share_of_state`` is the region's share of the long-term unemployed in its
state's regions with a figure (the regional totals need not add up to the
national series exactly).
"""

from __future__ import annotations

import pandas as pd

from engine.jg import data, participants
from engine.jg.params import JGParams

DATASET = "lfst_r_lfu2ltu"
LOOKBACK = 4  # years back to look for a region's latest figure


def regions_table(params: JGParams) -> pd.DataFrame:
    rate = participants.rates(params)["une_12plus"]
    df = data.frame(DATASET)
    df = df[df["year"] <= params.year]
    # Regions in use: those with a row (even an empty one) in the latest
    # year. A region whose recent figures are suppressed falls back to its
    # latest figure within LOOKBACK years, with that year shown.
    current = set(df.loc[df["year"] == df["year"].max(), "geo"].astype(str))
    df = df[df["geo"].astype(str).isin(current)].dropna(subset=["obs_value"])
    df = df.assign(country=df["geo"].astype(str).str[:2])
    df = df[df["country"].isin(params.countries)]
    rows = []
    for (geo, country), g in df.groupby(["geo", "country"], observed=True):
        pct = g[g["unit"] == "PC_ACT"].sort_values("year")
        ths = g[g["unit"] == "THS_PER"].sort_values("year")
        if pct.empty and ths.empty:
            continue
        year = int(
            max(
                pct["year"].max() if len(pct) else 0,
                ths["year"].max() if len(ths) else 0,
            )
        )
        if year < params.year - LOOKBACK:
            continue
        p = pct[pct["year"] == year]
        t = ths[ths["year"] == year]
        persons = float(t["obs_value"].iloc[0]) * 1000 if len(t) else None
        rows.append(
            {
                "country": country,
                "region": str(geo),
                "year": year,
                "ltu_rate": float(p["obs_value"].iloc[0]) / 100 if len(p) else None,
                "ltu_persons": persons,
                "places": persons * rate if persons is not None else None,
                "flag": str((p if len(p) else t)["obs_flag"].iloc[0] or ""),
            }
        )
    out = pd.DataFrame(
        rows,
        columns=[
            "country",
            "region",
            "year",
            "ltu_rate",
            "ltu_persons",
            "places",
            "flag",
        ],
    )
    totals = out.groupby("country")["ltu_persons"].transform("sum")
    out["share_of_state"] = out["ltu_persons"] / totals.where(totals > 0)
    out["region_note"] = (
        ""
        if params.ltu_months == 12
        else ("regional figures cover 12 months or more only")
    )
    return out.sort_values(["country", "region"]).reset_index(drop=True)
