"""The Job Guarantee section's pages. They select and lay out stored engine
tables; nothing here computes a figure."""

from __future__ import annotations

import csv as csvlib

from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from engine.jg import assumptions
from engine.jg import text as jg_text
from engine.jg.params import GROUP_LABELS, GROUPS, UPTAKE_LABELS, JGParams
from web.jg import bridge
from web.jg.access import jg_required
from web.jg.models import JGRow, JGRun

AGGREGATES = ("EU27_2020", "EA21")
PRESETS = ("low", "mid", "high")
CSV_TABLES = ("participants", "groups", "who", "youth", "assumptions")


def _rows(run: JGRun, table: str) -> list[dict]:
    return [r.data for r in JGRow.objects.filter(run=run, table=table)]


def _params_from(request) -> JGParams:
    uptake = request.GET.get("uptake", "mid")
    if uptake not in PRESETS:
        uptake = "mid"
    try:
        ltu = int(request.GET.get("ltu", 12))
    except ValueError:
        ltu = 12
    return JGParams(uptake=uptake, ltu_months=ltu if ltu in (6, 12) else 12)


@jg_required
def overview(request):
    """What the section is, and the EU range across the three presets."""
    ltu = 6 if request.GET.get("ltu") == "6" else 12
    presets = []
    for u in PRESETS:
        run = bridge.execute(JGParams(uptake=u, ltu_months=ltu))
        eu = JGRow.objects.filter(run=run, table="participants", country="EU27_2020")
        presets.append({"uptake": u, "label": UPTAKE_LABELS[u], "run": run,
                        "eu": eu.first().data if eu.exists() else None})  # fmt: skip
    return render(request, "jg/overview.html", {"presets": presets, "ltu": ltu})


@jg_required
def start(request):
    """A preset from the overview's form: run it (or find it) and show it."""
    run = bridge.execute(_params_from(request))
    return redirect("jg:run", run_id=run.run_id)


@jg_required
def run_detail(request, run_id):
    run = get_object_or_404(JGRun, run_id=run_id)
    part = _rows(run, "participants")
    states = [r for r in part if r["country"] not in AGGREGATES]
    aggs = {r["country"]: r for r in part if r["country"] in AGGREGATES}
    order = request.GET.get("sort", "places_share_elf")
    if order not in ("places_share_elf", "places", "slack_per_vacancy", "name"):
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
            "rates": [(GROUP_LABELS[g], rates.get(g)) for g in GROUPS],
            "states": states,
            "eu": aggs.get("EU27_2020"),
            "ea": aggs.get("EA21"),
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
        rows.append({"a": a, "items": items, **assumptions.review(a)})
    return render(request, "jg/assumptions.html", {"rows": rows})


@jg_required
def glossary(request):
    groups = [
        {"name": g, "terms": [t for t in jg_text.glossary() if t["group"] == g]}
        for g in jg_text.groups()
    ]
    return render(request, "jg/glossary.html", {"groups": groups})
