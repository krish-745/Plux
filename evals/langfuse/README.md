# Langfuse: our eval and dev dashboard (stream 2)

Langfuse shows every eval run as a trace with scores, so we can open a run, see which check failed and compare it with the last one. It's for us, not for the product: the product never calls it and never installs it (PS section 5, no outbound calls except the model provider).

**Status (2026-11-13):** the harness side is built and tested offline (below). The server is still being set up, so no run has reached a live Langfuse yet. Until it's up, everything below step 1 works but tracing reports "off".

## Set up your laptop (5 minutes)

1. Join the team's Tailscale network and check the Langfuse address opens in a browser. The server admin will share the address and your login once the server is up.
2. `pip install -r evals/requirements-tracing.txt`
3. Copy `evals/langfuse/env.example` into `.env.local` at the repo root and fill in the three values. The keys come from the password manager, never from chat.
4. Run `python -m evals`. The last line prints the trace link.

With no keys, no `langfuse` package or a server that doesn't answer within 2 seconds, tracing is off and the evals run exactly as before. The last line says why. `FUNDA_TRACING=off` turns it off on purpose.

## What a trace holds today

One trace per `python -m evals` run, tagged with the branch and the git commit (`release`), plus your `funda.handle`.

| Observation | Scores |
| --- | --- |
| `evals` (root) | `pass` |
| `students` | `pass` |
| `validity` and one `validity.<check>` per simulator check | `pass`, `measured` when it's a number |
| `events` | `pass` |
| `measures` and one `measure.M-xx` per PRD measure | `value` when wired, `wired` (with the reason when it isn't) |

To compare runs, filter traces by name `evals` and plot the `pass` or `measured` scores over time.

## Planned (D015)

| Surface | What it would trace | Owner |
| --- | --- | --- |
| Model calls through LiteLLM | Model, tokens, cost, latency, prompt version, schema repairs (text only with `content=True`) | T016, stream 6 (`app/llm/`, `kb/src/kb/llm.py`) |
| Backend: API requests, workers, admin edits, frontend events via the API | One trace per request, linked worker traces; trace id in the JSON logs | T017, stream 7 |
| Retrieval gold set | Built for the note search: `python -m evals.retrieval_port` sends one `retriever` observation per row, scored `hit_at_3`, `in_pool` or `leak` (`evals/retrieval_port/README.md`). Not run against a live server yet | T018, stream 2 |
| OCR gold pages | Word F1 per page; page hash only, never the image or text | T018, stream 2 |
| Simulated students | One session per student, so a whole semester can be replayed | stream 2 |
| Planner, adaptation | `check(plan)` violations, same-input-same-plan, expected Change per event | stream 5 |
| Voice (later) | Speech-to-text and text-to-speech spans with timing and word error rate | stream 6 |

## Using it from your own dev script

`enable_litellm()` is allowed by D015 (agreed 2026-11-13). It hasn't been run against a live server yet. By default it sends only metadata (model, tokens, cost, latency, errors), never the prompt or the reply: LiteLLM's callback builds its own client, so `tracing.mask` can't reach text inside a prompt, and prompts can carry exam OCR text. `enable_litellm(content=True)` is for runs on synthetic data only.

```python
from evals import tracing

tracing.enable_litellm()            # optional (D015): LiteLLM call metadata goes to Langfuse
with tracing.run("retrieval-gold", tags=["kb"]) as root:
    with tracing.step("query-07", as_type="retriever", input={"query": q}) as s:
        hits = search(q)
        tracing.score(s, "recall_at_5", recall)
tracing.finish()                    # flush before a script exits
```

Every helper does nothing when tracing is off, so you never need an `if`. Never call these from code under `app/` that ships.

## What never goes into a trace

Not even on our own server: exam page images, OCR text from exam papers or answer scripts, audio, and anything about a real student (names, roll numbers, grades, interview answers). `tracing.mask` withholds keys that look like these (`page_text`, `ocr_text`, `image`, `audio`, `student_name`, `roll_no`, `email`, ...) and any inline base64 media, but it is a net, not a licence: send hashes, ids and scores. Synthetic students are fine.

## Checks

`python -m pytest -q evals/tests/test_tracing.py`:
- with no keys the harness makes no network call and never imports `langfuse`;
- a server that refuses connections turns tracing off after one 2-second probe, so the run takes about as long as without tracing. A server that fails mid-run still never fails the run, but its export retries can add about 30 seconds;
- one run is one trace holding every check, with `pass`, `measured` and `wired` scores;
- the LiteLLM hook sends no prompt text unless `content=True`;
- masking withholds page text, media and student fields;
- `FUNDA_TRACING=off` beats keys.

## The server

Langfuse v4, self-hosted on a teammate's Mac, with Silo as its S3 storage and reached only over our Tailscale network (no public address). The server admin owns its setup, backups and upgrades.
