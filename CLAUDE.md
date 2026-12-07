# capacity-check-eu (Capacity Check Europe)

Research tool for MML Europe members, opened from the mml-eu Labs page by a signed hand-off (`web/results/sso.py`).

## Hosting (OVH server since 28 Nov 2026)

Moved off Railway on 28 November 2026. The Railway services are stopped and will be deleted; anything below that still says Railway is history.

- **Where it runs:** the OVH VPS (57.129.197.32, UK), Docker Compose in `/srv/capacity-check-eu` (`web`). Caddy in front with Let's Encrypt certificates.
- **Addresses:** labs.modernmoneylab.eu. Cloudflare proxies every name (orange cloud), and the server accepts web traffic only from Cloudflare: a new hostname must be proxied or it will not load.
- **Deploying:** merging to `main` runs `.github/workflows/deploy-vps.yml`, which sends the commit to the server; the server builds the image, restarts the project and goes back to the previous version if the new one is not healthy. Watch it in the repo's Actions tab. Roll back on the server: `sudo /srv/ops/bin/deploy-run capacity-check-eu rollback`.
- **Settings and secrets:** `/srv/capacity-check-eu/app.env` (readable by root only). After a change: `cd /srv/capacity-check-eu && sudo docker compose up -d`. Railway variables no longer do anything.
- **Logs:** `cd /srv/capacity-check-eu && sudo docker compose logs -f`, or Dozzle on the server (SSH tunnel to port 8081).
- **Commands in the container** (replaces `railway ssh`): `cd /srv/capacity-check-eu && sudo docker compose exec web <command>`.
- **Database:** `capacity_check` in the server's shared Postgres 18 container: `sudo docker exec -it postgres-postgres-1 psql -U postgres -d capacity_check`.
- **Data:** `/srv/capacity-check-eu/data` (mounted at `/data`), in the nightly backup.
- **Labs sign-in from mml-eu:** `SSO_SHARED_SECRET` must stay identical to mml-eu's `LABS_SHARED_SECRET`.
- **Server access:** `ssh -i ~/.ssh/ovh_vps_ed25519 ubuntu@57.129.197.32` from Chris's PC. Server layout, backups (nightly, encrypted, off-site) and restore notes: `C:\Users\chris\Dev\infra-migration` (`MIGRATION_PLAN.md`, `vps/`, `vps/backups/RESTORE.md`).


## Job Guarantee modeller (`/jg/`, since 7 Dec 2026)

A second tool in the same app: how many places a Job Guarantee would need in each member state, and (in later stages) what it costs, how it sits beside the EU fiscal rules and what it does to prices. Plan, stages and judgement calls: `docs/decisions.md` (7 December 2026 onward).

- **Separate from the capacity check.** Engine in `engine/jg/` (own params, assumptions, pipeline, test set), web app `web/jg/` (`JGRun`, `JGRow`, own bridge), text in `engine/text/jg_*.yaml`, runs saved to `data/processed/jg_runs/`. Never change the capacity check's results, run ids or pages for it: `python -m engine testset` must give no diff, and `results/base.html` must render byte for byte the same while `JG_ACCESS` is off (its brand, nav and footer are blocks `jg/base.html` overrides).
- **Access:** `JG_ACCESS` = `off` (default, 404) / `staff` / `login`, checked by `web/jg/access.py:jg_required` because `PUBLIC_READ_ONLY` opens every path.
- **Data:** `python -m engine fetch --group jg` (never a bare `fetch` to add JG data). Files are `data/processed/jg_*.parquet`; copy new raw files and parquets to `/srv/capacity-check-eu/data` on the server before switching `JG_ACCESS` on. Coverage: `python -m engine jg datacheck` (`docs/jg/data-check.md`).
- **Assumptions:** `engine/jg/assumptions.yaml`, reviews via `python -m engine jg signoff KEY --by "Name, Org" --on YYYY-MM-DD`; a review lapses when the wording or value changes. Runs are provisional until every assumption they use is reviewed.
- **Try your own figures** (`/jg/explore/`): sliders per group, wage and costs; `jg:preview` (POST, HTMX fragment `jg/_live.html`) runs the engine through `bridge.preview` and stores nothing; `jg:save` keeps a run via `bridge.execute`. Rates equal to a preset's give the preset's run (`participants.params_for_rates`). Engine tables are indexed once per process (`engine/jg/data.py:lookup`, cleared by `clear_cache()`): build new lookups with it, not `data.Lookup` directly.
- **Fiscal rules, NAWRU, poverty line** (`engine/jg/fiscal.py`, table `fiscal`): latest deficit and debt (`gov_10dd_edpt1`), the deficit with the run's net cost added (a sum, never called a forecast), net expenditure as a range (gross; gross less benefits saved), AMECO NAWRU as people (`engine/sources/ameco_jg.py`, forecast years flagged `f`), net pay against the single-adult poverty line (`ilc_li01`). Procedure status, the defence escape clause and the euro / non-euro wording are hand-kept in `engine/jg/fiscal_rules.yaml` (dated, `verified: false`). Euro states: "rules-bound issuers of the euro".
- **Evidence** (`/jg/evidence/`, `engine/jg/evidence.py`): European schemes and EU precedents in `engine/jg/evidence.yaml`, each with sources and `confirmed` / `unconfirmed`; shown beside the figures, never used in a sum. Both YAML files are in every run's sources, so editing them gives new run ids.
- **Supply chain** (`engine/jg/supply_chain.py`, tables `supply`, `supply_demand`, `supply_industries`, `supply_lines`): non-wage purchases (`engine/jg/purchases.yaml`, `status: proposed`) plus participants' extra spending (household pattern, FIGARO `P3_S14`) through the capacity check's own `shock.spend_vector` and `pipeline.assess`; the Leontief inverse is memory-mapped (`io_model.model(..., mmap=True)`). Changes to `assess` or `spend_vector` must keep the capacity fixed set identical. The live preview skips it (`pipeline.run(params, supply=False)`).
- **Prices** (`engine/prices.py`, generic Leontief price model on FIGARO's EU block, cached in `data/processed/prices_<edition>_y<year>.npz`; `engine/jg/prices_jg.py`, table `prices`): zero at the minimum wage by construction; above the floor, the low-wage share by section (`earn_ses_pub1n`) gives the pay bill rise, traced to household baskets. Always "cost pass-through estimate, not an inflation forecast". Copy the price cache to the server: a web worker cannot build it.
- **Commands:** `python -m engine jg run|assumptions|signoff|datacheck|testset|glossary`. Tests: `tests/test_jg.py`.
- **History** (`engine/jg/history.py`, table `history`, stored runs only): the run's settings for every year from 2009, costs from 2015 (blank before). The run id includes `pipeline.METHOD`: change it whenever the tables a run holds change.
- **Regions** (`engine/jg/regions.py`, table `regions`, page `/jg/run/<id>/regions/`): long-term unemployment by NUTS 2 region (`lfst_r_lfu2ltu`, NUTS 2024), the only group published by region. Outlines: `python web/tools/build_map.py --regions <NUTS_RG_20M_2024_4326_LEVL_2.geojson>` writes `web/jg/static/jg/regions_map.json`.
- **State reviews** (`engine/jg/state_review.py`, `state_reviews.yaml`, tables `reviews` and `review_checklist`, page `/jg/reviews/`): `python -m engine jg review-state <CODE> --by ... --on ...` records a reviewer's check of a state's reference figure; it lapses when any checked value changes. `jg state-reviews` lists them. Never record a review nobody has made.
- **Method note:** `docs/jg/method-note.md`, linked from the section footer; keep it in step with the engine. Labs opens the modeller through `/sso/?t=...&next=/jg/` (local paths only).
