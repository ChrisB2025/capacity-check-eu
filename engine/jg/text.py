"""The Job Guarantee modeller's own text: glossary, label and limits.

Kept apart from ``engine/text.py`` so the capacity check's pages and
documents cannot change when this tool's wording does. The files live with
the others in ``engine/text/`` (``jg_glossary.yaml``, ``jg_limits.yaml``), so
the dash test covers them. ``python -m engine jg glossary`` writes
``docs/jg/glossary.md``.
"""

from __future__ import annotations

from functools import cache

import yaml

from engine.sources._common import REPO_ROOT
from engine.text import TEXT_DIR

GLOSSARY_MD = REPO_ROOT / "docs" / "jg" / "glossary.md"


@cache
def _load(name: str) -> dict:
    with open(TEXT_DIR / f"{name}.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def glossary() -> list[dict]:
    return _load("jg_glossary")["terms"]


def groups() -> list[str]:
    return _load("jg_glossary")["groups"]


def term(slug: str) -> dict:
    for t in glossary():
        if t["slug"] == slug:
            return t
    raise KeyError(f"no Job Guarantee glossary term '{slug}'")


def label() -> str:
    return _load("jg_limits")["label"]


def provisional_note() -> str:
    return _load("jg_limits")["provisional"]


def not_claimed() -> list[str]:
    return list(_load("jg_limits")["not_claimed"])


def glossary_markdown() -> str:
    out = [
        "# Job Guarantee modeller: glossary",
        "",
        "Generated from `engine/text/jg_glossary.yaml` by `python -m engine jg "
        "glossary`; edit that file, not this one. The same text drives the "
        "tooltips and the glossary page of the Job Guarantee section.",
        "",
        f"**{label()}**",
        "",
    ]
    for g in groups():
        out += [f"## {g}", ""]
        for t in glossary():
            if t["group"] != g:
                continue
            out += [f"### {t['term']}", "", t["definition"], ""]
            out.append(f"*Why it matters.* {t['why']}")
            if t.get("caveat"):
                out += ["", f"*Limit.* {t['caveat']}"]
            src = t["source"]
            out += ["", f"*Source.* [{src['name']}]({src['url']}): {src['detail']}."]
            out.append("")
    out += ["## What the figures do not claim", ""]
    out += [f"- {s}" for s in not_claimed()]
    return "\n".join(out).rstrip() + "\n"


def write_glossary() -> str:
    GLOSSARY_MD.parent.mkdir(parents=True, exist_ok=True)
    GLOSSARY_MD.write_text(glossary_markdown(), encoding="utf-8", newline="\n")
    return str(GLOSSARY_MD)
