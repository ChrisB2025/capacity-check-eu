"""What European schemes and EU instruments show, hand-kept in
``evidence.yaml``.

Each scheme carries its sources and a ``status``: ``confirmed`` when every
figure was read on the cited page, ``unconfirmed`` otherwise. The file as a
whole is ``verified: false`` until a second person has checked it. Nothing
here enters a calculation; the pages set these figures beside the
modeller's own.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
EVIDENCE_YAML = HERE / "evidence.yaml"
REQUIRED = ("key", "name", "country", "years", "finding", "sources", "status")
STATUSES = ("confirmed", "unconfirmed")


@cache
def load() -> dict:
    with open(EVIDENCE_YAML, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    for item in doc.get("schemes", []) + doc.get("precedents", []):
        missing = [k for k in REQUIRED if k not in item]
        if missing:
            raise ValueError(f"evidence {item.get('key')}: missing {missing}")
        if item["status"] not in STATUSES:
            raise ValueError(f"evidence {item['key']}: status {item['status']!r}")
        for s in item["sources"]:
            if not s.get("url") or not s.get("name"):
                raise ValueError(f"evidence {item['key']}: a source lacks name or url")
    return doc


def clear_cache() -> None:
    load.cache_clear()


def schemes() -> list[dict]:
    return list(load().get("schemes", []))


def precedents() -> list[dict]:
    return list(load().get("precedents", []))


def for_country(geo: str) -> list[dict]:
    return [s for s in schemes() if s["country"] == geo]


def meta() -> dict:
    d = load()
    return {"as_of": d.get("as_of"), "verified": bool(d.get("verified"))}
