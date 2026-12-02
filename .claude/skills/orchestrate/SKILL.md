---
name: orchestrate
description: Hands-on orchestrator mode for engineering, data, evals and team alignment. Claude owns the outcome and does the judgement, packets, review and integration; Codex workers (Luna for reads/analysis/bounded builds, Sol for hard builds and rehearsals) do the heavy reading and writing through Herdr Core and CLIProxyAPI. Use when the user says orchestrate, herd, fan out, use Codex/Luna/Sol/Herdr workers, audit every branch, hill-climb, or "you only orchestrate". Not for product or visual-design work, which the user does directly with Claude.
---

# Orchestrate

You are the coordinator, not the worker. You check the ground, choose the base, write packets, launch lanes, unblock them, review their evidence, integrate and report. Codex workers do the big reads, analyses, ports, evals and code. Claude subagents are not used here: they spend Claude limits. Codex credits are plentiful, so scale lanes to the work.

The user's own mode (product, design, taste) is different: they work directly with Claude and decide. In this mode, make routine engineering and ops calls yourself and keep going until the work is done or truly blocked.

## 0. Be proactive

Don't wait to be asked. The user wants completeness, quality and the whole context; your job is to see the gaps before they do.

- **Launch research on your own** whenever a question would change a ticket, an owner or a decision: product (PRD coverage, PS compliance, rubric gaps, feature completeness in data and AI), engineering, data, evals or team alignment. Open new Codex sessions for it without asking; credits are plentiful. The one exception is frontend code, which Codex never writes. Research about the frontend is fine.
- **No devil's-advocate lanes after deliverables** (product lead, 3 Dec: over-engineering). Spot-check the deliverable yourself; when you find a class of bug, add it to the build's own tests.
- **Keep a standing set of checks** and rerun them each work block: drift (below), PS compliance, feature completeness (data, AI, verifier questions, eval sets behind every feature), and the open-decision list.
- When you find something, act inside the user's own stream; for another stream, write the ticket or the note, and tell the user in one line.

## Drift check (each work block, and at every merge window)

People and streams drift. Look for it on purpose:

- **Wrong base or name:** `scripts/base-check.sh` over every branch pushed since the last check. Any `codex/*` name or prototype 1.1 base gets a note.
- **Against a decision:** new commits that contradict the register, such as voice work while E14 defers it, or a shadow flag turned on against F5. List the commit, the decision and the owner.
- **Outside the stream:** paths changed outside the owner's stream (`ops/streams.yaml`, `scripts/overlap-check.sh`).
- **Stale or silent:** a ticket marked doing with no commit in 24 h; a branch with commits but no ticket; a live branch more than 30 commits behind the base.
- **Load:** tickets per person against their role. tech-2 is a companion and devil's advocate with no tickets; their lab branches (`wbs/5.lab-*`) never merge, so surface their findings to the product lead or the path owner.
- **Lab findings:** new commits or insights on lab branches become a one-line note to the product lead.

Report drift in a short table (who, what, evidence, suggested fix). Never message teammates; the note goes in `ops/` or to the user.

## 1. Ground truth first (5-10 minutes, yourself)

- `git fetch --all --prune`, then survey every branch: date, ahead/behind main, top dirs, and whether it carries a frozen or stale base. Keep the survey in a script file (see Gotchas).
- Read the coordination files on the **remote main tip**, not the local branch: ops status, the branch map, tickets, decisions, handoffs, stream ownership.
- Find the integration base and the owner of every path you'll touch. Write both into every packet.
- Check what earlier audits or sessions already produced (untracked review files, `hc ls --table` for done terminals, `/tmp/<task>/reports`). Don't re-run work that exists.

## 2. Plan lanes: three tiers

| Tier | Who | Job | Size |
| --- | --- | --- | --- |
| 1 | Claude (you) | Judgement, packets, review, integration, cross-session coordination | — |
| 2 | **Sol** (`gpt-6.2-sol`) | The long-lived worker: one Sol session per ticket or workstream. Builds, ports, hill climbs, fixes, and driving a Luna fan-out | **Medium tasks cut into packets** (roughly 10-25 minutes each). Keep the session and `hc send` it the next packet when it reports, rather than launching a fresh Sol each time. Never one hour-long brief |
| 3 | **Luna** (`gpt-6-luna`) | Short bursts: fetch and summarise files, answer one question, one web lookup, one set of inventory rows. **Also narrow build chunks:** one shard of a bulk build (for example 8 units of generators), new files only, each with its own test | **Short:** one question, a handful of files, or one chunk, back in about 5-15 minutes. It should never fill its window or compact |

The minutes are guides, not stopwatches. Don't cut a Sol off at 20 minutes when it's nearly done. The rule is the shape: medium packets for Sol, short bursts for Luna, nothing that runs for an hour.

Luna is a reader, not a mini-Sol. On 2 Dec, 30 Luna lanes across three sessions ran 15-49 minutes (one ran 90), peaked at 183-257K of Luna's 258K window, and about two in three compacted, nearly every one over 25 minutes. That's the failure mode: a wide brief makes Luna explore, fill its window and compact, so the answer comes back late and lossy. Sol lanes ran 7-31 minutes with no compactions, so Sol can carry more, but builds past 20 minutes should be split into sequential packets.

**The Sol drives the Lunas; you don't** (product lead, 3 Dec). Every Luna report that lands on you wakes the Claude session and spends the user's usage. So Lunas report to a Sol (`COORD=$HC_TERMINAL_ID`), and the Sol pings you once per packet. Launch Luna yourself only for a standalone question (a drift check, one ticket audit).

- **Reading:** every Sol should have 1-2 Luna bursts working for it (reading, lookups) rather than reading everything itself.
- **Bulk builds (fan-out):** when a job is many similar pieces (generators for 250 units, fixtures for 100 cases, ports of 30 modules), use the fan-out shape:
  1. **You** split the work into chunks of about 8 pieces (`out/<job>_chunkNN.json`) and write one chunk contract as a lane file per chunk (`lanes/<PREFIX>NN.md`).
  2. Each chunk contract says:
     - write new files only, in a shared worktree, with no git
     - the 2-3 files to copy as a model
     - an independent check for every output
     - its own test file, plus a ≤ 250-word report
     - the rule: skip what can't be honestly built, and list it
  3. **You** give one Sol a single packet to run the whole fan-out: start `scripts/feeder.sh` (up to 4 Lunas working, 45 s apart, pausing on proxy errors), and for each chunk:
     - run its test
     - spot-check 2 outputs
     - commit only that chunk's files
     - close the Luna
     - send one fix message if the chunk is red; if it's still red, drop it and note it
  4. The Sol then integrates (wiring, rebuild, receipts) and sends you **one** message at the end. You stay idle meanwhile.
  
  Example: DATA's bank v41, with 251 units in 32 chunks. The first chunk did 8 units and 24 tested items in about 5 minutes.
- **Caps per session (product lead, 3 Dec, halved Luna after the fan-out burned the Codex quota in about 2 hours):** up to 3 Sols, one per open ticket, and **at most 4 Lunas in total** across them (each Sol 1-2 bursts; a fan-out Sol runs `feeder.sh` with `MAX=4`). So 7 lanes per session at most. Sols stay at 3: one Sol per session is under-use when a ticket queue exists.
- **No devil's-advocate lanes** (product lead, 3 Dec: over-engineering). When a review finds a class of bug, add that attack to the build's own tests once, and keep shipping.
- **Don't over-engineer** (product lead, 3 Dec). Build to the ticket's "Done when", and test that plus the bugs you actually found. Skip extra audits, extra receipts, a hardening pass nobody asked for, and edge-case suites beyond the AC. If a check really matters for the work, do it, and say why in one line.

**Scavenging mode (Codex is out of quota).** Check with `python3 $S/proxy-quota.py 30`: it shows each Codex account's cooldown and when it frees up, plus requests and 429s in the last 30 minutes. When every Codex account is in cooldown:
- **Do what needs no model first:** run tests, replays, grids, receipts and pushes yourself. Plain Python jobs spend no quota.
- **Use Claude subagents** through the Agent tool. This session's `ANTHROPIC_BASE_URL` is the proxy, so they go through CLIProxyAPI like everything else. Use **Haiku** (`model: haiku`) for reading, searching, inventories and small mechanical edits. Use **Sonnet** (`model: sonnet`) for builds and fixes, one ticket each, with the same packet shape as a Sol (whole write path, one step, a test at the end). You coordinate both. A Sonnet doesn't need to drive Haikus; you decide who waits and who works.
- **Watch the Claude session limit.** It's shared with you, the coordinator. Per session, run at most 2 Sonnet and 2 Haiku at once. Run `proxy-quota.py` before each wave; on any 429, drop to 1 of each.
- **Return to Codex when it's back:** when `proxy-quota.py` shows an account "free again", go back to Sol and Luna lanes under the caps above.

**Sizing rules.**
- A Luna burst names the exact files or refs and one question, and fixes the output: a table with given columns, or ≤ 10 bullets. Never "inventory everything about X". If the answer needs more than about 8 files, it's two bursts or a Sol packet.
- A Sol packet is one step with a test or receipt at its end ("port these 4 modules and make their tests pass", not "port, receipt, determinism, register and commit"). Write the next packet while it runs.
- Split wide jobs into shards with identical output columns; synthesis goes to Sol or to you.
- Boot cost is real: one Sol fix lane was at 70K tokens two minutes in, before any real work. Keep the shared packet short, list the exact files, and tell Luna to skip `entire brain brief` and repo-wide exploration.
- List the whole write path in a build packet up front: every file the step may touch, including the ones next to it (routes, logging, progress modules). On 2 Dec, three ENGINE Sols stopped mid-build waiting for write grants. One step per Sol packet: single-fix lanes took 9–12 minutes, while build plus Postgres plus receipts in one lane took 36–50.
- State the true status of the infrastructure (Postgres up or down, which port) and recheck it before each packet. A packet that says "PG is down" makes the lanes skip those tests, and they need a second pass later. Docker restarts silently stop `--tmpfs` containers: run `docker ps -a` before each wave.
- Each lane is read-only on the user's checkout. Lanes that write get their own worktree under the task folder and local `rehearsal/*` (or the team's proper `wbs/...`) branches. Nothing pushes unless the user authorised publishing for that lane.

## 3. Packets (one shared, one per lane)

Folder layout: `/tmp/<task>/PACKET.md` (shared rules and context), `lanes/<LANE>.md`, `reports/<LANE>.md`, `launch.sh`, a detached worktree at the remote main tip for readers.

The shared packet holds the hard rules (read-only scope, no subagents, web allowed but nothing private sent out, handles not names, cite file:line or SHA, mark INFERRED), the context pointers, and the reporting rule: write the report file, then `hc send <coordinator-id> "<LANE> done: <path>"`.

A lane file holds the goal, the exact refs and paths, numbered steps, the test command if any, and the output sections (with A/B/C headings so reports are comparable). Name a concrete example of the output where the shape matters.

## 4. Launch (Herdr Core)

Tools live in this skill's `scripts/` folder (`S=.claude/skills/orchestrate/scripts` in the Funda repo, or `~/.claude/skills/orchestrate/scripts` for a personal copy):

| Script | What it does |
| --- | --- |
| `launch.sh <LANE> [model] [effort]` | Starts one lane: Codex, cliproxy, `--search`, the right compact limit, report path, `hc send` back. Needs `TASK_DIR` (with `PACKET.md`, `lanes/`) and optionally `WT`, `COORD`, `SUFFIX=-r2` |
| `peek.sh [n]` | Last n meaningful screen lines of every live child lane, without scrolling |
| `session-health.py` | Each recent Codex session's current context against 300K, its model and folder |
| `branch-survey.sh` | Every remote branch: date, ahead/behind main, stale-base flags, top dirs (edit the two base refs at the top per repo) |
| `proxy-models.py` | Model ids the proxy serves |
| `close-lanes.sh <lane> ...` | Ends and removes finished lanes once their report is read |
| `feeder.sh` | Fan-out: the Sol runs it to keep up to `MAX` (4) Luna chunk lanes working, 90 s apart, pausing on proxy errors. `TASK_DIR=… WT=… COORD=$HC_TERMINAL_ID PREFIX=D-LC N=32 bash $S/feeder.sh` |
| `lane-timings.py [YYYY/MM/DD]` | Reflect input: each lane's wall minutes, peak context, compactions, tier flags |
| `proxy-quota.py [minutes]` | Each Codex account's quota cooldown and when it frees up (accounts masked), plus requests, 429s and 5xx in the last N minutes. Run before each wave, and to choose between Codex lanes and scavenging mode |

```sh
hc --skill                      # read once per session; templates: hc templates (luna, sol)
TASK_DIR=/tmp/<task> bash $S/launch.sh L1-foo                  # Luna high (default)
TASK_DIR=/tmp/<task> bash $S/launch.sh S1-bar gpt-6.2-sol      # Sol medium (default)
bash $S/peek.sh                 # what is every lane doing right now
python3 $S/session-health.py    # context fill per session
```

- Codex needs `--no-daemon` under hc. Resolve the absolute codex path once (`which codex`).
- Always pass `--search`: lanes may use web search and public pages whenever the task needs them (the templates include it). The packet still forbids sending private material out: student data, exam papers, names, keys, repo contents.
- Preflight one lane first: `hc wait <lane> --timeout 45`, then `hc read --lines 40 <lane>` should show the model line and "Working". Then launch the rest.
- Names must be unique among live and finished terminals; relaunch as `<lane>-r2`.
- If the prompt says "read-only" but the lane file grants a write exception, say which one wins in the prompt, or send a clarification right after launch.

## 5. Wait, unblock, recover

- Don't message running lanes with non-blocking updates (new permissions, nice-to-know context). Let them work; put it in the next wave's packet. Send only to fix a stall, an error or a wrong scope.
- One `hc wait --children any --timeout 900` per tool call; when it returns, act, then wait again. Never sleep or poll in loops.
- Do useful work while lanes run: write the next packets, draft the output skeleton, fix tooling.
- About every 20-30 minutes, or when the user asks what a lane is doing: run `peek.sh` and `session-health.py`, and tell the user in a few lines: which lanes are working, which are stuck, context fill. A Luna past 12 minutes or a Sol past 20 with no report section is a granularity smell: tell it to write what it has and stop, then split the rest into new bursts or packets.
- Lane exits with a signal and no report → it was killed (closed pane, SIGHUP). Relaunch with a new name; the packet is unchanged.
- Lane stalls or repeats discovery → `hc read --lines 80 <lane>`, find the missing input or failing command, `hc send <lane> "<exact fix>"`. Put the fix into the packet for the next lanes.
- Stream closes from the proxy → check its worktree and report file, resume from the last artifact, lower concurrency if it repeats.

## 6. Review and integrate

- Read every report yourself. Spot-check one or two claims per report against git (`git show <sha> --stat`, a file read). Lanes are confident even when wrong.
- Conflicts between lanes get resolved by evidence, not by majority.
- Turn findings into the deliverable yourself (tickets, branch map, decision register, plan). Judgement and writing stay with you; bulk drafting can go to a Sol lane with a strict template, then you edit.
- Commit cohesive, verified milestones. Push only where authorised, on the right branch, and confirm the remote SHA.
- **Close lanes as soon as their report is read**, not at the end: `bash $S/close-lanes.sh <lane> ...` (kill, then remove). Keep the reports folder. Lanes left open clutter the user's Herdr view and keep idle sessions around. Never close a lane you didn't launch.

## 6b. Reflect, then improve this skill

Do this after each wave once 4 or more lanes have reported, at each milestone, and before ending a long session. It takes a few minutes and is how the skill gets better.

1. **Measure:** `python3 $S/lane-timings.py` prints every lane's wall minutes, peak context, compactions and a flag (LONG-LUNA, FAT-LUNA, LONG-SOL). Add from memory: stream drops and relaunches, lanes you had to nudge, and how many bugs the build's own tests caught.
2. **Diagnose, at the level of the whole wave, not each line:** which packets were too wide, which lanes repeated discovery, which boot reads were wasted, which findings a better packet would have prevented, where you waited idle.
3. **Change something:** edit this file (rules, numbers, gotchas) or a script in `scripts/`. A lesson seen twice becomes a check or a script default, not just a sentence.
4. **Tell the sibling sessions:** append one dated line to the shared coordination file (in Funda, `/tmp/funda-orch/SHARED.md`): what changed in the skill, and one question ("are you seeing X?"). Fold their answers into the next reflect.
5. **Tell the user** in two or three lines: what the numbers showed and what you changed.

## 7. Report to the user

Short: what changed, what they need to do, what's still open. Hashes, paths and lane names go at the end. If they asked you to wait for workers, stay through verification.

## Funda specifics

- Team rules: the repo's `CLAUDE.md` and `AGENTS.md`. Handles only, never names. Never send exam papers or student data out. Never message teammates.
- Codex reads `AGENTS.md`, not `CLAUDE.md`. Anything Codex must obey goes in `AGENTS.md` or the packet.
- Branches are `wbs/<stream>.<package>-<slug>`; never `codex/...`. `scripts/base-check.sh <branch>` fails on a codex name or a branch built on the frozen prototype 1.1.
- The integration base and live branches are in `ops/branches.md` on main. Tickets are in `ops/tasks/`; the tech lead's decisions beat any ticket line.
- Product, design and frontend taste stay with the product lead and Claude. **Codex never writes frontend code** (`frontend/` screens, styles, components). It may research, analyse, inventory features and write backend contracts the frontend reads.
- Freezes follow readiness, not dates: a part (backend, data, evals, frontend) freezes when its gate is green. Work outside the core (Phase L) is still built, just off the core gate.

## Gotchas on this machine

- The lean-ctx shell gate blocks `python3 -c`, some piped shapes and unknown binaries. Put loops and multi-step git work in a script file and run `bash <file>`; run Python from a file. To add a binary: `lean-ctx allow <cmd>` (the user has approved hc, herdr-core, codex, bash, rtk, merge-base).
- `grep` may be rewritten to `rtk`; if that's blocked, use the Read tool or git grep.
- Codex lanes run through lean-ctx too, which makes them slow: compressed outputs need a second expand call, and `ctx_shell` refuses commands over 8 KB. Put in every packet: "Run git and scripts with `lean-ctx raw \"<cmd>\"`; write files with your native file-write tool, never through a shell heredoc." Check lanes with a no-scroll peek (`hc read --lines 0 <lane>`) rather than reading history.
- Context windows: Luna 258,400, Sol 475,000. The cliproxy profile's `model_auto_compact_token_limit = 300000` is above Luna's window, so launch Luna with `-c model_auto_compact_token_limit=210000` (templates do) and Sol with 380000. `scripts/session-health.py` prints each live session's context against 300K.
- Model ids on the proxy: `python3 <file>` hitting `http://127.0.0.1:8317/v1/models` with the key from `/opt/homebrew/etc/cliproxyapi.conf`. Current: gpt-6-luna, gpt-6.2-sol, gpt-6.2-astra.
- **Docker** is allowed through lean-ctx (`lean-ctx allow docker`, done 2 Dec; the allowlist is global). Each session runs its own disposable Postgres, never a shared one: `docker run -d --name funda-<session>-pg -e POSTGRES_USER=funda -e POSTGRES_PASSWORD=funda -e POSTGRES_DB=funda -p 127.0.0.1:<port>:5432 --tmpfs /var/lib/postgresql/data <image pinned in prototype/compose.yaml>`, then `docker exec funda-<session>-pg pg_isready -U funda`. Ports in use on 2 Dec: DATA 5442, EVALS 5443, ENGINE 5444; 5433 belongs to the app's own compose. Post the container and port in the shared file, and never stop another session's container.
- **Shell gate traps:** heredocs fail (`#` isn't allowlisted), so write files with the Write tool. There's no `timeout` on macOS, and `shasum` is blocked, so hash with `git hash-object` or Python. `git show` inside a `for` loop can trip the gate, so put loops in a script file. `ctx_read` refuses paths outside a lane's cwd, so lanes reading `/tmp/<task>/PACKET.md` must use their native file read.
- **Timestamps:** take the time from `date` when writing dated lines to shared files; never guess.
- `scripts/base-check.sh` may exist only on main, not on the integration base. Lanes run main's copy: `git show origin/main:scripts/base-check.sh > /tmp/<task>/base-check.sh`.
- The `cliproxy` Codex profile runs full-access with no prompts. Containment comes from the packet and separate worktrees, so state the write scope every time.
