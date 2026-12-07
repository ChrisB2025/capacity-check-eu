"""The Job Guarantee section's pages. They select and lay out stored engine
tables; nothing here computes a figure."""

from __future__ import annotations

import csv as csvlib
import json
from functools import lru_cache
from pathlib import Path

from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from engine.jg import assumptions, evidence, fiscal, participants, state_review
from engine.jg import data as jgdata
from engine.jg import text as jg_text
from engine.jg.params import (
    GROUP_LABELS,
    GROUPS,
    NONWAGE,
    NONWAGE_LABELS,
    UPTAKE_LABELS,
    WAGE_LABELS,
    WAGES,
    JGParams,
)
from web.jg import bridge
from web.jg.access import jg_required
from web.jg.models import JGRow, JGRun

AGGREGATES = ("EU27_2020", "EA21")
PRESETS = ("low", "mid", "high")
CSV_TABLES = (
    "participants",
    "groups",
    "costs",
    "wages",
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
    "who",
    "youth",
    "assumptions",
)
SORTS = ("places_share_elf", "places", "slack_per_vacancy", "net_pct_gdp", "name")


def _rows(run: JGRun, table: str) -> list[dict]:
    return [r.data for r in JGRow.objects.filter(run=run, table=table)]


HISTORY_YEARS = (2009, 2013, 2015, 2020)  # columns of the run page's table

# The regional map: NUTS 2 outlines (web/tools/build_map.py --regions), and
# bins of the long-term unemployment rate with the capacity map's blue ramp.
REGION_MAP_FILE = Path(__file__).parent / "static" / "jg" / "regions_map.json"
REGION_BINS = (0.0, 0.01, 0.02, 0.03, 0.05, 0.08)
REGION_COLOURS = ("#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#104281")
REGION_LABELS = ("under 1%", "1 to 2%", "2 to 3%", "3 to 5%", "5 to 8%", "8% or more")


@lru_cache(maxsize=1)
def _region_map() -> dict:
    return json.loads(REGION_MAP_FILE.read_text(encoding="utf-8"))


def _region_rows(run: JGRun, country: str | None = None) -> list[dict]:
    names = _region_map()["names"]
    qs = JGRow.objects.filter(run=run, table="regions")
    if country:
        qs = qs.filter(country=country)
    return [
        {
            **r.data,
            "name": names.get(r.data["region"], r.data["region"]),
            "state": jgdata.name(r.data["country"]),
        }
        for r in qs
    ]


def _by_rate(rows: list[dict]) -> list[dict]:
    return sorted(
        rows, key=lambda r: (r["ltu_rate"] is None, -(r["ltu_rate"] or 0), r["name"])
    )


def _colour(rate) -> str | None:
    if rate is None:
        return None
    band = max(i for i, b in enumerate(REGION_BINS) if rate >= b)
    return REGION_COLOURS[band]


def _history(run: JGRun, states: list[dict]) -> dict:
    """The stored history rows arranged for the run page: the EU line and a
    table of a few years per state, alphabetical."""
    rows = _rows(run, "history")
    if not rows:
        return {}
    years = sorted({r["year"] for r in rows})
    shown = [y for y in HISTORY_YEARS if y in years]
    if years[-1] not in shown:
        shown.append(years[-1])
    by = {(r["country"], r["year"]): r for r in rows}
    cost_years = [
        y for y in shown if (by.get(("EU27_2020", y)) or {}).get("net_meur") is not None
    ]
    return {
        "eu": [r for r in rows if r["country"] == "EU27_2020"],
        "ea": [r for r in rows if r["country"] == "EA21"],
        "shown": shown,
        "cost_years": cost_years,
        "states": [
            {
                "country": s["country"],
                "name": s["name"],
                "places": [
                    (by.get((s["country"], y)) or {}).get("places") for y in shown
                ],
                "net": [
                    (by.get((s["country"], y)) or {}).get("net_pct_gdp")
                    for y in cost_years
                ],
            }
            for s in sorted(states, key=lambda s: s["name"])
        ],
    }


def _choice(q, name: str, allowed, default: str) -> str:
    v = q.get(name, default)
    return v if v in allowed else default


def _number(q, name: str, default: float, low: float, high: float) -> float:
    try:
        v = float(q.get(name, default))
    except (TypeError, ValueError):
        return default
    return default if v != v else min(max(v, low), high)  # v != v: NaN


def _options(q) -> dict:
    """Wage and non-wage choices from a query string or form, with defaults."""
    wage = _choice(q, "wage", WAGES, "minimum")
    share = 0.6
    if wage == "median_share":
        if "share_pct" in q:  # the explore page's slider, in per cent
            share = round(_number(q, "share_pct", 60, 30, 100)) / 100
        else:
            share = round(_number(q, "share", 0.6, 0.3, 1.0), 2)
    return {
        "wage": wage,
        "wage_share": share,
        "nonwage": _choice(q, "nonwage", NONWAGE, "mid"),
    }


def _ltu(q) -> int:
    return 6 if q.get("ltu") == "6" else 12


def _params_from(q) -> JGParams:
    return JGParams(
        uptake=_choice(q, "uptake", PRESETS, "mid"), ltu_months=_ltu(q), **_options(q)
    )


def _row(run: JGRun, table: str, country: str) -> dict | None:
    r = JGRow.objects.filter(run=run, table=table, country=country).first()
    return r.data if r else None


@jg_required
def overview(request):
    """What the section is, and the EU range across the three presets."""
    ltu = _ltu(request.GET)
    opts = _options(request.GET)
    presets = []
    for u in PRESETS:
        run = bridge.execute(JGParams(uptake=u, ltu_months=ltu, **opts))
        presets.append(
            {
                "uptake": u,
                "label": UPTAKE_LABELS[u],
                "run": run,
                "eu": _row(run, "participants", "EU27_2020"),
                "cost": _row(run, "costs", "EU27_2020"),
                "fiscal": _row(run, "fiscal", "EU27_2020"),
            }
        )
    return render(
        request,
        "jg/overview.html",
        {
            "presets": presets,
            "ltu": ltu,
            "opts": opts,
            "wage_labels": WAGE_LABELS,
            "nonwage_labels": NONWAGE_LABELS,
        },
    )


@jg_required
def start(request):
    """A choice from a form or link: run it (or find it) and show it."""
    run = bridge.execute(_params_from(request.GET))
    return redirect("jg:run", run_id=run.run_id)


@jg_required
def run_detail(request, run_id):
    run = get_object_or_404(JGRun, run_id=run_id)
    costs = {r["country"]: r for r in _rows(run, "costs")}
    wages = {r["country"]: r for r in _rows(run, "wages")}
    rules = {r["country"]: r for r in _rows(run, "fiscal")}
    supply = {r["country"]: r for r in _rows(run, "supply")}
    price = {r["country"]: r for r in _rows(run, "prices")}
    part = [
        {
            **r,
            "cost": costs.get(r["country"]),
            "wage": wages.get(r["country"]),
            "fiscal": rules.get(r["country"]),
            "supply": supply.get(r["country"]),
            "price": price.get(r["country"]),
        }
        for r in _rows(run, "participants")
    ]
    revs = {r["country"]: r for r in _rows(run, "reviews")}
    for r in part:
        r["net_pct_gdp"] = (r["cost"] or {}).get("net_pct_gdp")
        r["review"] = revs.get(r["country"])
    states = [r for r in part if r["country"] not in AGGREGATES]
    aggs = {r["country"]: r for r in part if r["country"] in AGGREGATES}
    order = request.GET.get("sort", "places_share_elf")
    if order not in SORTS:
        order = "places_share_elf"
    states.sort(
        key=lambda r: (
            r[order] is None,
            r[order] if order == "name" else -(r[order] or 0),
        )
    )
    who = {r["country"]: r for r in _rows(run, "who")}
    youth = _rows(run, "youth")
    youth_states = [r for r in youth if r["country"] not in AGGREGATES]
    youth_aggs = {r["country"]: r for r in youth if r["country"] in AGGREGATES}
    rates = run.manifest.get("rates", {})
    return render(
        request,
        "jg/run.html",
        {
            "run": run,
            "p": run.params,
            "uptake_label": UPTAKE_LABELS.get(run.params["uptake"], ""),
            "wage_label": WAGE_LABELS.get(run.params.get("wage", "minimum"), ""),
            "nonwage_label": NONWAGE_LABELS.get(run.params.get("nonwage", "mid"), ""),
            "wage_labels": WAGE_LABELS,
            "nonwage_labels": NONWAGE_LABELS,
            "rates": [(GROUP_LABELS[g], rates.get(g)) for g in GROUPS],
            "states": states,
            "eu": aggs.get("EU27_2020"),
            "ea": aggs.get("EA21"),
            "aggs_list": [aggs[a] for a in AGGREGATES if a in aggs],
            "uptake_choices": [(u, UPTAKE_LABELS[u]) for u in PRESETS],
            "who": who,
            "youth_states": youth_states,
            "youth_eu": youth_aggs.get("EU27_2020"),
            "assumptions": _rows(run, "assumptions"),
            "sort": order,
            "csv_tables": CSV_TABLES,
            "group_labels": GROUP_LABELS,
            "has_fiscal": bool(rules),
            "has_supply": bool(supply),
            "has_prices": bool(price),
            "history": _history(run, states),
            "top_regions": _by_rate(_region_rows(run))[:10],
            "has_reviews": bool(revs),
            "n_reviewed": sum(r["status"] == "reviewed" for r in revs.values()),
            "rules_meta": fiscal.rules(),
        },
    )


SHORTAGE = ("elevated", "high")


def _shortage_lines(run: JGRun, country: str) -> list[dict]:
    """The state's industries where firms report labour shortage above the
    median, largest first: where participants could move on to."""
    rows = [
        r.data
        for r in JGRow.objects.filter(run=run, table="supply_lines", country=country)
        if r.data.get("slack_class") in SHORTAGE
    ]
    rows.sort(key=lambda d: -(d.get("persons_employment") or 0))
    return rows[:10]


@jg_required
def country(request, run_id, country):
    run = get_object_or_404(JGRun, run_id=run_id)
    row = JGRow.objects.filter(run=run, table="participants", country=country).first()
    if row is None:
        raise Http404
    groups = [
        r.data for r in JGRow.objects.filter(run=run, table="groups", country=country)
    ]
    who = JGRow.objects.filter(run=run, table="who", country=country).first()
    youth = JGRow.objects.filter(run=run, table="youth", country=country).first()
    cost = _row(run, "costs", country)
    return render(
        request,
        "jg/country.html",
        {
            "run": run,
            "p": run.params,
            "c": row.data,
            "groups": groups,
            "who": who.data if who else None,
            "youth": youth.data if youth else None,
            "cost": cost,
            "wage": _row(run, "wages", country),
            "fiscal": _row(run, "fiscal", country),
            "rules_meta": fiscal.rules(),
            "schemes": evidence.for_country(country),
            "supply": _row(run, "supply", country),
            "price": _row(run, "prices", country),
            "history": [
                r.data
                for r in JGRow.objects.filter(run=run, table="history", country=country)
            ],
            "regions": _by_rate(_region_rows(run, country)),
            "review": _row(run, "reviews", country),
            "checklist": [
                r.data
                for r in JGRow.objects.filter(
                    run=run, table="review_checklist", country=country
                )
            ],
            "is_reference": run.params == state_review.REFERENCE.as_dict(),
            "supply_demand": [
                r.data
                for r in JGRow.objects.filter(
                    run=run, table="supply_demand", country=country
                )
            ],
            "supply_industries": [
                r.data
                for r in JGRow.objects.filter(
                    run=run, table="supply_industries", country=country
                )
            ],
            "shortage_lines": _shortage_lines(run, country),
            "evidence_meta": evidence.meta(),
            "benefit_groups": (
                [
                    (
                        GROUP_LABELS[g],
                        cost.get(f"coverage_{g}"),
                        cost.get(f"benefit_{g}"),
                    )
                    for g in ("une_12plus", "une_6_11", "une_lt6")
                ]
                if cost
                else []
            ),
        },
    )


@jg_required
def csv(request, run_id, table):
    run = get_object_or_404(JGRun, run_id=run_id)
    if table not in CSV_TABLES:
        raise Http404
    rows = _rows(run, table)
    if not rows:
        raise Http404
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="jg_{run_id}_{table}.csv"'
    resp.write(f"# Job Guarantee run {run_id}; provisional={run.provisional}; "
               f"sources in the run manifest\n")  # fmt: skip
    resp.write(f"# {jg_text.label()}\n")
    w = csvlib.DictWriter(resp, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return resp


@jg_required
def assumption_list(request):
    """Every assumption in engine/jg/assumptions.yaml with its review status."""
    rows = []
    for a in assumptions.load().values():
        items = (
            [(GROUP_LABELS.get(k, k), v) for k, v in a.value.items()]
            if isinstance(a.value, dict)
            else None
        )
        shown = a.value
        if a.kind == "number" and "share" in a.unit:
            shown = f"{float(a.value):.0%}"
        rows.append({"a": a, "items": items, "shown": shown, **assumptions.review(a)})
    return render(request, "jg/assumptions.html", {"rows": rows})


@jg_required
def evidence_page(request):
    """European schemes and EU instruments, from engine/jg/evidence.yaml."""
    return render(
        request,
        "jg/evidence.html",
        {
            "schemes": evidence.schemes(),
            "precedents": evidence.precedents(),
            "meta": evidence.meta(),
        },
    )


@jg_required
def glossary(request):
    groups = [
        {"name": g, "terms": [t for t in jg_text.glossary() if t["group"] == g]}
        for g in jg_text.groups()
    ]
    return render(request, "jg/glossary.html", {"groups": groups})


# Live preview ------------------------------------------------------------


def _explore_params(q) -> JGParams:
    """Parameters from the explore form: one rate per group, in per cent."""
    chosen = {g: round(_number(q, f"r_{g}", 0, 0, 100)) / 100 for g in GROUPS}
    return participants.params_for_rates(chosen, _ltu(q), **_options(q))


def _live_context(params: JGParams) -> dict:
    """Lay out a preview's rows for the fragment; the engine did the sums."""
    out = bridge.preview(params)
    costs = {r["country"]: r for r in out["costs"]}
    wages = {r["country"]: r for r in out["wages"]}
    rules = {r["country"]: r for r in out["fiscal"]}
    price = {r["country"]: r for r in out["prices"]}
    rows = [
        {
            **r,
            "cost": costs.get(r["country"]),
            "wage": wages.get(r["country"]),
            "fiscal": rules.get(r["country"]),
            "price": price.get(r["country"]),
        }
        for r in out["participants"]
    ]
    m = out["manifest"]
    return {
        "states": [r for r in rows if r["country"] not in AGGREGATES],
        "aggs_list": [r for a in AGGREGATES for r in rows if r["country"] == a],
        "manifest": m,
        "preview_params": params,
        "matches_preset": params.uptake != "custom",
        "uptake_label": UPTAKE_LABELS[params.uptake],
    }


@jg_required
def explore(request):
    """Sliders for each group's uptake and the wage and cost choices, with
    figures that follow them. Nothing is stored until "Save as run"."""
    q = request.GET
    start = None
    if q.get("from"):
        start = JGRun.objects.filter(run_id=q["from"]).first()
    if start:
        p = start.params
        ltu = p.get("ltu_months", 12)
        opts = {
            "wage": p.get("wage", "minimum"),
            "wage_share": p.get("wage_share", 0.6),
            "nonwage": p.get("nonwage", "mid"),
        }
        chosen = {g: float(start.manifest["rates"][g]) for g in GROUPS}
    else:
        ltu = _ltu(q)
        opts = _options(q)
        base = JGParams(uptake=_choice(q, "uptake", PRESETS, "mid"), ltu_months=ltu)
        chosen = participants.rates(base)
    params = participants.params_for_rates(chosen, ltu, **opts)
    presets = {
        str(m): {
            u: {g: round(r[g] * 100) for g in GROUPS}
            for u, r in participants.preset_rates(m).items()
        }
        for m in (12, 6)
    }
    return render(
        request,
        "jg/explore.html",
        {
            "sliders": [(g, GROUP_LABELS[g], round(chosen[g] * 100)) for g in GROUPS],
            "ltu": ltu,
            "opts": opts,
            "share_pct": round(opts["wage_share"] * 100),
            "presets": presets,
            "preset_choices": [(u, UPTAKE_LABELS[u]) for u in PRESETS],
            "wage_labels": WAGE_LABELS,
            "nonwage_labels": NONWAGE_LABELS,
            **_live_context(params),
        },
    )


@jg_required
@require_POST
def preview(request):
    """The figures for the form as it stands, as an HTML fragment."""
    return render(
        request, "jg/_live.html", _live_context(_explore_params(request.POST))
    )


@jg_required
@require_POST
def save(request):
    """Keep the form's choices as a run (or find the run already kept)."""
    run = bridge.execute(_explore_params(request.POST))
    return redirect("jg:run", run_id=run.run_id)


@jg_required
def regions_page(request, run_id):
    """The regional map: long-term unemployment by NUTS 2 region."""
    run = get_object_or_404(JGRun, run_id=run_id)
    rows = _region_rows(run)
    if not rows:
        raise Http404
    m = _region_map()
    by = {r["region"]: r for r in rows}
    shapes = [
        {
            "d": d,
            "row": by.get(code),
            "fill": _colour((by.get(code) or {}).get("ltu_rate")),
        }
        for code, d in m["paths"].items()
    ]
    return render(
        request,
        "jg/regions.html",
        {
            "run": run,
            "p": run.params,
            "uptake_label": UPTAKE_LABELS.get(run.params["uptake"], ""),
            "viewbox": m["viewBox"],
            "map_source": m["source"],
            "shapes": shapes,
            "legend": list(zip(REGION_COLOURS, REGION_LABELS, strict=True)),
            "rows": _by_rate(rows),
            "off_map": sorted(
                (r for r in rows if r["region"] not in m["paths"]),
                key=lambda r: r["name"],
            ),
            "no_figure": sorted((n, c) for c, n in m["names"].items() if c not in by),
        },
    )


@jg_required
def reviews_page(request):
    """Each state's reference figure and whether it has been reviewed."""
    run = bridge.execute(state_review.REFERENCE)
    rows = _rows(run, "reviews")
    return render(
        request,
        "jg/reviews.html",
        {
            "run": run,
            "rows": rows,
            "n_reviewed": sum(r["status"] == "reviewed" for r in rows),
            "reference": rows[0]["reference"] if rows else "",
        },
    )
