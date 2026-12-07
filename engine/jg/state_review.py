"""A reviewed figure for each member state.

Each state has one reference figure: the run with the default settings
(``REFERENCE``: middle uptake, the national minimum wage, middle non-wage
costs, the latest survey year). A reviewer who knows the state's labour
market, tax and benefit rules checks the inputs on its checklist against
national sources and records the review:

    python -m engine jg review-state FR --by "Name, organisation" --on YYYY-MM-DD

The review is kept in ``state_reviews.yaml`` with a fingerprint of every
checked value and the headline figures. It counts only while the
fingerprint matches the figures as they stand: new data, a changed
assumption or a code change that moves any checked value marks it "changed
since review", and the state needs reviewing again. A state review is
separate from the assumption sign-offs, which cover the method; a run is
provisional until those are complete, whatever the state reviews say.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from functools import cache
from pathlib import Path

import pandas as pd
import yaml

from engine.jg import costing, data, fiscal, participants, wages
from engine.jg.params import JGParams

HERE = Path(__file__).resolve().parent
REVIEWS_YAML = HERE / "state_reviews.yaml"
REFERENCE = JGParams()

# What a reviewer checks: (table, column, label, unit, source, year column).
CHECKLIST = (
    ("participants", "persons_une_12plus", "Unemployed 12 months or more",
     "persons", "Eurostat une_ltu_a", None),
    ("participants", "persons_une_6_11", "Unemployed 6 to 11 months",
     "persons", "Eurostat lfsa_ugad", None),
    ("participants", "persons_une_lt6", "Unemployed less than 6 months",
     "persons", "Eurostat lfsi_sla_a, less the two groups above", None),
    ("participants", "persons_uemp_pt", "Part-timers who want more hours",
     "persons", "Eurostat lfsi_sla_a", None),
    ("participants", "persons_nseek_avl", "Available but not seeking work",
     "persons", "Eurostat lfsi_sla_a", None),
    ("participants", "persons_seek_navl", "Seeking but not available",
     "persons", "Eurostat lfsi_sla_a", None),
    ("wages", "minimum_monthly", "Statutory minimum wage, a month",
     "euros", "Eurostat earn_mw_cur", "minimum_year"),
    ("wages", "median_annual", "Median full-time wage, a year",
     "euros", "Eurostat earn_ses_pub2s (2022), uprated with nama_10_gdp", None),
    ("wages", "wage_annual", "Wage of a place, a year",
     "euros", "the two lines above", None),
    ("costs", "employer_rate", "Employer social contributions, share of the wage",
     "share", "Eurostat tax and benefit model (earn_nt_net)", "tax_year"),
    ("costs", "net_tax_rate",
     "Employee tax and contributions less in-work benefits, share of the wage",
     "share", "Eurostat tax and benefit model (earn_nt_net)", "tax_year"),
    ("costs", "coverage_une_12plus",
     "Long-term unemployed receiving a benefit", "share",
     "Eurostat lfsa_ugadra", None),
    ("costs", "nrr_une_12plus", "Net replacement rate at that duration",
     "share", "OECD tax-benefit model", None),
    ("costs", "indirect_tax_rate", "Taxes on products, share of household spending",
     "share", "Eurostat nama_10_gdp (D21X31 over P31_S14)", None),
    ("costs", "une_spending_meur", "Spending on unemployment now",
     "million euros", "Eurostat spr_exp_func", "une_spending_year"),
    ("costs", "gdp_meur", "GDP", "million euros", "Eurostat nama_10_gdp", None),
    ("fiscal", "deficit_pct_gdp", "Government deficit (negative: surplus)",
     "share of GDP", "Eurostat gov_10dd_edpt1", "fiscal_year"),
    ("fiscal", "debt_pct_gdp", "Government debt", "share of GDP",
     "Eurostat gov_10dd_edpt1", "fiscal_year"),
    ("costs", "places", "Full-time places", "places", "result", None),
    ("costs", "gross_meur", "Gross cost", "million euros", "result", None),
    ("costs", "net_meur", "Net cost to government", "million euros", "result", None),
    ("costs", "net_pct_gdp", "Net cost, share of GDP", "share of GDP", "result", None),
)  # fmt: skip
HEADLINE = ("places", "wage_annual", "gross_meur", "net_meur", "net_pct_gdp")
DIGITS = {
    "persons": 0,
    "places": 0,
    "euros": 2,
    "million euros": 2,
    "share": 6,
    "share of GDP": 6,
}


def reference_tables() -> dict[str, pd.DataFrame]:
    """The reference run's state tables, indexed by country."""
    p = REFERENCE
    groups = participants.groups_table(p)
    part = participants.participants_table(p, groups)
    wage = wages.wages_table(p)
    costs = costing.costs_table(p, groups, wage)
    rules = fiscal.fiscal_table(p, part, costs)
    return {
        "participants": part.set_index("country"),
        "wages": wage.set_index("country"),
        "costs": costs.set_index("country"),
        "fiscal": rules.set_index("country"),
    }


def _value(tables, table: str, column: str, geo: str):
    t = tables[table]
    if geo not in t.index or column not in t.columns:
        return None
    v = t.at[geo, column]
    if v is None or (isinstance(v, float) and math.isnan(v)) or pd.isna(v):
        return None
    return float(v)


def checklist(tables, geo: str) -> list[dict]:
    rows = []
    for table, column, label, unit, source, year_col in CHECKLIST:
        v = _value(tables, table, column, geo)
        year = _value(tables, table, year_col, geo) if year_col else None
        rows.append(
            {
                "country": geo,
                "item": column,
                "label": label,
                "value": None if v is None else round(v, DIGITS[unit]),
                "unit": unit,
                "source": source,
                "year": int(year) if year else REFERENCE.year,
            }
        )
    return rows


def fingerprint(tables, geo: str) -> str:
    blob = json.dumps(
        {
            "state": geo,
            "reference": REFERENCE.as_dict(),
            "values": {r["item"]: r["value"] for r in checklist(tables, geo)},
        },
        sort_keys=True,
    ).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


@cache
def reviews() -> tuple[dict, ...]:
    with open(REVIEWS_YAML, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh) or {}
    return tuple(doc.get("reviews") or [])


def clear_cache() -> None:
    reviews.cache_clear()


def status(tables, geo: str) -> dict:
    fp = fingerprint(tables, geo)
    mine = [r for r in reviews() if r["state"] == geo]
    current = [r for r in mine if r["fingerprint"] == fp]
    entry = (current or mine or [None])[-1]
    if entry is None:
        return {"status": "not yet reviewed", "fingerprint": fp}
    return {
        "status": "reviewed" if current else "changed since review",
        "fingerprint": fp,
        "reviewed_by": entry["reviewed_by"],
        "reviewed_on": str(entry["reviewed_on"]),
        "review_note": entry.get("note", ""),
        **{f"reviewed_{k}": entry.get("figures", {}).get(k) for k in HEADLINE},
    }


def reviews_table(countries, tables=None) -> pd.DataFrame:
    tables = tables or reference_tables()
    rows = []
    for geo in countries:
        row = {"country": geo, "name": data.name(geo)}
        row.update({f"ref_{k}": _value(tables, "costs", k, geo) for k in HEADLINE})
        row.update(status(tables, geo))
        rows.append(row)
    out = pd.DataFrame(rows)
    for c in ("reviewed_by", "reviewed_on", "review_note"):
        if c not in out:
            out[c] = ""
    out["reference"] = (
        f"middle uptake, national minimum wage, middle non-wage costs, "
        f"{REFERENCE.year}"
    )
    return out.fillna({"reviewed_by": "", "reviewed_on": "", "review_note": ""})


def checklist_table(countries, tables=None) -> pd.DataFrame:
    tables = tables or reference_tables()
    return pd.DataFrame([r for geo in countries for r in checklist(tables, geo)])


def review_state(geo: str, by: str, on: str, note: str = "") -> dict:
    """Record a review of ``geo``'s reference figure as it stands now."""
    from engine.sources._common import EU27

    if geo not in EU27:
        raise ValueError(f"{geo!r} is not a member state code")
    dt.date.fromisoformat(on)
    if not by.strip():
        raise ValueError("a review needs the reviewer's name")
    tables = reference_tables()
    fp = fingerprint(tables, geo)
    entry = {
        "state": geo,
        "fingerprint": fp,
        "reviewed_by": by.strip(),
        "reviewed_on": on,
        "note": note.strip(),
        "figures": {
            k: (None if (v := _value(tables, "costs", k, geo)) is None else round(v, 6))
            for k in HEADLINE
        },
    }
    entries = [
        r for r in reviews() if not (r["state"] == geo and r["fingerprint"] == fp)
    ]
    entries.append(entry)
    header = "".join(
        line
        for line in REVIEWS_YAML.read_text(encoding="utf-8").splitlines(True)
        if line.startswith("#")
    )
    body = yaml.safe_dump({"reviews": entries}, sort_keys=False, allow_unicode=True)
    REVIEWS_YAML.write_text(header + body, encoding="utf-8", newline="\n")
    clear_cache()
    return entry


def source_file() -> dict:
    return {
        "file": REVIEWS_YAML.name,
        "sha256": hashlib.sha256(REVIEWS_YAML.read_bytes()).hexdigest(),
        "role": "jg state reviews",
    }
