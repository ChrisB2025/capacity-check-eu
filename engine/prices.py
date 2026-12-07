"""Cost pass-through to prices on FIGARO: the Leontief price model.

Each EU industry's price per euro of output is what it pays for EU inputs
plus its own costs (pay, profits, taxes, inputs from outside the EU), so a
rise ``dc`` in its own costs per euro of output moves prices by

    dp = (I - T A')^-1 T dc

where ``A`` holds the input coefficients among the 27 member states' 64
industries (1,728 lines), ``A'`` its transpose and ``T`` the pass-through,
one share for every line (1 is the standard model, full pass-through).
Inputs from outside the EU keep their prices. Ported from the UK resource
check's ``prices.trace``, on the inter-country table instead of one
country's product table.

A household basket weights each line's price change by what a member
state's households buy of it (FIGARO's household consumption column,
basic prices), from every EU state and from outside (unchanged). Real
estate includes owner-occupiers' imputed rent, which FIGARO does not
separate. Taxes on products are outside, so a tax change is not traced.

These are cost-push effects only: no response from demand or from wages to
prices, and no timing. Not an inflation forecast.

The model is built once per FIGARO edition and year and cached in
``data/processed/prices_<edition>_y<year>.npz`` (the price cache); the
inverse for a given pass-through is kept on the model, in memory.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

from engine import io_model
from engine.sources._common import EU27, PROCESSED_DIR, read_provenance

HOUSEHOLDS = "P3_S14"
PAY = "D1"


@dataclass
class PriceModel:
    edition: str
    year: int
    economies: list[str]  # the EU states, in FIGARO order
    industries: list[str]
    A: np.ndarray  # EU input coefficients, lines x lines
    pay_share: np.ndarray  # compensation of employees per euro of output
    baskets: dict[str, np.ndarray]  # state -> weights over EU lines (sum < 1)
    basket_totals: dict[str, float]  # state -> household spending, million euros
    source_file: str
    source_sha256: str
    inverses: dict = field(default_factory=dict, repr=False)  # by pass-through

    @property
    def n(self) -> int:
        return len(self.economies) * len(self.industries)

    def position(self, economy: str, industry: str) -> int:
        return self.economies.index(economy) * len(self.industries) + (
            self.industries.index(industry)
        )

    def lines(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "economy": np.repeat(self.economies, len(self.industries)),
                "industry": np.tile(self.industries, len(self.economies)),
            }
        )


def cache_path(edition: str, year: int) -> Path:
    return PROCESSED_DIR / f"prices_{edition}_y{year}.npz"


def _build_arrays(edition: str, year: int) -> dict:
    table = io_model.load_table(edition, year)
    eu = [e for e in table.economies if e in EU27]
    pos = np.array(
        [table.position(e, i) for e in eu for i in table.industries], dtype=int
    )
    x = table.x[pos]
    safe = np.where(x > 0, x, 1.0)
    A = np.where(x > 0, table.Z[np.ix_(pos, pos)] / safe, 0.0)

    df = pd.read_parquet(
        io_model.table_path(edition, year),
        columns=["c_orig", "ind_ava", "c_dest", "ind_use", "value"],
    )
    pay = df[(df["c_orig"] == io_model.VALUE_ADDED_ORIGIN) & (df["ind_ava"] == PAY)]
    pay = pay.groupby(
        [pay["c_dest"].astype(str), pay["ind_use"].astype(str)], observed=True
    )["value"].sum()
    d1 = np.array([pay.get((e, i), 0.0) for e in eu for i in table.industries])
    # A few lines with almost no output show pay above output: capped at 1.
    pay_share = np.clip(np.where(x > 0, d1 / safe, 0.0), 0.0, 1.0)

    baskets, totals = [], []
    for e in eu:
        col = np.clip(table.F[(e, HOUSEHOLDS)].to_numpy(), 0.0, None)
        totals.append(col.sum())
        baskets.append(col[pos] / col.sum())
    return {
        "economies": np.array(eu),
        "industries": np.array(table.industries),
        "A": A,
        "pay_share": pay_share,
        "baskets": np.array(baskets),
        "basket_totals": np.array(totals),
        "source_file": np.array(Path(table.source).name),
        "source_sha256": np.array(table.source_sha256),
    }


@cache
def model(edition: str, year: int) -> PriceModel:
    """The price model, from the price cache (built from the table if the
    cache is missing or was built from another table file)."""
    path = cache_path(edition, year)
    sha = read_provenance(io_model.table_path(edition, year))
    want = sha["sources"][0]["sha256"] if sha.get("sources") else None
    z = None
    if path.exists():
        with np.load(path) as f:
            z = {k: f[k] for k in f.files}
        if want and str(z["source_sha256"]) != want:
            z = None
    if z is None:
        z = _build_arrays(edition, year)
        np.savez(path, **z)
        meta = {"edition": edition, "year": year, "source": str(z["source_file"])}
        path.with_suffix(".json").write_text(json.dumps(meta), encoding="utf-8")
    econ = [str(e) for e in z["economies"]]
    return PriceModel(
        edition,
        year,
        econ,
        [str(i) for i in z["industries"]],
        z["A"],
        z["pay_share"],
        {e: z["baskets"][k] for k, e in enumerate(econ)},
        {e: float(z["basket_totals"][k]) for k, e in enumerate(econ)},
        str(z["source_file"]),
        str(z["source_sha256"]),
    )


def trace(pm: PriceModel, dc: np.ndarray, theta: float = 1.0) -> np.ndarray:
    """Price change of every EU line (shares) from direct cost rises ``dc``
    per euro of output."""
    if not 0.0 <= theta <= 1.0:
        raise ValueError("pass-through must be between 0 and 1")
    theta = float(theta)
    if theta not in pm.inverses:
        pm.inverses[theta] = np.linalg.inv(np.eye(pm.n) - theta * pm.A.T)
    return pm.inverses[theta] @ (theta * np.asarray(dc))


def basket_change(pm: PriceModel, geo: str, dp: np.ndarray) -> float:
    """Price change of ``geo``'s household basket (inputs from outside the
    EU unchanged)."""
    return float(pm.baskets[geo] @ dp)


def clear_cache() -> None:
    model.cache_clear()
