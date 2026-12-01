# Entire playbook: which command, when

Entire is the brain's memory and history layer. Repo files (`docs/`, `ops/`, skills) hold the current truth. Entire holds **why it's that way, who did it, and what happened while you were away**. This page is the one map; skills point here instead of repeating commands.

Cost key: **free** = runs locally or on Entire's servers, no agent tokens. **tokens** = launches agents on your machine; ask the person first.

## Starting a session

| Need | Command | Cost |
| --- | --- | --- |
| What the team's agents shipped since I was last here | `entire dispatch --since <date of my last handoff>` | free (server-generated) |
| Who did how much this week | `entire recap --week --static --view team --color never` | free |
| Context for the task I'm about to do | `entire brain brief "<task>" --json` | free |
| Decisions and rules relevant to it | `entire brain recall "<topic>" --json` | free |

## While working

| Need | Command | Cost |
| --- | --- | --- |
| What did someone try or decide about X | `entire search "X" --json` (see `entire-search` skill) | free |
| Why does this line exist (prompt, session, commit) | `entire why <file>:<line>` | free |
| Which person/agent/skill has history on this code, so I know who to ask | `entire experts <path or question> --json` | free |
| What breaks if I change this file or symbol | `entire brain inspect impact <file-or-symbol> --json` | free |
| Which tests cover this | `entire brain inspect tests "<query>" --json` | free |
| A rule every future session must follow | `entire brain remember "<rule>" --path <category>.<sub>.<type> --json` (categories: architecture, constraints, preferences, project, workflow) | free |

## Workstreams: trails

A **trail** is one piece of build work that lives longer than a session (a survey site, a data pipeline, a new screen): its intent, its branch, discussion, agent findings and approvals, all in Entire.

- Use a trail when the work needs its own branch and more than a day. Small tasks stay in `ops/tasks/`. The task file links the trail number.
- A spike of about a day stays a task file and ends with a number in `ops/insights/`; that number goes to the brain with its source.
- Create: `entire trail create` (it publishes a branch, so confirm with the owner first).
- See them: `entire trail list --project et/funda`, `entire trail show <n>`.
- Discuss across sessions: `entire trail comment` (comments are for people). Agent feedback goes in as findings: `entire trail finding`. Keep the trail description current with `entire trail update`, and always give the trail's full URL when you mention it. Pick up someone's work: `entire trail resume` / `entire trail checkout`.
- **Approvals and merges follow D008:** who approves, the tech-pm quality gate, and only a PS lead runs `entire trail merge`.

## Before merging

| Need | Command | Cost |
| --- | --- | --- |
| Multi-agent review against our rules (PS constraints, the LLM-vs-code split, anonymity, the engineering checklist, supply-chain pins, offline flags and egress) | `entire review` (shared profile `general` in `.entire/settings.json`) | tokens |
| See saved review findings | `entire review --findings` | free |

## After a decision changes: keep the brain in line

When the team changes a decision, update the brain with these commands. Always pass `--path`; without it Entire spends agent tokens classifying.

| Need | Command | Cost |
| --- | --- | --- |
| Find the memories a change makes stale | `entire brain recall "<topic>" --json` | free |
| Retire one | `entire brain memories retract <id> --json` | free |
| Write its replacement | `entire brain remember "<question> <answer>" --path <category>.<sub>.<type> --json`. Recall matches words, so start with the question a teammate would ask | free |
| Check a memory is still anchored to its sources | `entire brain verify <id> --json` | free |
| Alignment check, one question per change | `entire brain recall "<question>" --json`, then compare the answer with the current docs and code | free |

**What never goes into the brain, a trail, a finding or a review comment:** the institute's name, source URLs, anything from a private source manifest, people's names (use roles), grades or interview answers. Everyone on the team reads these.

## Keeping the brain healthy (weekly, or at a research revision)

| Need | Command | Cost |
| --- | --- | --- |
| Are memories still anchored to real sources | `entire brain verify --json` | free |
| Recurring work worth turning into a skill | `entire brain patterns skills --json` (rebuild first with `entire brain patterns refresh`) | free |
| Pull durable memories out of recent sessions | `entire brain distill --dry-run --json`, then without `--dry-run` | tokens |
| Index is stale | `entire brain refresh` (add `--worktree` to index local, unpushed commits; if the history step fails because a session is live, the docs index is still updated, so re-run later) | free |
| Something's off | `entire brain status --json`, `entire doctor` | free |

## Never without asking

`entire enable`, `disable`, `clean`, `auth`, `configure`, `brain setup` with backfill, `explain --generate`, `brain distill` (not dry-run), `review`, `trail create`, `trail merge`.
