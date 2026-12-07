"""The only place the Job Guarantee section calls the engine.

``execute`` runs ``engine.jg.pipeline``, saves the run as the command line
does, and stores every row of every engine table unchanged. The engine
gives the run id from the parameters and the checksums of the files a run
reads, so a stored run is reused only while those files are unchanged. No
figure is computed here.
"""

from __future__ import annotations

import time
from datetime import datetime

from django.db import transaction

from engine.jg import pipeline
from engine.jg.params import JGParams
from web.jg.models import JGRow, JGRun
from web.results.bridge import _rows
from web.results.models import DataEdition


def execute(params: JGParams) -> JGRun:
    existing = JGRun.objects.filter(run_id=pipeline.run_id_for(params)).first()
    if existing:
        return existing
    start = time.perf_counter()
    res = pipeline.run(params)
    pipeline.save(res)
    return store(res, time.perf_counter() - start)


@transaction.atomic
def store(res: pipeline.Result, seconds: float | None = None) -> JGRun:
    m = res.manifest
    JGRun.objects.filter(run_id=res.run_id).delete()
    run = JGRun.objects.create(
        run_id=res.run_id,
        created=datetime.fromisoformat(m["created"]),
        params=m["params"],
        manifest=m,
        provisional=m["provisional"],
        user_defined=res.params.uptake == "custom",
        seconds=seconds,
    )
    for s in m["sources"]:
        ed, _ = DataEdition.objects.get_or_create(
            file=s["file"], sha256=s["sha256"], role=s["role"]
        )
        run.editions.add(ed)
    rows = []
    for name, df in res.tables.items():
        for i, rec in enumerate(_rows(df)):
            rows.append(
                JGRow(
                    run=run,
                    table=name,
                    position=i,
                    country=str(rec.get("country") or rec.get("economy") or "")[:12],
                    data=rec,
                )
            )
    JGRow.objects.bulk_create(rows, batch_size=2000)
    return run


def preview(params: JGParams) -> dict:
    """Run the engine and return its tables as rows without saving or storing
    anything: the live preview. ``execute`` keeps a run."""
    res = pipeline.run(params, supply=False)
    out = {
        name: _rows(res.tables[name])
        for name in ("participants", "costs", "wages", "fiscal", "prices")
    }
    out["manifest"] = res.manifest
    return out


def import_saved(run_id: str) -> JGRun:
    """Load a run saved by ``python -m engine jg run`` into the database."""
    return store(pipeline.load(run_id))
