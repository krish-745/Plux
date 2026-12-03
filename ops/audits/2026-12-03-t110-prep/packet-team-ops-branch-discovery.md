# B-1.10 packet | Team-ops branch discovery

Ref `origin/codex/team-ops-branch-discovery`, tip `264177a2aa1d02a28fb506d4e3777b9a53c4bdac`. Base `a25d2c3f`. 26 commits outside base, 0 patch equivalents.

## What is in it

72 paths under `ops/` plus the team-ops skill, counted together. The branch contributes five commits across eight paths since its fork from main. Commit `e6b8822a` adds Codex-specific branch discovery, including queries across team remotes. The other branch-only edits capture task notes on sources, bank data and earlier evidence.

## What is on the base

The base has 35 of the 72 paths at different versions. Main has all 72, seven identical. Main's team-ops workflow already fetches origin and checks the branch map, stream branches and handoffs. T180, T181 and `scripts/branch-map.sh` govern current discovery.

## What to keep

Propose closing the discovery work as superseded. If owners still need a unique receipt, have them check commits `fe5d159e`, `89091b79`, `ff81ede1`, `264177a2` against their current tickets and cite verified evidence. T124 owns source traceability. T103 and T190 own bank release and draft review.

## Risk and decision

Multi-remote discovery can surface stale or private refs and bypass the maintained map. Old task edits can reopen settled policy. Ask the tech lead to record the superseded disposition in DECISIONS §6 after B-1.7.

Evidence: `git diff origin/main...origin/codex/team-ops-branch-discovery`, `ops/branches.md`, main's `.claude/skills/team-ops/SKILL.md`, PLAN B-1.10, T180/T181.
