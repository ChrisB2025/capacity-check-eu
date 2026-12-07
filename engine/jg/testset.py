"""The Job Guarantee modeller's fixed test set.

A handful of runs whose outputs are stored in ``tests/fixtures/expected_jg/``.
Any change to the Job Guarantee engine is checked by rerunning them
(``tests/test_jg.py``). ``python -m engine jg testset`` regenerates them;
regenerate only when a change in results is intended, and say why in the
commit. The capacity check's own fixed set is separate and must not move.
"""

from __future__ import annotations

import json

import pandas as pd

from engine.jg import pipeline
from engine.jg.params import JGParams
from engine.sources._common import REPO_ROOT

FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "expected_jg"

CASES: dict[str, dict] = {
    "low": {"uptake": "low"},
    "mid": {"uptake": "mid"},
    "high": {"uptake": "high"},
    "low_6_months": {"uptake": "low", "ltu_months": 6},
    "custom": {
        "uptake": "custom",
        "rates": (("une_12plus", 0.8), ("uemp_pt", 0.25), ("nseek_avl", 0.3)),
    },
    "median60_nonwage_high": {"uptake": "mid", "wage": "median60", "nonwage": "high"},
    "median_share_low": {"uptake": "low", "wage": "median_share", "wage_share": 0.5},
}

PARTICIPANT_COLS = [
    "country",
    "slack_persons",
    "participants",
    "places",
    "places_share_elf",
    "vacancies",
    "data_quality",
]
COST_COLS = [
    "country",
    "wage_annual",
    "gross_meur",
    "benefits_saved_meur",
    "net_meur",
    "gross_pct_gdp",
    "net_pct_gdp",
]


SUPPLY_COLS = [
    "country",
    "demand_meur",
    "required_home_share",
    "extra_persons_eu",
    "headline_tight_or_binding_share",
]


PRICE_COLS = ["country", "pay_bill_rise", "basket_change"]
HISTORY_COLS = ["year", "country", "places", "net_meur"]
REGION_COLS = ["region", "year", "ltu_rate", "places"]


def run_case(name: str) -> pipeline.Result:
    return pipeline.run(JGParams(**CASES[name]))


def outputs(res: pipeline.Result) -> dict[str, pd.DataFrame]:
    return {
        "participants": res.tables["participants"][PARTICIPANT_COLS].copy(),
        "costs": res.tables["costs"][COST_COLS].copy(),
        "supply": res.tables["supply"][SUPPLY_COLS].copy(),
        "prices": res.tables["prices"][PRICE_COLS].copy(),
        "history": res.tables["history"][HISTORY_COLS].copy(),
        "regions": res.tables["regions"][REGION_COLS].copy(),
    }


def generate() -> list[str]:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    for name in CASES:
        res = run_case(name)
        for table, df in outputs(res).items():
            df.to_csv(
                FIXTURE_DIR / f"{name}_{table}.csv",
                index=False,
                lineterminator="\n",
                float_format="%.12g",
            )
        (FIXTURE_DIR / f"{name}_manifest.json").write_text(
            json.dumps(
                {
                    "run_id": res.run_id,
                    "provisional": res.manifest["provisional"],
                    "params": res.manifest["params"],
                    "rates": res.manifest["rates"],
                },
                indent=1,
            ),
            encoding="utf-8",
            newline="\n",
        )
        written.append(name)
    return written
