"""A small line chart of one stored column over the years, drawn as SVG.

Layout only: the values are the run's ``history`` rows as stored; the tag
places them on the page. Years without a value leave a gap. The figures are
always in a table next to the chart.
"""

from __future__ import annotations

from django import template
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

register = template.Library()

W, H = 640, 200
LEFT, RIGHT, TOP, BOTTOM = 56, 12, 12, 28


def _label(v: float, unit: str) -> str:
    if unit == "pct":
        return f"{v * 100:.1f}%"
    if unit == "millions":
        return f"{v / 1e6:.1f}m"
    return f"{v:,.0f}"


@register.simple_tag
def jg_years_chart(rows, column: str, unit: str = "", label: str = ""):
    pts = [
        (int(r["year"]), float(r[column]))
        for r in rows
        if r.get(column) is not None and r[column] == r[column]  # not NaN
    ]
    years = sorted({int(r["year"]) for r in rows})
    if not pts or len(years) < 2:
        return ""
    top = max(v for _, v in pts) or 1.0
    y0, y1 = years[0], years[-1]

    def x(year):
        return LEFT + (year - y0) / (y1 - y0) * (W - LEFT - RIGHT)

    def y(v):
        return TOP + (1 - v / top) * (H - TOP - BOTTOM)

    # One polyline per unbroken run of years.
    have = dict(pts)
    runs, cur = [], []
    for yr in years:
        if yr in have:
            cur.append(f"{x(yr):.1f},{y(have[yr]):.1f}")
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    lines = format_html_join(
        "",
        '<polyline points="{}" fill="none" stroke="#1B4F72" stroke-width="2"/>',
        ((" ".join(r),) for r in runs),
    )
    dots = format_html_join(
        "",
        '<circle cx="{}" cy="{}" r="2.5" fill="#1B4F72">'
        "<title>{}: {}</title></circle>",
        ((f"{x(yr):.1f}", f"{y(v):.1f}", yr, _label(v, unit)) for yr, v in pts),
    )
    ticks = format_html_join(
        "",
        '<text x="{}" y="{}" text-anchor="middle">{}</text>',
        ((f"{x(yr):.1f}", H - 8, yr) for yr in years if (yr - y0) % 2 == 0 or yr == y1),
    )
    axis = format_html(
        '<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="#d6d3d1"/>'
        '<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="#e7e5e4"/>'
        '<text x="{}" y="{}" text-anchor="end">{}</text>'
        '<text x="{}" y="{}" text-anchor="end">0</text>',
        LEFT,
        H - BOTTOM,
        W - RIGHT,
        H - BOTTOM,
        LEFT,
        TOP,
        W - RIGHT,
        TOP,
        LEFT - 6,
        TOP + 4,
        _label(top, unit),
        LEFT - 6,
        H - BOTTOM + 4,
    )
    return format_html(
        '<svg viewBox="0 0 {} {}" class="h-auto w-full max-w-2xl text-[11px] '
        'fill-stone-500" role="img" aria-label="{}. The figures are in the table '
        'below.">{}{}{}{}</svg>',
        W,
        H,
        label,
        axis,
        mark_safe(ticks),
        lines,
        dots,
    )
