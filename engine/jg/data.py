"""The processed Eurostat tables the modeller reads (``jg_*.parquet``).

``frame(name)`` returns one table; ``Lookup`` gives single values with their
publisher flags, so every figure can say whether it rests on a cell Eurostat
marks as of low reliability.
"""

from __future__ import annotations

import hashlib
import math
from functools import cache
from pathlib import Path

import pandas as pd
import yaml

from engine.sources._common import PROCESSED_DIR, read_provenance

HERE = Path(__file__).resolve().parent
LOW_RELIABILITY = "u"


def path(name: str) -> Path:
    return PROCESSED_DIR / f"jg_{name}.parquet"


@cache
def frame(name: str) -> pd.DataFrame:
    return pd.read_parquet(path(name))


def clear_cache() -> None:
    frame.cache_clear()
    lookup.cache_clear()
    vacancies_by_geo.cache_clear()
    member_states.cache_clear()


def sources(names: list[str]) -> list[dict]:
    out = []
    for n in names:
        for s in read_provenance(path(n)).get("sources", []):
            out.append({"file": s["file"], "sha256": s["sha256"], "role": f"jg_{n}"})
    return out


STATIC_FILES = {
    "member_states.yaml": "jg member states",
    "fiscal_rules.yaml": "jg fiscal rules",
    "evidence.yaml": "jg evidence",
}


def static_sources() -> list[dict]:
    """Hand-kept files a run reads, with checksums, for the manifest."""
    out = []
    for name, role in STATIC_FILES.items():
        p = HERE / name
        out.append(
            {
                "file": p.name,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "role": role,
            }
        )
    return out


@cache
def member_states() -> dict:
    with open(HERE / "member_states.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def name(code: str) -> str:
    ms = member_states()
    if code in ms["states"]:
        return ms["states"][code]["name"]
    return ms["aggregates"].get(code, code)


def euro_members() -> tuple[str, ...]:
    return tuple(c for c, s in member_states()["states"].items() if s["euro"])


class Value(float):
    """A float that remembers its publisher flag ('' when none)."""

    flag: str

    def __new__(cls, v, flag=""):
        obj = super().__new__(cls, v)
        obj.flag = flag or ""
        return obj

    @property
    def low_reliability(self) -> bool:
        return LOW_RELIABILITY in self.flag


MISSING = Value(math.nan, "missing")


def is_missing(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


class Lookup:
    """Fast single-value lookups in one table, keyed on the given columns."""

    def __init__(self, df: pd.DataFrame, keys: list[str]):
        self.keys = keys
        d = df.dropna(subset=["obs_value"])
        flags = d["obs_flag"].fillna("").astype(str).str.strip()
        self._map = {
            tuple(k): (float(v), f)
            for k, v, f in zip(
                d[keys].itertuples(index=False, name=None),
                d["obs_value"],
                flags,
                strict=True,
            )
        }

    def get(self, **kw) -> Value:
        key = tuple(kw[k] for k in self.keys)
        hit = self._map.get(key)
        return MISSING if hit is None else Value(*hit)


@cache
def lookup(name: str, keys: tuple[str, ...], where: tuple = ()) -> Lookup:
    """A cached ``Lookup`` on ``frame(name)``, optionally filtered first by
    ``where``: (column, value) pairs. Building one takes most of a run's
    time, and the tables do not change while the process runs."""
    df = frame(name)
    for col, val in where:
        df = df[df[col] == val]
    return Lookup(df, list(keys))


@cache
def vacancies_by_geo() -> dict:
    """Unadjusted quarterly vacancy counts, split by state once per process."""
    v = frame("jvs_q_nace2")
    v = v[v["s_adj"] == "NSA"].dropna(subset=["obs_value"])
    return {geo: g for geo, g in v.groupby("geo")}
