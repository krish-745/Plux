# funda-lab: status and handoff

_Last updated: 2026-11-14. No secrets in this file._

## Start / stop
```bash
cd experiments/funda-lab-infra   # from the repo root
./scripts/up.sh      # starts Docker Desktop if needed, containers, Silo setup, tailscale serve
./scripts/down.sh    # stops containers, KEEPS data  (add --serve-off to unpublish from tailnet)
```
- Turn on **Tailscale from the menu bar** first. `up.sh` warns if it's off.
- **The institute Wi-Fi blocks Tailscale.** On that network, only `http://127.0.0.1:3100` (this copy) works on this Mac. Use another network or a hotspot to serve the team.
- If the network acts up, pause **Cloudflare WARP**. It can conflict with Tailscale.

## URLs (tailnet only)
| What | URL | Local |
|---|---|---|
| Langfuse | https://${PUBLIC_HOST} | http://127.0.0.1:3100 (this copy; the original uses 3000) |
| Silo console | https://${PUBLIC_HOST}:8443 | http://127.0.0.1:9001 |
| Silo S3 API | https://${PUBLIC_HOST}:9443 | http://127.0.0.1:9000 |

## Where the secrets are (on this Mac only)
- `.env` (chmod 600): Silo root, admin and svc keys; DB, ClickHouse and Redis passwords; NextAuth, SALT and ENCRYPTION_KEY; Langfuse admin password and project keys.
- `silo/members.local` (chmod 600): teammate Silo secrets (`member-01`, `member-02`).
- Logins: Langfuse `admin@funda.local` / `LANGFUSE_INIT_USER_PASSWORD`. Silo console `admin` / `SILO_ADMIN_PASSWORD`.

## Pinned images
| Service | Image |
|---|---|
| langfuse-web | docker.langfuse.com/langfuse/langfuse:4.80.0 |
| langfuse-worker | docker.langfuse.com/langfuse/langfuse-worker:4.80.0 |
| clickhouse | clickhouse/clickhouse-server:26.3.62.3 |
| postgres | postgres:17.12 |
| redis | redis:7.4.12 |
| silo | pgsty/silo:RELEASE.2026-11-12T00-00-00Z (MinIO fork, bundles `mc`) |
All are native arm64. MinIO and the AI gateway were removed from the official compose.

## Phase progress
- [x] **1 Mac check**: M4 arm64, macOS 26.6.2, 16 GB, 518 GiB free, Docker Desktop 29.7.2 (8 GB VM)
- [x] **2 Tailscale**: standalone app 1.104.7, device `funda-lab`, MagicDNS + HTTPS certs on, Funnel off
  - [ ] Confirm the access policy is applied (`tailscale/acl-snippet.hujson`, teammate email in `group:team` in the console only)
  - [ ] Disable key expiry for funda-lab (admin console → Machines)
- [x] **3 Silo**: buckets `langfuse-events`, `team-data/langfuse-exports/`. Accounts admin, svc-langfuse, member-01, member-02. s3-compat-test 13/13 PASS
- [x] **4 Langfuse v4.80.0**: org funda, project funda-dev, signup off, telemetry off, in-app agent off, media off, batch export to team-data
- [x] **5 tailscale serve**: 443, 8443 and 9443 tested (TLS, SigV4 via proxy, presigned URL, SDK trace through the tailnet)
- [ ] **6 Keep serving**: Docker and Tailscale at login, pmset (user runs sudo), `backup.sh`, `restore.sh`, launchd plists, `upgrade.sh`
- [ ] **7 smoke-test.sh**: 6 checks. #5 needs a second tailnet device; #6 is a 10-min outbound check (watch for dd-trace/PostHog)
- [ ] **8 ONBOARDING.md**, README.md, final REPORT (RAM/disk idle and after smoke)

## Teammate onboarding: current blocker
The teammate's Windows laptop is on **its own tailnet**, not ours. Fix:
invite them from the admin console → Users → Invite. They accept, then `tailscale switch` to our tailnet, and their email goes in `group:team`.
Langfuse account: invite in Langfuse org settings → `scripts/signup-window.sh open` → they sign up at `/auth/sign-up` with the invited email → `scripts/signup-window.sh close`.

## Things learned (v4 specifics)
- SDK 5.x uses **`LANGFUSE_BASE_URL`**. `LANGFUSE_HOST` is deprecated, and the default is cloud.langfuse.com, so warn teammates.
- v4 stores SDK traces in `events_*` tables. `/api/public/traces/{id}` returns 404, so use `/api/public/v2/observations?traceId=…`.
- Langfuse containers listen on `$HOSTNAME`, not 127.0.0.1, so the healthchecks use `$$HOSTNAME`.
- `AUTH_DISABLE_SIGNUP=true` blocks invited users too. SCIM is EE-only, hence the signup window.
- Silo ListBuckets is scoped to buckets the key has grants on, which is MinIO behaviour.
- The svc key also has GetObject on `team-data/langfuse-exports/*`, which presigned export downloads need.
- The Silo image has no `grep` or `sed`; the scripts use bash pattern matching.
- Python: use `.venv` (Python 3.12, boto3, langfuse 5.2.0). The system python3 is 3.9.

## This copy (experiments/funda-lab-infra)
- A copy of the lab stack kept in the repo. Secrets are not copied: put your `.env` here (`chmod 600`); it is git-ignored.
- Langfuse listens on **127.0.0.1:3100** here (`LANGFUSE_WEB_PORT`), so the prototype web app keeps 3000.
- The compose project is still `funda-lab`, so this copy and the original share the same data volumes. Run only one of them at a time.
- The prototype traces into it with `sh prototype/up.sh trace` from `experiments/prototype-v1` (see `prototype/link-langfuse.sh`).
