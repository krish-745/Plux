---
id: T286
type: task
owner: tech-lead
status: open
stream: 6
feeds: [4]
assigned_by: tech-1
links: [T126, T284, T153]
updated: 2026-12-05
---
# T286: Startup bank guard follows the newest release, not v51

**Why (tech-1, 5 Dec):** `ensure_ready()` in `prototype/api/db.py` still treats v51 as the newest bank. The newest release on `wbs/6.4-unified-backend` is v59, so two things are wrong:

1. `record_release=not loaded or bank_version != 51` (line 339) is always true now. A start that loads only some graphs (for example an existing volume plus a graph added later, such as UPSC in T284) can record a v59 release before every graph is loaded. The comment on line 337 says this is exactly what the guard is meant to prevent.
2. `activate_bank_v51` (`kg/load_pg.py:1350`) returns early unless the newest release is 51, so a volume left at v51 or earlier never upgrades and nothing says so.

A fresh `docker compose up` on an empty volume is not affected, because all graphs load together. This is the path judges run, so the task is a safeguard, not a rescue.

**Do:**
1. In `ensure_ready()`, change the flag to `record_release=not loaded`, so a release is recorded only on a fully fresh load.
2. After the load, if `bank_releases` holds a version below `release.latest()` and no graph was missing, raise a clear error, for example "volume is at v51, bank is v59, run `prototype/up.sh reset`". A stale volume then fails visibly instead of staying old.
3. Leave `activate_bank_v51` as it is (a no-op for v59). A real in-place upgrade (rename to `activate_bank`, take the previous release from `bank_releases`) is out of scope unless the team needs upgrades without a reset. Note that it refuses to run if a newer release drops an ID from the old one, and we have not checked v52 to v59 for that.

**Done when:**
- A start on an empty volume ends with the highest `bank_releases.version` equal to `release.latest()` (59 today) and every graph in `GRAPHS` loaded.
- A start on a volume with only some graphs loaded records no new release.
- A start on a volume whose release is older than the newest, with no graph missing, raises the stale-volume error.
- All three are covered by a test in `prototype/api/tests/`, next to `test_reset_all.py`. Run only that test file plus the existing reset test.

**Notes:**
- Estimate from tech-1: about 30 to 60 minutes, including a clean start on an empty volume. Not measured.
- `prototype/api/` belongs to stream 6 (D007), so tech-1 filed this instead of editing it. `kg/load_pg.py` is stream 4 and needs no change for this task.
- Not urgent while seed data is still being compiled. Do it before UPSC (T284) or any other new graph lands in `seed_data/kg/`.
- Nothing here was run. The behaviour above comes from reading `db.py:326-365` and `kg/load_pg.py:1350-1440`.
