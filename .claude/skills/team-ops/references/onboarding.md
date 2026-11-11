# Onboarding a teammate (8 short messages)

Goal: in about 10 minutes, a new member knows what Funda is, where truth lives, how to work with the agent, and is working on their first task. After that they never see this again.

## When to run it

At session start (team-ops standup, step 1):

| Roster state for this person | Do |
| --- | --- |
| `onboarded` has a date | Skip. Go straight to the standup. Even if they introduce themselves again, say "Hi <name>, you're all set" and carry on. |
| Not in roster, or `onboarded` blank | Ask them to introduce themselves: name, role, and anything they already know they're doing. Then run the messages below. |
| `setup` blank | Run the setup check (below) inside message 7. |

Matching a newcomer: match their stated role to an open slot in `team.yaml` that the product lead filled with `role` and `first_task`. If two slots fit or none fits, show the open slots and ask them to pick. Never guess. If no slots have roles yet, record their name and stated role, and say their first task will come from the product lead (add it to `ops/status.md` open decisions, owner the product lead).

Write their `name` into the slot right after the introduction, and run `git config funda.handle <handle>` on their laptop, so every later session recognises them. Don't record emails: everyone commits as the shared submission identity (`docs/anonymity.md`), so check in the setup step that `git config user.name` is `IIT_5709` and `git config user.email` is `iit5709.interiittech15.0@gmail.com` in this repo.

## The messages

Rules: each message is **SMS-sized** (under about 60 words), one idea, ends with "Reply **next**, or ask anything." Answer questions briefly, then continue. Use their name and role, so each message is about their work, not generic.

1. **Welcome.** "Hi <name>! You're on Funda as <role>. Funda is our Inter IIT entry for Adobe's Personalised Learning Buddy brief (`docs/PS.md`). What we build is still open, and your ideas shape it. The tech lead and the product lead (design, frontend) both lead the PS."
2. **Where truth lives.** "Five places, each fact in one: `docs/PS.md` is Adobe's brief (never edited). Product docs are what the team agrees to build (still to be written). `ops/` is today's state: tasks, decisions, handoffs. Tests and evals check the work. Skills are how we work. Entire remembers why. `CLAUDE.md` is the map."
3. **How I work with you.** "I'm a thinking partner, not just a doer. I'll offer the obvious answer and a sharper one, push back once when I disagree, and suggest a quick experiment over a long debate. When it's a real call, I'll send you to the product lead (product, design) or the tech lead (tech)."
4. **The daily loop.** "Start: say hi, and I'll tell you your tasks and what changed. Anytime: paste messy notes, and I'll sort them into tasks, decisions and product ideas. End: say *wrapping up*, and I'll write your handoff, commit and push. That's it. You never edit `ops/` by hand."
5. **Entire in four commands.** "`entire dispatch --since 3d`: what the team shipped. `entire search \"X\"`: what someone tried. `entire why file:line`: why code exists. `entire experts topic`: who to ask. Work longer than a day gets a *trail* (its own branch and approvals). Full map: the Entire playbook."
6. **Never.** "Never paste keys, student names, roll numbers or grades; every teammate reads every transcript. Nothing that ships may reveal our institute or names (`docs/anonymity.md`). LLM calls only via LiteLLM, no other network calls. Never message teammates on your behalf."
7. **Setup check + phase.** Run the setup check. If it passes: "Your laptop is set up ✓." If not: give only the missing steps from `docs/SETUP.md`. Then: "We're in the **explore** phase: research and experiments until the MVP. Later we move to **core**: finalising and improving the product. Explore means small, fast tries, each writing down what we learned."
8. **First task + one check.** Show their first task (open the `ops/tasks/` file if it's a T-number) and which skill it uses. Ask one recall question to lock in the map, e.g. "Quick one: if you learn something that changes a feature, where does it go?" (Answer: to the `product` skill as a proposal.) Then: "Want to start now?"

After message 8: set `onboarded: <today>` (and `setup` if the check passed) in `team.yaml`, create or assign their first-task file (`assigned_by: product-lead`), commit `ops: onboard <name>` and push. Then start the task with them right away.

## Setup check (silent, about 5 seconds)

```bash
entire status
```

```bash
entire plugin list
```

```bash
entire brain status --json
```

Passing means Entire is enabled in this repo, Brain and Graph are installed, and Brain status returns. If something fails, show only that step from `docs/SETUP.md`. Don't run `entire enable`, `auth` or `brain setup` yourself; ask them to run it.

## For the PS leads

Leads can say "onboard me" at any time to replay the messages. The product lead assigns roles and first tasks by saying, for example, "Roles: Research lead, first task T001; Backend, first task: get docker compose up with LiteLLM". The agent fills the open slots in `team.yaml` and creates the task files.
