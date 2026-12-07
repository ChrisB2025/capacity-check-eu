"""Named assumptions and their reviews.

Every judgement the modeller makes is an ``Assumption`` in
``assumptions.yaml``. A reviewer signs one off with
``python -m engine jg signoff``, which writes ``signoffs.yaml``. A sign-off
holds a fingerprint of the assumption's label, value, unit and description,
so it lapses the moment any of them changes (the pattern of MMTUK's UK
resource check). Both files live in the repository, not the database, so a
run gives the same answer on the command line, on a laptop and on the server.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ASSUMPTIONS_YAML = HERE / "assumptions.yaml"
SIGNOFFS_YAML = HERE / "signoffs.yaml"
KINDS = ("number", "table", "method")


@dataclass(frozen=True)
class Assumption:
    key: str
    group: str
    label: str
    kind: str
    unit: str
    value: object
    description: str
    source: dict = field(hash=False)
    set_by: str = ""

    def fingerprint(self) -> str:
        blob = json.dumps(
            {
                "key": self.key,
                "label": self.label,
                "value": self.value,
                "unit": self.unit,
                "description": self.description,
            },
            sort_keys=True,
        ).encode()
        return hashlib.sha256(blob).hexdigest()

    def with_value(self, value) -> Assumption:
        """A copy with another value (a slider setting). Its fingerprint
        differs, so no sign-off covers it."""
        return Assumption(
            self.key,
            self.group,
            self.label,
            self.kind,
            self.unit,
            value,
            self.description,
            self.source,
            "Changed for this run",
        )


@cache
def _read(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def clear_cache() -> None:
    _read.cache_clear()


def load() -> dict[str, Assumption]:
    out = {}
    for a in _read(ASSUMPTIONS_YAML)["assumptions"]:
        out[a["key"]] = Assumption(
            key=a["key"],
            group=a["group"],
            label=a["label"],
            kind=a["kind"],
            unit=a["unit"],
            value=a["value"],
            description=" ".join(str(a["description"]).split()),
            source=dict(a["source"]),
            set_by=a.get("set_by", ""),
        )
    return out


def get(key: str) -> Assumption:
    return load()[key]


def signoffs() -> list[dict]:
    return list(_read(SIGNOFFS_YAML).get("signoffs") or [])


def review(a: Assumption) -> dict:
    """Review status of one assumption as it stands."""
    current = None
    lapsed = None
    for s in signoffs():
        if s["key"] != a.key:
            continue
        if s["fingerprint"] == a.fingerprint():
            current = s
        else:
            lapsed = s
    if current:
        return {
            "status": "signed off",
            "reviewed_by": current["reviewed_by"],
            "reviewed_on": str(current["reviewed_on"]),
        }
    if lapsed:
        return {
            "status": "changed since review",
            "reviewed_by": lapsed["reviewed_by"],
            "reviewed_on": str(lapsed["reviewed_on"]),
        }
    return {"status": "not yet reviewed", "reviewed_by": "", "reviewed_on": ""}


def table(used: list[Assumption]) -> pd.DataFrame:
    """The assumptions a run used, with their review status, for display."""
    rows = []
    for a in used:
        r = review(a)
        rows.append(
            {
                "key": a.key,
                "group": a.group,
                "label": a.label,
                "kind": a.kind,
                "unit": a.unit,
                "value": a.value if a.kind == "method" else json.dumps(a.value),
                "description": a.description,
                "source_name": a.source["name"],
                "source_url": a.source["url"],
                "source_detail": a.source["detail"],
                "set_by": a.set_by,
                "status": r["status"],
                "reviewed_by": r["reviewed_by"],
                "reviewed_on": r["reviewed_on"],
                "fingerprint": a.fingerprint(),
            }
        )
    return pd.DataFrame(rows)


def all_signed(used: list[Assumption]) -> bool:
    return all(review(a)["status"] == "signed off" for a in used)


def sign(key: str, by: str, on: str, note: str = "") -> dict:
    """Record a review of ``key`` as it stands now; returns the entry."""
    a = get(key)
    dt.date.fromisoformat(on)  # refuse anything that is not a date
    if not by.strip():
        raise ValueError("a sign-off needs the reviewer's name")
    entries = [
        s
        for s in signoffs()
        if not (s["key"] == key and s["fingerprint"] == a.fingerprint())
    ]
    entry = {
        "key": key,
        "fingerprint": a.fingerprint(),
        "reviewed_by": by.strip(),
        "reviewed_on": on,
        "note": note.strip(),
    }
    entries.append(entry)
    header = "".join(
        line
        for line in SIGNOFFS_YAML.read_text(encoding="utf-8").splitlines(True)
        if line.startswith("#")
    )
    body = yaml.safe_dump({"signoffs": entries}, sort_keys=False, allow_unicode=True)
    SIGNOFFS_YAML.write_text(header + body, encoding="utf-8", newline="\n")
    clear_cache()
    return entry


def source_files() -> list[dict]:
    """The two files as run inputs, with checksums, for the manifest."""
    return [
        {
            "file": p.name,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "role": role,
        }
        for p, role in (
            (ASSUMPTIONS_YAML, "jg assumptions"),
            (SIGNOFFS_YAML, "jg sign-offs"),
        )
    ]
