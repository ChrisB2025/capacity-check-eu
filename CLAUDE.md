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

