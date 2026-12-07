"""Command line entry point: ``python -m engine <command>``.

``fetch``          download, parse and validate every registered source
``import-figaro``  register a FIGARO file downloaded by hand from CIRCABC
``concordance``    regenerate engine/concordances/a64.csv
``gate1``          write the gate 1 coverage tables to docs/gate-1/
``sweden``         write the Sweden occupation tables for a saved run
``results``        run the full matrix and write docs/results/
``glossary``       write the threshold reference, docs/glossary.md, docs/data-ladder.md
``run``            run the model; refuses compositions not yet confirmed
``jg``             the Job Guarantee modeller: run, signoff, review-state, assumptions,
                   datacheck, testset, glossary (``fetch --group jg`` gets
                   its data)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable

from engine.sources.catalogue import PLANNED_SOURCES

EXIT_BAD_ARGS = 2
EXIT_NOT_IMPLEMENTED = 3
EXIT_SOURCE_FAILED = 4
EXIT_NOT_CONFIRMED = 5


def _loaders(force: bool) -> dict[str, Callable[[], object]]:
    from engine.sources import (
        arbetsformedlingen,
        ecfin,
        ela,
        eurostat,
        figaro,
        konj,
        scb,
    )

    return {
        "nama_10_gdp": lambda: eurostat.gdp(force),
        "nama_10_a64_e": lambda: eurostat.employment(force),
        "jvs_q_nace2": lambda: eurostat.vacancies(force),
        "figaro_2026_y2024": lambda: figaro.load_sdmx(2024, "2026", force),
        "figaro_2026_y2023": lambda: figaro.load_sdmx(2023, "2026", force),
        "ecfin": lambda: ecfin.load(force),
        "scb_yreg54bas": lambda: scb.load("scb_yreg54bas", force),
        "scb_yreg52bas": lambda: scb.load("scb_yreg52bas", force),
        "af_yrkesbarometer": lambda: arbetsformedlingen.load(force),
        "konj_construction": lambda: konj.load(force),
        "ela_shortages_2025": lambda: ela.load(force),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m engine",
        description="Capacity Check Europe model engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="Download, parse and validate sources.")
    fetch.add_argument(
        "--dry-run",
        action="store_true",
        help="List the planned sources without downloading anything.",
    )
    fetch.add_argument("--only", nargs="+", help="Only these loader keys.")
    fetch.add_argument(
        "--group",
        choices=["capacity", "jg"],
        default="capacity",
        help="Capacity check sources (default) or the Job Guarantee modeller's.",
    )
    fetch.add_argument(
        "--force", action="store_true", help="Download again even if held."
    )

    imp = sub.add_parser(
        "import-figaro", help="Register a FIGARO file downloaded from CIRCABC."
    )
    imp.add_argument("path", help="The downloaded file, unedited.")
    imp.add_argument("--edition", required=True, help="Edition year, e.g. 2025.")
    imp.add_argument("--year", type=int, required=True, help="Reference year.")

    sub.add_parser("concordance", help="Regenerate the A64 concordance.")
    sub.add_parser("gate1", help="Write the gate 1 coverage tables.")
    sub.add_parser(
        "glossary",
        help="Write the threshold reference, docs/glossary.md and docs/data-ladder.md.",
    )
    ts = sub.add_parser("testset", help="Regenerate the fixed test set fixtures.")
    ts.add_argument(
        "--provisional",
        action="store_true",
        help="Allow a composition not yet confirmed.",
    )
    sw = sub.add_parser("sweden", help="Sweden occupation tables for one run.")
    sw.add_argument("run_id", help="A saved run in data/processed/runs/.")
    rs = sub.add_parser("results", help="Run the full matrix; write docs/results.")
    rs.add_argument(
        "--provisional",
        action="store_true",
        help="Allow compositions not yet confirmed.",
    )
    g2 = sub.add_parser("gate2", help="Run the gate 2 checks and write tables.")
    g2.add_argument(
        "--provisional",
        action="store_true",
        help="Allow a composition not yet confirmed.",
    )

    jg = sub.add_parser("jg", help="The Job Guarantee modeller.")
    jg_sub = jg.add_subparsers(dest="jg_command", required=True)
    jg_run = jg_sub.add_parser("run", help="Run and save one Job Guarantee run.")
    jg_run.add_argument("--uptake", choices=["low", "mid", "high"], default="mid")
    jg_run.add_argument("--ltu-months", type=int, choices=[6, 12], default=12)
    jg_run.add_argument("--year", type=int, default=2025)
    jg_sign = jg_sub.add_parser("signoff", help="Record a review of an assumption.")
    jg_sign.add_argument("key", help="The assumption's key in assumptions.yaml.")
    jg_sign.add_argument("--by", required=True, help="Reviewer, with organisation.")
    jg_sign.add_argument("--on", required=True, help="Date of review, YYYY-MM-DD.")
    jg_sign.add_argument("--note", default="", help="Optional note.")
    jg_sub.add_parser(
        "assumptions", help="List the assumptions and their review status."
    )
    jg_rev = jg_sub.add_parser(
        "review-state", help="Record a review of a member state's reference figure."
    )
    jg_rev.add_argument("state", help="Member state code, e.g. FR or EL.")
    jg_rev.add_argument("--by", required=True, help="Reviewer, with organisation.")
    jg_rev.add_argument("--on", required=True, help="Date of review, YYYY-MM-DD.")
    jg_rev.add_argument("--note", default="", help="Optional note.")
    jg_sub.add_parser(
        "state-reviews", help="List each state's reference figure and review status."
    )
    jg_sub.add_parser("datacheck", help="Write docs/jg/data-check.md.")
    jg_sub.add_parser("testset", help="Regenerate the Job Guarantee fixtures.")
    jg_sub.add_parser("glossary", help="Write docs/jg/glossary.md.")

    run = sub.add_parser("run", help="Run the model for one shock.")
    run.add_argument(
        "--shock",
        type=float,
        default=1.0,
        help="Shock size as a percentage of 2024 GDP, from 0.5 to 2.",
    )
    run.add_argument("--edition", default="2026", help="FIGARO edition year.")
    run.add_argument("--year", type=int, default=2024, help="FIGARO reference year.")
    run.add_argument("--composition", default="standard")
    run.add_argument(
        "--application", choices=["simultaneous", "own"], default="simultaneous"
    )
    run.add_argument("--slack", choices=["ecfin", "vacancy"], default="ecfin")
    run.add_argument("--pressure-low", type=float, default=0.02)
    run.add_argument("--pressure-high", type=float, default=0.05)
    run.add_argument(
        "--provisional",
        action="store_true",
        help="Allow a composition not yet confirmed; the run is marked provisional.",
    )
    return parser


def cmd_fetch(args: argparse.Namespace) -> int:
    if args.dry_run:
        for src in PLANNED_SOURCES:
            print(f"{src.key:20s} [{src.layer}] {src.publisher}: {src.dataset}")
            print(f"{'':20s} {src.location}")
        return 0
    if args.group == "jg":
        from engine.sources import eurostat_jg

        loaders = eurostat_jg.loaders(args.force)
    else:
        loaders = _loaders(args.force)
    keys = args.only or list(loaders)
    unknown = set(keys) - set(loaders)
    if unknown:
        print(f"Unknown loader keys: {sorted(unknown)}", file=sys.stderr)
        return EXIT_BAD_ARGS
    failed = []
    for key in keys:
        print(f"{key} ...", flush=True)
        try:
            loaders[key]()
        except Exception as exc:  # report every failure, then carry on
            failed.append(key)
            print(f"  FAILED: {exc}", file=sys.stderr)
        else:
            print("  ok")
    if args.group == "capacity":
        print(
            "FIGARO 2025 edition is not fetched automatically: download it from "
            "CIRCABC and run `python -m engine import-figaro`.",
            file=sys.stderr,
        )
    return EXIT_SOURCE_FAILED if failed else 0


def cmd_import_figaro(args: argparse.Namespace) -> int:
    from engine.sources import figaro

    raw = figaro.import_circabc(args.path, args.edition, args.year)
    print(f"{raw.path.name}  {raw.sha256}")
    _, out, checks = figaro.load_circabc(args.edition, args.year)
    print(out)
    print(json.dumps(checks, indent=1))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    if not 0.5 <= args.shock <= 2.0:
        print("--shock must be between 0.5 and 2.", file=sys.stderr)
        return EXIT_BAD_ARGS
    from engine import cdm, pipeline
    from engine.params import RunParams, Thresholds
    from engine.shock import CompositionNotConfirmed

    params = RunParams(
        shock_pct=args.shock,
        edition=str(args.edition),
        ref_year=args.year,
        composition=args.composition,
        application=args.application,
        slack_indicator=args.slack,
        thresholds=Thresholds(
            pressure_low=args.pressure_low, pressure_high=args.pressure_high
        ),
    )
    try:
        result = pipeline.run(params, allow_unconfirmed=args.provisional)
    except CompositionNotConfirmed as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_NOT_CONFIRMED
    except FileNotFoundError as exc:
        print(f"Missing input: {exc.filename or exc}", file=sys.stderr)
        return EXIT_BAD_ARGS
    out = pipeline.save(result)
    cdm_dir = out / "cdm"
    cdm_dir.mkdir(exist_ok=True)
    for name, df in cdm.write(result).items():
        df.to_csv(cdm_dir / f"{name}.csv", index=False, lineterminator=chr(10))
    print(out)
    return 0


def cmd_jg(args: argparse.Namespace) -> int:
    from engine.jg import assumptions

    if args.jg_command == "run":
        from engine.jg import pipeline
        from engine.jg.params import JGParams

        res = pipeline.run(
            JGParams(year=args.year, uptake=args.uptake, ltu_months=args.ltu_months)
        )
        print(pipeline.save(res))
        return 0
    if args.jg_command == "signoff":
        try:
            entry = assumptions.sign(args.key, args.by, args.on, args.note)
        except (KeyError, ValueError) as exc:
            print(f"Not signed: {exc}", file=sys.stderr)
            return EXIT_BAD_ARGS
        print(json.dumps(entry, indent=1))
        return 0
    if args.jg_command == "review-state":
        from engine.jg import state_review

        try:
            entry = state_review.review_state(
                args.state.upper(), args.by, args.on, args.note
            )
        except ValueError as exc:
            print(f"Not recorded: {exc}", file=sys.stderr)
            return EXIT_BAD_ARGS
        print(json.dumps(entry, indent=1))
        return 0
    if args.jg_command == "state-reviews":
        from engine.jg import state_review
        from engine.sources._common import EU27

        for r in state_review.reviews_table(EU27).to_dict("records"):
            who = (
                f" ({r['reviewed_by']}, {r['reviewed_on']})" if r["reviewed_by"] else ""
            )
            print(f"{r['country']}  {r['status']}{who}")
        return 0
    if args.jg_command == "assumptions":
        for a in assumptions.load().values():
            r = assumptions.review(a)
            who = (
                f" ({r['reviewed_by']}, {r['reviewed_on']})" if r["reviewed_by"] else ""
            )
            print(f"{a.key:24s} {r['status']}{who}")
        return 0
    if args.jg_command == "datacheck":
        from engine.jg import datacheck

        print(datacheck.write())
        return 0
    if args.jg_command == "testset":
        from engine.jg import testset as jg_testset

        print(jg_testset.generate())
        return 0
    if args.jg_command == "glossary":
        from engine.jg import text as jg_text

        print(jg_text.write_glossary())
        return 0
    return EXIT_BAD_ARGS


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "fetch":
        return cmd_fetch(args)
    if args.command == "jg":
        return cmd_jg(args)
    if args.command == "import-figaro":
        return cmd_import_figaro(args)
    if args.command == "concordance":
        from engine import concordance

        print(concordance.write())
        return 0
    if args.command == "testset":
        from engine import testset

        print(testset.generate(allow_unconfirmed=args.provisional))
        return 0
    if args.command == "gate2":
        from engine import gate2
        from engine.shock import CompositionNotConfirmed

        try:
            summary = gate2.run(allow_unconfirmed=args.provisional)
        except CompositionNotConfirmed as exc:
            print(str(exc), file=sys.stderr)
            return EXIT_NOT_CONFIRMED
        brief = {k: v for k, v in summary.items() if k != "runs"}
        print(json.dumps(brief, indent=1))
        return 0
    if args.command == "sweden":
        from engine import pipeline, sweden

        res = pipeline.load(args.run_id)
        out = pipeline.RUNS_DIR / args.run_id
        for name, df in sweden.run(res).items():
            df.to_csv(out / f"{name}.csv", index=False, lineterminator=chr(10))
            print(out / f"{name}.csv")
        return 0
    if args.command == "results":
        from engine import results
        from engine.shock import CompositionNotConfirmed

        try:
            summary = results.run(allow_unconfirmed=args.provisional)
        except CompositionNotConfirmed as exc:
            print(str(exc), file=sys.stderr)
            return EXIT_NOT_CONFIRMED
        print(json.dumps({k: summary[k] for k in ("base_run", "runs", "edition_test")}))
        return 0
    if args.command == "glossary":
        from engine import sensitivity, text

        try:
            print(sensitivity.write_reference())
        except FileNotFoundError:
            print("Employment data not held: reference table kept.", file=sys.stderr)
        text._load.cache_clear()
        text._reference_values.cache_clear()
        print(text.write_glossary())
        print(text.write_data_ladder())
        return 0
    if args.command == "gate1":
        from engine import gate1

        print(json.dumps(gate1.run(), indent=1))
        return 0
    return cmd_run(args)
