---
name: design-orchestration
description: Run a UI build with Claude forks and lanes, the way the product lead works. Use when a design build is split across forks or Herdr lanes, when checking in on or merging design lanes, or at a design build's wrap-up (walk, fix, learn-taste, commit, push). Not for engineering-only fan-out (that's orchestrate).
---

# Design orchestration

You own the outcome. Lanes do the building; you brief them, talk to them while they work, merge them, and walk every screen. The taste itself lives elsewhere: `design` (and its `references/taste.md`), `ui-craft`, `choreograph`, `ui-sdk`. Read those; this skill is how to run the work.

## Before anything

- Read `design`, `references/taste.md` and the craft floor (CLAUDE.md requires it). Read the user's earlier prompts in this session again before each new phase: their rules pile up and the latest message rarely restates them.
- **Subagents and forks only when the user hasn't said no.** "Do not run any subagents/forks right now" holds until they lift it: stop any running one at once and do the work yourself.
- Every session and lane runs with `autoCompactWindow: 300000` (`~/.claude/settings.json`). Check a lane's status bar shows /300K.

## Lanes

One lane = one Claude session in its own worktree, on its own `wbs/<stream>.<n>-<slug>` branch.

```sh
hc run --bg --outlive-parent --name <lane> --label task=<lane> --cwd <worktree> -- \
  ~/.local/bin/claude --permission-mode bypassPermissions "<read the brief at /tmp/<lane>/BRIEF.md and start>"
hc keys <lane> down; hc keys <lane> enter    # accept the bypass prompt
```

**The brief** (`/tmp/<lane>/BRIEF.md`): the goal in one line; the user's own words for what they want; the refs (files, recordings, the skills to load); what's already ruled out; the design-system parts to use (never hand-rolled); the done check (tests, a screenshot walk); and `Write /tmp/<lane>/REPORT.md and say DONE when finished or blocked.`

**Build parts first.** A new pattern (the name tag, the thought bubble, the chat layer) goes into the design system with a Studio section before any screen uses it. Then a screen lane builds on it.

## Talk to lanes while they work

Lanes don't report back on their own unless the brief says so, and a silent lane drifts. So:

- Check in at each milestone, not only at the end: `hc read --lines 60 <lane>`. Look for scope drift, a hand-rolled control, GPU use, an old riff being edited.
- Steer with `hc send <lane> "…"`: one correction per message, with the user's words when it's their call. Cancel a part early rather than unwinding it later.
- Relay the user's new feedback to the lane it affects the moment it arrives.
- A lane that dies leaves partial work: move it aside (`/tmp/<lane>-stale/`), revert its stray edits, and rebrief or do it yourself.

## Merge, then walk

- Merge a finished lane into the build branch, resolve conflicts by combining both sides, and run the full tests and typecheck.
- **After every merge, re-walk the screens.** Merges clash quietly in CSS: a registered `@property` with the same name as a screen's variable (`--px` made Plux sit at x 0), a class that changed meaning (`.ghost` became the round icon button; quiet text pills are `.pill.ghosted`). Prefix a screen's custom properties (`--v2-px`).
- The walk is a Playwright script that clicks through every screen and saves a shot per step (`/tmp/shots/walk*.mjs` style). Hide dev tools in the walk (`riffs-widget{display:none}`) instead of moving the design around them.

## The user's working rules

- **Riffs are versions.** Copy `vN` to `vN+1` (`src/riffs/<flow>/` and `app/riffs/<flow>/`), add one line to `versions.ts`, never edit an older version unless the user asks to fix it.
- **Small tweaks: edit, don't reshoot.** Screenshot only for a new screen, a merge, or the wrap-up walk.
- The slop pass (`scripts/slop-hook.sh`, the craft floor) runs once when the build is done, not on every edit.
- The frontend never calls a model; samples sit behind the backend contract's shapes.
- No GPU: WebGL 1/2 with a software fallback, never WebGPU (PS section 6).
- Never cut what the user asked for; never give effort estimates.

## Wrap-up

1. Walk every screen; fix what's off; walk again.
2. Full tests, typecheck, slop hook on the changed UI files.
3. Run `learn-taste` over the session: new rules go to `design/references/taste.md` with the user's words; process lessons come here.
4. Commit (no `Co-Authored-By`), push the finished `wbs/*` branch. Entire links the session to the commits.
5. Close finished lanes (`hc ls`), and tell the user what changed, what's next, and the commits, at the end.
