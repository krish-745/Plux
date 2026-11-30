---
id: D008
type: decision
date: 2026-11-11
owner: product-lead
status: proposed   # agreed once both PS leads say yes
evidence: product-lead's intake question of 2026-11-11; dry run of `entire trail merge` on wbs/4.1 showed every gate "skipped"
---

# D008: How an idea reaches the PRD, how quality is gated, who merges

## 1. Ideas into the PRD

`docs/product.md` belongs to stream 1. Anyone may propose; only the product lead edits it.

1. Anyone's agent writes the idea through the `product` skill as a comment on trail #4: `entire trail comment add --trail 4`. It names the signal behind it.
2. Signals, strongest first: an eval that fails, something students said in interviews, a hallway test, a PS line nothing serves yet, an idea alone.
3. Once a week the product lead says yes, no or later on each comment, replies on the trail, and updates `docs/product.md` with a dated line.
4. Before a yes gets built, tech-pm writes its eval (bar and command) in `evals/<stream>/`. Then the stream owner gets a task.

## 2. Quality gate (tech-pm, stream 2)

- Every open `wbs/` change gets tech-pm's eval results as findings on its trail (`entire trail finding add`), with the eval command and numbers.
- Severity `high` means a regression or a broken PS constraint. An open `high` finding blocks the merge until it's fixed and tech-pm resolves it.
- tech-pm reviews every schema change in streams 3 and 4 before it merges, and approves with `entire trail approve`.
- Every bar and its date go in `evals/<stream>/README.md`. Met twice, raise once (engineering `references/evals.md`).

## 3. Merging into main

- Code reaches main only through `entire trail merge`, never a direct push. Shared `ops/` and docs files may go straight to main.
- A change needs the approval of tech-lead (architecture, code), plus product-lead's approval when students see the change, plus tech-pm's when the change is to a schema or an eval.
- **The stream owner asks; a PS lead merges.** Only the product lead or the tech lead runs `entire trail merge`, after `entire trail merge --dry-run` is clean, `entire trail approvals` lists the approvals and `entire trail finding list` shows no open `high` finding. No `--force`, unless both leads agree and say why on the trail.
- **Entire enforces this** (gates on since 2026-11-11): 1 approval, author's own approval doesn't count, approvals reset on push, no open finding of severity high or above, branch up to date with main. Bypass: the two PS leads only. Checks on main stay off until CI exists (stream 7). Which lead must approve is still D008's rule, not the tool's.

## Sign-off

- product-lead: yes, as written (2026-11-12).
- tech-lead: pending. Set `status: agreed` once this says yes.
