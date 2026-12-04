---
type: handoff
from: tech lead
date: 2026-12-04
---

# Codex "model at capacity" workaround

On the evening of 4 Dec, Codex sessions kept stopping with **"Selected model is at capacity"** or **"Reconnecting… n/5"**. Underneath, OpenAI returns `server_is_overloaded` with `retry-after` of about **326 s**. Small requests still go through, and so do large ones. Long agent sessions keep hitting it, on every model.

What to do:

1. **Wait it out, then continue.** Press Esc, wait about **6 minutes** (the server asks for about 5.5), then type `continue the task from where you were`. Retrying sooner hits the same wait.
2. **If it stops twice in a row, switch model** with `/model`: `gpt-6.1-terra`, `gpt-6.1-sol`, `gpt-6-sol`, `gpt-6.2-astra`, `gpt-5.6-sol`, `gpt-6-luna`. Sol 6.2 failed most often. On a 5.x model, answer "Use existing model" if Codex offers to switch.
3. **Run parallel sessions on different models**, never two on the same one.
4. **Commit after every step** and push your branch, so a stopped session loses nothing. When you restart a session, tell it what is already committed, uncommitted or mid-merge, so it continues rather than redoes.
5. **Use high effort, not xhigh**, unless the task needs it. Smaller turns finish before an overload hits.
6. **If you use several accounts behind a proxy**, share requests across them in turn and rest an account for about 60 s after an overload error. Filling one account first sends every retry back to the overloaded one. Accounts in the same team workspace share one pool, so a second workspace helps more than a second seat.

## Tests: minimal only

7. **No heavy test runs.** Don't run the full suite, `scripts/green-line.sh`, a container test slot, or a sweep. Run only the 1–2 test files that cover your change.
8. **A Claude session decides which tests are crucial.** That's the coordinator or the Claude session reviewing the work. Codex doesn't pick its own test list. If the ticket or the lane brief doesn't name the tests, ask the Claude session before running anything.
