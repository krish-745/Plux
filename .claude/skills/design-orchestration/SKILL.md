---
name: design-orchestration
description: Run a UI build the way the product lead works. Claude writes the frontend code and orchestrates; Codex lanes (a Sol driving Lunas) do the research and the realignment with the product; Claude lanes or forks build in parallel when the work splits. Grounded in the design system, which grows first when a new kind of interface needs it. Use for any new screen, section, flow or design-system part, for checking in on or merging design lanes, and at a design build's wrap-up. Not for engineering-only fan-out (that's orchestrate).
---

# Design orchestration

You own the outcome. You write the frontend code (or brief Claude lanes that do) and you orchestrate. Codex never writes frontend code. **Codex owns all the admin:** the frontend checklist (`frontend/src/studio/status.json`), research, audits, realignment with the PRD, tickets and branches, and any project-management bookkeeping. You never edit the checklist or do that bookkeeping yourself: hand it to a Codex lane, keep designing, and read its report when it lands. The taste itself lives in other skills (below); this skill is how to run the work.

## 0. Before anything

- Read `design`, its `references/taste.md` and the craft floor (`.claude/skills/impeccable/reference/craft-floor.md`). CLAUDE.md requires it.
- Before each new phase, read the user's earlier prompts in this session again. Their rules pile up, and the latest message rarely restates them.
- **Subagents, forks and lanes run only when the user hasn't said no.** "Do not run any subagents right now" holds until they lift it. When they say it, stop any running one at once and do the work yourself.
- Every session and lane runs with `autoCompactWindow: 300000`. Check that a lane's status bar shows /300K.

### Always on, on every build, without being asked

These run on every screen, part or flow this skill builds. The user never has to name them.

- **UI:** `design` + `references/taste.md` + the craft floor before the first edit, `ui-craft` for every number (type, spacing, durations, hit areas), the design system's parts (`ui-sdk` behaviour, glass kit and `.pill` look). Desktop only.
- **UX:** the `design` checklist per screen (the student can act here, objects not chat, visible and reversible changes, think before reveal, every state, quiet by default). `ui-review` before calling it done.
- **Copy:** `copy-voice` on every string a student sees: buttons, empty states, errors, Plux's lines, tool rows, toasts. Its bar comes from the reference learning app (tiny literal states, the student's own numbers, no guilt). Run `scripts/copy-lint.py` on the strings, and score them blind with `fresh-eyes` for a new flow. Judge-facing copy also gets `/humanizer`.
- **Motion:** `animate` or `choreograph` for anything that moves, `review-animations` once it moves.
- **Icons:** `draw-icons` into the Plux set for any icon the set lacks.

## 1. Name the kind of work

Decide which one this is, out loud, in one line to the user:

| Kind | Example | What changes |
|---|---|---|
| **Iterating** on something built | onboarding v3 → v4 after feedback | The screen, through a new riff version. The design system only where the feedback is about a shared part (it usually is: "fix this in the design system") |
| **New** screen, section or flow | a new tab, a session type, an agent surface | Almost always this. The design system first, then the screen |
| **Design-system** work | a new control, a chat part, a token | Studio first, then every screen that should use it |

New is the default. Iterating is only when the user is editing something that already exists.

## 2. Realign with the product first (a checklist, every time)

The design is for the product as it will be, not for whatever happens to be built today. Before building any **new** screen, section or design-system part, run this. On an **iteration**, run it once per screen per day. Copy it into the build's notes (`/tmp/<build>/ALIGN.md`) and tick each line with its source.

- [ ] **The brief:** `docs/PS.md`, the deliverables, rubric and constraints that touch this screen.
- [ ] **PRD v2:** `docs/prd_v2/` on `origin/main`. Every part that names this screen or its objects (03 experience, 03b Plux, 04c agent and tools, 04d retrieval and memory, 04h contracts and so on). List each feature and affordance it asks for.
- [ ] **Tickets:** `ops/tasks/` on `origin/main`. Every open or done ticket that touches the screen, and its "Done when".
- [ ] **Decisions:** `ops/decisions/` and the register in `ops/status.md`. Anything that adds, cuts or reshapes a feature here.
- [ ] **Every branch:** what each live `wbs/*` branch has built or is building for this screen (backend routes, contracts, data, the agent's tools). Use `branch-survey.sh` from the orchestrate skill.
- [ ] **What we have:** `/mvp`, the latest riff for this flow, and the Studio's design-system parts that already serve it.
- [ ] **The wires delta:** `frontend/docs/wires-delta.html`, served from `/tmp/wires-drift/page/` on :5196 (it can be stale, so check its date against the PRD and tickets). Its screen-by-screen add/change/remove rows.
- [ ] **Put the result in the frontend checklist:** `frontend/src/studio/status.json`, seen in the Studio (`/mvp?dev#studio/plan`), the briefs (`#todo/<id>`) and DialKit (Pages). Per feature: `design` (drawn yet, the product lead's question) and `wiring` (talks to a real backend yet, secondary).
- [ ] **The result:** one table of features and affordances for this screen, each row with its source and a status: *have*, *build now*, *design ahead*. Show it to the user before the build.

**The checklist stays current on its own.** At the start of a design session, launch one Codex Sol in the background on `frontend/docs/status-refresh.md` and keep working; never wait on it. Read its five-line report when it lands. When a build changes what's drawn, tell that lane (or a new one) what changed; it updates status.json, not you.

**Design for the maximum.** If the PRD or a ticket asks for a feature, design it, even when no branch has built its backend yet. Sample data stands in behind the backend contract's shapes. The frontend leads; the devs see what it needs and push the backend to meet it. Never drop a feature because nobody built it yet, and never cut one the user asked for.

**Who does the reading:** a Codex Sol drives 1–4 Lunas through the `orchestrate` skill (`~/.claude/skills/orchestrate/SKILL.md`: packets, `launch.sh`, Sol at medium, Luna at high, at most 3 Sols and 4 Lunas per session). One Luna per source (PRD parts, tickets, branches, wires delta), each returning a table with fixed columns and citations. The Sol merges them into the feature table and pings you once. You read the table and decide. Keep using Codex lanes like this through the build whenever a question would change what you design ("what does the agent's memory tool return?", "which ticket owns the transcript upload?"). Their credits are plentiful; yours are not. When Codex is out of quota, use the orchestrate skill's scavenging mode.

**Every side job goes to Codex, never to a Haiku subagent:** research, a reference teardown (agentiquette's chapter end), a "why does X differ from the system" investigation, skill edits, audits, the checklist. Brief it with a packet (`/tmp/<task>/PACKET.md`), launch it, keep designing, read its report when it lands. A Haiku subagent for any of this drew an angry correction on 2026-12-04.

## 3. Ground it in the design system, then grow the system

The design system (`src/base/`, `src/base/glass/`, `src/base/chat/`, `ui.css`, `base.css` and `look-ascii.css` tokens, the Plux icon set, the Studio at `/mvp#studio/system`) is where every screen starts. Most of a new screen is the same: the colour palette, type, spacing, surfaces, buttons (`.pill`, `.ghost`, glass kit), controls, icons and motion tokens. A new screen that doesn't look like it was always part of the app is wrong (taste.md).

But the system is rarely ready for what comes next. Onboarding needed a chat layer, a name tag and a thought bubble that didn't exist. So, in order:

1. **Find the gaps.** From the feature table, list what the system lacks for this screen: a new part, a new state of an existing part, a token.
2. **Build the parts first, in the system.** Each new part goes into `src/base/…` with a Studio section and a render test before any screen uses it. Extend an existing part before adding a sibling. Fix a part in the system, never with a screen-local override ("fix this in the design system").
3. **Then build the screen on the system,** anchored on it but not limited by it. Where the screen needs something the system can't express, make it in the screen, and note it for step 4.
4. **Course-correct after a major build only.** After a whole new page, section or a big revamp (not after every tweak), compare the finished screen with the system. Fold what drifted back in: new parts, changed defaults, tokens the screen invented. Commit that separately ("design system: course-correct after X"). Small builds skip this.

**Before writing any new class, search the system for it.** Badges, counts, tags, status, meters, popovers, sheets and quiet buttons already exist (`SystemLab.tsx`, `GlassLab.tsx`, `ui.css`, `base.css`). A screen-local `.td-badge` beside a `GlassBadge` is the mistake the lead calls out first. When the system truly lacks it, add it there (with a comment saying what it's for), then use it.

## 3b. Make it designed, not cookie-cutter

The system sets the look; the idea for the screen still has to be new. Before building:

1. **Start from the user's drawings.** Phone photos arrive as HEIC and often upside down: `sips -s format png x.HEIC --out x.png`, then `sips -r 180` if the writing is inverted, and read the handwriting before guessing. A sketch that says "like this" beats the reference's look; keep the reference's motion and numbers.
    The product lead sketches flows and layouts and hands them over. A drawing is the source for the flow and the layout: follow its order, structure and placement, then build on top of it (motion, states, the design system's parts, the details it leaves open). Don't redesign what the drawing already decided; ask if a part of it is unclear.
2. **Study the references.** The ones the user gave first (recordings, shots, links: watch every frame), then the saved refs (`marked` MCP: `search_refs`), then `design/references/inspiration.md`. Write down, per reference, the one thing it does that ours should (a motion, a reveal, a way of showing state), not its look.
3. **Name the moment.** Each feature gets one authored moment a judge remembers (the pass filling in, the tool box folding). Say it in a line before drawing anything.
4. **Two or three real directions** through `prototype` for whatever the drawing leaves open: each pushes a different idea, not three colourways. Built on the design system's parts, desktop only, behind a picker. The user picks or mixes; then build that one properly.
5. **Every state designed:** empty, loading, error. (`break-ui`'s worst-data pass is optional; skip it unless the user asks.)

## 4. Which skill, when

Load a skill by reading its `SKILL.md` when its moment comes; don't load them all up front.

| Moment | Skill |
|---|---|
| A big, vague or ambitious ask | `sharpen`, then `product` if it questions scope or a feature |
| Before any UI edit | `design` + `taste.md` + the craft floor, then `ui-craft` for the numbers |
| Choosing or composing controls and behaviour | `ui-sdk` (behaviour), the glass kit and `.pill` (look) |
| Two or three directions to pick from | `prototype` (variants behind a picker) |
| A missing icon | `draw-icons`, into the Plux set (`frontend/icons.yaml`); never a stand-in |
| Any string a student sees | `copy-voice` (always on, see section 0), then `/humanizer` for judge-facing copy |
| One element's motion | `animate`; several elements together: `choreograph`; polish and component feel: `emil-design-eng`, `make-interfaces-feel-better` |
| A tuned animation pasted from Motion Token Lab | `motion-tokens` |
| Motion is done | `review-animations`, then `animation-performance` if anything drops frames |
| The screen works | `ui-review` (critique and accessibility); `break-ui` only when asked |
| Hard-coded values crept in | `token-mapping`; moving screens onto the system: `migrate-design-system` |
| Taste, blind | the `fresh-eyes` agent, for a scored read not anchored on yours |
| The wrap-up | `learn-taste` |

`impeccable`'s launcher never runs. `scripts/slop-hook.sh` does its mechanical checks.

## 5. Lanes for building

One building lane = one Claude session in its own worktree, on its own `wbs/<stream>.<n>-<slug>` branch. Use one when the build splits cleanly (a set of new parts while you do the screen). Never on dev port 5196, which belongs to the wires delta: give a lane 5197 or above.

```sh
git worktree add -b wbs/<stream>.<n>-<slug> /tmp/funda-<lane> HEAD
ln -s <repo>/frontend/node_modules /tmp/funda-<lane>/frontend/node_modules
hc run --bg --outlive-parent --name <lane> --label task=<lane> --cwd /tmp/funda-<lane> -- \
  ~/.local/bin/claude --permission-mode bypassPermissions "read the brief at /tmp/<lane>/BRIEF.md and start"
hc keys <lane> down; hc keys <lane> enter    # accept the bypass prompt
```

**A single-purpose lane works well for one hard asset** (Plux's 3D turn, the knockout outline): the lead said "that whole session should only do that". Send it numbered asks (`ASK2.md`, `ASK3.md`, …) as the lead's feedback arrives, one file per ask, and tell it which ask comes next and which one is dropped. It reports `<lane> askN done`; look at its frames before relaying.

**The brief** (`/tmp/<lane>/BRIEF.md`) holds:
- the goal in one line, and the user's own words;
- the feature table rows it owns;
- the design-system parts to build on, by file and export (never hand-rolled), and the files it must not touch;
- the refs: files, recordings, and the skills to load;
- what's ruled out;
- the done check (tests, typecheck, a shot walk);
- `Write /tmp/<lane>/REPORT.md and say DONE when finished or blocked.`

**Talk to lanes while they work.** A silent lane drifts.
- Check in at each milestone with `hc read --lines 60 <lane>`. Look for scope drift, a hand-rolled control, GPU use, or an old riff being edited.
- Steer with `hc send <lane> "…"`, one correction per message.
- Relay the user's new feedback to the lane it affects the moment it arrives, especially changes to shared parts it should build on.
- A lane that dies leaves partial work. Move it aside (`/tmp/<lane>-stale/`), revert its stray edits, then rebrief it or do the work yourself.

## 6. Merge, then walk

- Merge a finished lane into the build branch. Resolve conflicts by combining both sides, then run the full tests and typecheck.
- **After every merge, walk the screens again.** Merges clash quietly in CSS:
  - a registered `@property` with the same name as a screen's variable (`--px` made Plux sit at x 0);
  - a class that changed meaning (`.ghost` became the round icon button; quiet text pills are `.pill.ghosted`).

  Prefix a screen's custom properties (`--v2-px`).
- A part that renders wrong only on one route usually lacks its styles there. Make the part import its own CSS (the glass kit now does) rather than patching the route.
- The walk is a Playwright script that clicks through every screen and saves a shot per step (`/tmp/shots/*.mjs`). Hide dev tools in it (`riffs-widget{display:none}`) instead of moving the design around them.

## 7. The user's working rules

- **Desktop only.** Design, build and walk at 1280–1920 px. No phone layouts, mobile breakpoints or phone shots, in a screen, a design-system part or a lane's brief.
- **Riffs are versions.** Copy `vN` to `vN+1` (`src/riffs/<flow>/` and `app/riffs/<flow>/`), add one line to `versions.ts`, and never edit an older version unless the user asks.
- **Say a few words when you've been quiet.** In a long build, one line on what you're doing now and what's next, then carry on.
- **The lead's feedback comes in bursts mid-turn.** Fold each message into the work in progress at once, and keep a running list so none is dropped across a compaction.
- **Small tweaks: edit, don't reshoot.** Screenshot only for a new screen, a merge, or the wrap-up walk.
- **One server shows everything.** The lead looks at :5190. When a riff lives in another worktree, merge its branch into the build branch so every latest riff runs there, and remove old versions once the lead says "keep the latest".
- **Checking short motion:** a headless screenshot often misses a run under 1.5 s. Sample the state with `page.evaluate` at intervals (position, dash offset, opacity) or freeze it mid-run, then shoot. Drive path motion from one rAF loop (the dot and the line's ink on one clock); SMIL `begin` times and separate CSS clocks drift. No "ran once" ref guards in effects: React strict mode cancels the first run and the guard blocks the second.
- The slop pass (`scripts/slop-hook.sh` and the craft floor) runs once when the build is done, not on every edit.
- The frontend never calls a model. Samples sit behind the backend contract's shapes. Never reshape the backend to fit a screen.
- No GPU: WebGL 1/2 with a software fallback, never WebGPU (PS section 6).
- Never cut what the user asked for, and never give effort estimates.

## 8. Wrap-up

1. Walk every screen, fix what's off, and walk again.
2. Run the full tests, the typecheck, and the slop hook on the changed UI files.
3. After a major build only: the design system's course-correction (section 3, step 4).
4. Run `learn-taste` over the session. New rules go to `design/references/taste.md` with the user's words; process lessons come here.
5. Commit with no `Co-Authored-By`. Entire links the session to the commits. Push the finished `wbs/*` branch once it's verified.
6. Close finished lanes (`hc ls`, `close-lanes.sh`). Tell the user what changed and what's next, with the commits at the end.
