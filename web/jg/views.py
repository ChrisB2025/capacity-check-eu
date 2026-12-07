"""The Job Guarantee section's pages. They select and lay out stored engine
tables; nothing here computes a figure."""

from __future__ import annotations

import csv as csvlib

from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from engine.jg import assumptions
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
CSV_TABLES = ("participants", "groups", "costs", "wages", "who", "youth", "assumptions")
SORTS = ("places_share_elf", "places", "slack_per_vacancy", "net_pct_gdp", "name")


def _rows(run: JGRun, table: str) -> list[dict]:
    return [r.data for r in JGRow.objects.filter(run=run, table=table)]


def _choice(request, name: str, allowed, default: str) -> str:
    v = request.GET.get(name, default)
    return v if v in allowed else default


def _options(request) -> dict:
    """Wage and non-wage choices from the query string, with defaults."""
    wage = _choice(request, "wage", WAGES, "minimum")
    share = 0.6
    if wage == "median_share":
        try:
            share = min(max(round(float(request.GET.get("share", 0.6)), 2), 0.3), 1.0)
        except ValueError:
            share = 0.6
    return {
        "wage": wage,
        "wage_share": share,
        "nonwage": _choice(request, "nonwage", NONWAGE, "mid"),
    }


def _params_from(request) -> JGParams:
    ltu = 6 if request.GET.get("ltu") == "6" else 12
    return JGParams(
        uptake=_choice(request, "uptake", PRESETS, "mid"),
        ltu_months=ltu,
        **_options(request),
    )


def _row(run: JGRun, table: str, country: str) -> dict | None:
    r = JGRow.objects.filter(run=run, table=table, country=country).first()
    return r.data if r else None


@jg_required
def overview(request):
    """What the section is, and the EU range across the three presets."""
    ltu = 6 if request.GET.get("ltu") == "6" else 12
    opts = _options(request)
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
    run = bridge.execute(_params_from(request))
    return redirect("jg:run", run_id=run.run_id)


@jg_required
def run_detail(request, run_id):
    run = get_object_or_404(JGRun, run_id=run_id)
    costs = {r["country"]: r for r in _rows(run, "costs")}
    wages = {r["country"]: r for r in _rows(run, "wages")}
    part = [
        {**r, "cost": costs.get(r["country"]), "wage": wages.get(r["country"])}
        for r in _rows(run, "participants")
    ]
    for r in part:
        r["net_pct_gdp"] = (r["cost"] or {}).get("net_pct_gdp")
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
        },
    )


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
def glossary(request):
    groups = [
        {"name": g, "terms": [t for t in jg_text.glossary() if t["group"] == g]}
        for g in jg_text.groups()
    ]
    return render(request, "jg/glossary.html", {"groups": groups})
