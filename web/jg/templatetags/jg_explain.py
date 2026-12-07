"""Tooltips for the Job Guarantee section, from engine/text/jg_glossary.yaml.

``{% jg_term "uptake" %}`` shows the term with a "?" button;
``{% jg_term "uptake" "Uptake preset" %}`` shows other words. Same markup and
script as the capacity check's ``{% term %}``, with this tool's glossary.
"""

from __future__ import annotations

import itertools

from django import template
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from engine.jg import text

register = template.Library()

_ids = itertools.count(1)


@register.simple_tag
def jg_term(slug: str, label: str | None = None):
    t = text.term(slug)
    tip_id = f"jgtip-{next(_ids)}"
    src = t["source"]
    parts = [
        format_html('<span class="term-def">{}</span>', t["definition"]),
        format_html(
            '<span class="term-why"><b>Why it matters.</b> {}</span>', t["why"]
        ),
    ]
    if t.get("caveat"):
        parts.append(
            format_html('<span class="term-why"><b>Limit.</b> {}</span>', t["caveat"])
        )
    parts.append(
        format_html(
            '<span class="term-src"><b>Source.</b> <a href="{}" target="_blank" '
            'rel="noopener">{}</a>, {}.</span>',
            src["url"],
            src["name"],
            src["detail"],
        )
    )
    parts.append(
        format_html(
            '<a class="term-more" href="{}#{}">In the glossary</a>',
            reverse("jg:glossary"),
            slug,
        )
    )
    tip = format_html(
        '<span role="tooltip" id="{}" class="term-tip">{}</span>',
        tip_id,
        format_html_join("", "{}", ((p,) for p in parts)),
    )
    return format_html(
        '<span class="term">{}<button type="button" class="term-btn" '
        'aria-describedby="{}" aria-label="What is {}?">?</button>{}</span>',
        label if label is not None else t["term"],
        tip_id,
        t["term"],
        tip,
    )


@register.simple_tag
def jg_label():
    return text.label()


@register.simple_tag
def jg_provisional_note():
    return text.provisional_note()


@register.filter
def balance(v, digits=1):
    """A deficit as a positive share of GDP reads "deficit 5.1%"; a surplus
    (negative) reads "surplus 3.6%"."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "n/a"
    if f != f:
        return "n/a"
    word = "deficit" if f >= 0 else "surplus"
    return f"{word} {abs(f) * 100:.{int(digits)}f}%"
