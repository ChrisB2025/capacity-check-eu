"""Where a Job Guarantee's spending lands: the link to the capacity check.

A Job Guarantee buys things as well as paying wages. Per member state, two
kinds of demand go through the capacity check's own input-output model
(FIGARO, the Leontief inverse) and its shortage ratings:

1. what the non-wage costs buy (``purchases.yaml``; the staff share is
   direct employment and stays out), split between producing economies by
   ``shock.spend_vector``, the capacity check's own rule;
2. what participants spend from their gain in net income
   (``costs.extra_spending_meur``), spread like the state's household
   consumption (FIGARO's ``P3_S14`` column: products and their origin).

The wages themselves buy no output: the work done in the places is the
Job Guarantee's own production. All 27 programmes run at once, so pressure
on an industry adds up demand from every state, as in the capacity check's
"simultaneous" setting. Steps 3 to 7 are ``engine.pipeline.assess``
unchanged.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from engine import concordance, io_model, jobs, rating, shock, slack
from engine import pipeline as capacity
from engine.jg import data
from engine.jg.params import JGParams
from engine.params import RunParams
from engine.sources._common import EU27

HERE = Path(__file__).resolve().parent
PURCHASES_YAML = HERE / "purchases.yaml"
EDITION, REF_YEAR = RunParams().edition, RunParams().ref_year
HOUSEHOLDS = "P3_S14"
TOP_INDUSTRIES = 8  # per state, in the "where it lands" table
LINE_MIN_PERSONS = 25  # lines with fewer extra persons are left out of the store


@cache
def purchases() -> dict:
    with open(PURCHASES_YAML, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    total = float(doc["staff"]) + sum(float(ln["share"]) for ln in doc["lines"])
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"purchases.yaml: staff and lines add up to {total}")
    return doc


def confirmed() -> bool:
    return purchases().get("status") == "confirmed"


@cache
def model():
    return io_model.model(EDITION, REF_YEAR, mmap=True)


@cache
def _capacity_inputs(countries: tuple[str, ...]):
    """The run parameters, job coefficients and slack table of a capacity
    check run with its defaults, held once per process."""
    rp = RunParams(countries=countries)
    M = model()
    return rp, jobs.coefficients(M, EU27), slack.slack(rp)


def clear_cache() -> None:
    purchases.cache_clear()
    model.cache_clear()
    _capacity_inputs.cache_clear()


def sources() -> list[dict]:
    import hashlib

    return capacity.data_sources(model()) + [
        {
            "file": PURCHASES_YAML.name,
            "sha256": hashlib.sha256(PURCHASES_YAML.read_bytes()).hexdigest(),
            "role": "jg purchases",
        }
    ]


def household_vector(M, geo: str, amount_meur: float) -> tuple[np.ndarray, dict]:
    """``amount_meur`` spread like ``geo``'s household consumption."""
    col = M.fd_columns.index((geo, HOUSEHOLDS))
    f = np.clip(M.F[:, col], 0.0, None)
    y = amount_meur * f / f.sum()
    econ = np.repeat(np.array(M.economies), len(M.industries))
    home = f[econ == geo].sum() / f.sum()
    rest = f[np.isin(econ, [e for e in EU27 if e != geo])].sum() / f.sum()
    row = {
        "code": HOUSEHOLDS,
        "share": None,
        "meur": amount_meur,
        "home": home,
        "rest_eu": rest,
        "non_eu": 1.0 - home - rest,
        "origin_basis": f"{geo} household consumption",
    }
    return y, row


def demand(M, geo: str, nonwage_meur: float, spending_meur: float):
    doc = purchases()
    spends = [
        (ln["code"], ln["share"], nonwage_meur * ln["share"]) for ln in doc["lines"]
    ]
    basis = {ln["code"]: ln["basis"] for ln in doc["lines"]}
    y_p, rows = shock.spend_vector(M, geo, spends, basis)
    y_h, hh = household_vector(M, geo, spending_meur)
    return y_p + y_h, rows + [hh]


def supply_tables(params: JGParams, costs: pd.DataFrame) -> dict[str, pd.DataFrame]:
    M = model()
    rp, coefs, sl = _capacity_inputs(tuple(params.countries))
    cost = costs.set_index("country")
    ys, amounts, demand_rows = [], {}, []
    for geo in params.countries:
        nonwage = float(cost.at[geo, "nonwage_meur"])
        spending = float(cost.at[geo, "extra_spending_meur"])
        y, rows = demand(M, geo, nonwage, spending)
        ys.append(y)
        amounts[geo] = float(y.sum())
        for r in rows:
            demand_rows.append({"country": geo, **r})
    # One pass over the inverse for every state (it is memory-mapped).
    req = np.asarray(M.L @ np.column_stack(ys))
    required = {g: req[:, k] for k, g in enumerate(params.countries)}
    lines, detail, countries = capacity.assess(
        M, rp, required, amounts, coefs=coefs, sl=sl
    )
    a64 = concordance.load().set_index("figaro_code")["label"]

    purchases_meur = {
        g: float(cost.at[g, "nonwage_meur"]) * (1 - float(purchases()["staff"]))
        for g in params.countries
    }
    summary = countries.rename(columns={"shock_meur": "demand_meur"}).assign(
        name=lambda d: d["country"].map(data.name),
        purchases_meur=lambda d: d["country"].map(purchases_meur),
        household_meur=lambda d: d["country"].map(
            lambda g: float(cost.at[g, "extra_spending_meur"])
        ),
        places=lambda d: d["country"].map(lambda g: float(cost.at[g, "places"])),
    )
    summary["extra_persons_per_place"] = summary["extra_persons_eu"] / summary["places"]

    # Where it lands: each state's industries by output required, EU and not.
    detail = detail.assign(
        required_meur=lambda d: d["required_home_meur"]
        + d["required_rest_eu_meur"]
        + d["required_non_eu_meur"],
        label=lambda d: d["industry"].map(a64),
    )
    top = (
        detail.sort_values(["country", "required_meur"], ascending=[True, False])
        .groupby("country", sort=False)
        .head(TOP_INDUSTRIES)
        .reset_index(drop=True)
    )

    # The lines (economy, industry) that the spending reaches, with their
    # rating, and every line where firms report shortage (the exit route).
    keep = (lines["extra_persons_all"] >= LINE_MIN_PERSONS) | lines["rating"].isin(
        [rating.TIGHT, rating.BINDING]
    )
    cols = [
        "economy",
        "industry",
        "label",
        "persons_employment",
        "extra_persons_all",
        "pressure",
        "slack_class",
        "slack_years",
        "rating",
    ]
    stored_lines = lines.loc[keep, [c for c in cols if c in lines.columns]]
    return {
        "supply": summary.infer_objects(),
        "supply_demand": pd.DataFrame(demand_rows),
        "supply_industries": top,
        "supply_lines": stored_lines.reset_index(drop=True).infer_objects(),
    }
