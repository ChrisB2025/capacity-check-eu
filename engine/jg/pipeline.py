"""A full Job Guarantee run.

``run(params)`` returns the result tables; ``save(result)`` writes them with
a manifest to ``data/processed/jg_runs/<run_id>/`` (apart from the capacity
check's ``runs/``). The run id comes from the parameters, the assumptions,
the sign-offs, the checksums of every data file read and ``METHOD``, so the
same inputs always give the same id. A run is provisional while any assumption it uses
lacks a valid sign-off, or a setting departs from a reviewed preset.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from engine import __version__
from engine.jg import (
    assumptions,
    costing,
    fiscal,
    history,
    participants,
    prices_jg,
    regions,
    state_review,
    supply_chain,
    wages,
)
from engine.jg import data as jgdata
from engine.jg.params import JGParams, from_dict
from engine.sources._common import PROCESSED_DIR, utc_now

JG_RUNS_DIR = PROCESSED_DIR / "jg_runs"
# Part of the run id. Change it whenever the tables a run holds change, so a
# stored run is never reused without them.
METHOD = "2026-12-07 state reviews"
DATASETS = [
    "lfsi_sla_a",
    "une_ltu_a",
    "lfsa_ugad",
    "lfsa_ewhun2",
    "lfsa_sup_edu",
    "une_educ_a",
    "edat_lfse_20",
    "lfsa_egan2",
    "jvs_q_nace2",
    "earn_mw_cur",
    "earn_mw_avgr2",
    "earn_ses_pub2s",
    "earn_nt_net",
    "nama_10_gdp",
    "lfsa_ugadra",
    "spr_exp_func",
    "oecd_nrr",
    "gov_10dd_edpt1",
    "ameco",
    "ilc_li01",
    "earn_ses_pub1s",
    "lfst_r_lfu2ltu",
    "earn_ses_pub1n",
]
TABLES = (
    "participants",
    "groups",
    "who",
    "youth",
    "wages",
    "costs",
    "fiscal",
    "prices",
    "history",
    "regions",
    "reviews",
    "review_checklist",
    "supply",
    "supply_demand",
    "supply_industries",
    "supply_lines",
    "assumptions",
)


@dataclass
class Result:
    run_id: str
    params: JGParams
    manifest: dict
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)


def sources() -> list[dict]:
    """Every file a run reads, with its checksum. Cheap: no table is loaded."""
    return (
        jgdata.sources(DATASETS)
        + jgdata.static_sources()
        + assumptions.source_files()
        + supply_chain.sources()
        + [state_review.source_file()]
    )


def run_id_for(params: JGParams, srcs: list[dict] | None = None) -> str:
    """The id a run with these parameters gets from the current files."""
    srcs = sources() if srcs is None else srcs
    blob = json.dumps(
        {"method": METHOD, "params": params.as_dict(), "sources": srcs},
        sort_keys=True,
    )
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def run(params: JGParams, supply: bool = True) -> Result:
    """All tables for ``params``. ``supply=False`` leaves out the supply-chain
    tables, the price trace, the history and the state reviews (the live
    preview): the run id and every other table are the same."""
    groups = participants.groups_table(params)
    part = participants.participants_table(params, groups)
    who = participants.who_table(params, groups)
    youth = participants.youth_table(params)
    wage = wages.wages_table(params)
    costs = costing.costs_table(params, groups, wage)
    rules = fiscal.fiscal_table(params, part, costs)
    chain = supply_chain.supply_tables(params, costs) if supply else {}
    past = {"history": history.history_table(params)} if supply else {}
    if supply:
        ref = state_review.reference_tables()
        past["reviews"] = state_review.reviews_table(params.countries, ref)
        past["review_checklist"] = state_review.checklist_table(params.countries, ref)
    price = prices_jg.prices_table(params, wage, trace=supply)
    used = participants.used_assumptions(params)
    assumption_table = assumptions.table(used)

    srcs = sources()
    run_id = run_id_for(params, srcs)
    reasons = []
    if not assumptions.all_signed(used):
        n = int((assumption_table["status"] != "signed off").sum())
        reasons.append(f"{n} of {len(used)} assumptions not yet reviewed")
    if params.uptake == "custom":
        reasons.append("custom uptake rates")
    if params.wage == "median_share":
        reasons.append("a chosen share of the median wage")
    if supply and not supply_chain.confirmed():
        reasons.append("the list of what the places buy not yet reviewed")
    manifest = {
        "run_id": run_id,
        "tool": "jg",
        "engine_version": __version__,
        "method": METHOD,
        "created": utc_now().isoformat(),
        "params": params.as_dict(),
        "rates": participants.rates(params),
        "sources": srcs,
        "provisional": bool(reasons),
        "provisional_reasons": reasons,
    }
    tables = {
        "participants": part,
        "groups": groups,
        "who": who,
        "youth": youth,
        "wages": wage,
        "costs": costs,
        "fiscal": rules,
        "prices": price,
        "regions": regions.regions_table(params),
        **past,
        **chain,
        "assumptions": assumption_table,
    }
    return Result(run_id, params, manifest, tables)


def save(result: Result) -> Path:
    out = JG_RUNS_DIR / result.run_id
    out.mkdir(parents=True, exist_ok=True)
    for name, df in result.tables.items():
        df.to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
    (out / "manifest.json").write_text(
        json.dumps(result.manifest, indent=1), encoding="utf-8"
    )
    return out


def load(run_id: str) -> Result:
    out = JG_RUNS_DIR / run_id
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    tables = {
        name: pd.read_csv(out / f"{name}.csv", keep_default_na=False, na_values=[""])
        for name in TABLES
        if (out / f"{name}.csv").exists()
    }
    return Result(run_id, from_dict(manifest["params"]), manifest, tables)
