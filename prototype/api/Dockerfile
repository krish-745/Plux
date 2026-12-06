# Prototype 1 API: FastAPI over tech-2's engine, tech-1's graph and the Professor (PrototypePlan_v1 section 4).
# CPU only, linux/amd64. Built from the repo root: docker compose -f prototype/compose.yaml --profile app up --build
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LITELLM_LOCAL_MODEL_COST_MAP=True LITELLM_TELEMETRY_GROUPS= HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    P1_DATA_DIR=/data
WORKDIR /srv

COPY prototype/api/requirements.lock /tmp/requirements.lock
RUN pip install --require-hashes -r /tmp/requirements.lock
# Dev-only Langfuse tracing (D015): only compose.tracing.yaml sets TRACING=1. The submitted image never has it,
# and app/tracing.py is a no-op without the package.
ARG TRACING=0
RUN if [ "$TRACING" = "1" ]; then pip install "langfuse==4.18.0"; fi

# Only what runs: the engine and its graph builder, the CSE graph seed, the stream-6 LLM wrapper, our API.
COPY app ./app
COPY engine/data ./engine/data
COPY experiments/kg ./experiments/kg
COPY experiments/prototype_1_3 ./experiments/prototype_1_3
# The live learning engine (CoreLoop) and the three shared engine modules it imports; no simulation or tests
COPY experiments/core_loop_final/__init__.py experiments/core_loop_final/config.py experiments/core_loop_final/core.py experiments/core_loop_final/engine.py experiments/core_loop_final/items.py experiments/core_loop_final/mastery.py experiments/core_loop_final/models.py experiments/core_loop_final/nightly.py experiments/core_loop_final/reviews.py experiments/core_loop_final/store.py experiments/core_loop_final/schema.sql ./experiments/core_loop_final/
COPY experiments/core_loop_final/data/lkt_weights.json ./experiments/core_loop_final/data/
COPY engine/fsrs.py engine/review.py engine/types.py ./engine/
COPY kg ./kg
# the seed data as plain JSON (PS section 6): every graph, and the precomputed vectors at 768
COPY seed_data ./seed_data
# the whole seed folder (7 MB): dated items, the rule release, the academic calendar and the course catalogue the api reads
COPY seed ./seed
COPY kb/migrations ./kb/migrations
COPY kb/src ./kb/src
# Server-only release-backed forms and level policy.
COPY bank/mocks/__init__.py bank/mocks/bands.py bank/mocks/build.py bank/mocks/gre.py bank/mocks/supply.py ./bank/mocks/
COPY bank/mocks/out/*.json ./bank/mocks/out/
COPY bank/mocks/blueprints ./bank/mocks/blueprints
COPY bank/common.py ./bank/common.py
COPY bank/families/gre_quant ./bank/families/gre_quant
COPY bank/scripts/roleplay/briefs.json ./bank/scripts/roleplay/briefs.json
COPY bank/out/*.jsonl ./bank/out/
COPY bank/games/market_making/engine.py bank/games/market_making/scenarios.json ./bank/games/market_making/
COPY bank/scripts/framing_cases/check.py bank/scripts/framing_cases/cases_*.json ./bank/scripts/framing_cases/
# The v54 release hash covers these checker inputs even when practical grading is off.
COPY bank/scripts/design_ranges/check.py bank/scripts/design_ranges/schema.json bank/scripts/design_ranges/tasks.json ./bank/scripts/design_ranges/
COPY bank/scripts/flows/first_version/harness.py bank/scripts/flows/first_version/schema.json ./bank/scripts/flows/first_version/
COPY bank/scripts/flows/first_version_briefs.json ./bank/scripts/flows/
COPY prototype/__init__.py ./prototype/__init__.py
COPY prototype/api ./prototype/api
COPY support_data ./support_data
COPY persona ./persona
# the real-code -> graph-alias map the seed students need (built by experiments.prototype_1_3.course_alias from git
# history, so a clean clone can't rebuild it inside the image): shipped as a plain seed file
COPY prototype/api/seed/course_alias.json ./experiments/prototype_1_3/data/real/course_alias.json
# the seed students: the visible synthetic profiles only. Their hidden truth (evals/students/hidden) is for the
# eval harness and never goes into the image.
COPY evals/students/profiles ./evals/students/profiles
COPY evals/students/named ./evals/students/named
# the second cohort (cohort150): same visible-only rule, so the image seeds the same 132 students a local run does
# (realdata.student_ids reads <root> and <root>/cohort150). cohort150/hidden never goes in.
COPY evals/students/cohort150/profiles ./evals/students/cohort150/profiles
COPY evals/students/cohort150/named ./evals/students/cohort150/named
COPY evals/students/memory_seed.json ./evals/students/memory_seed.json

RUN useradd -m funda && mkdir -p /data && chown funda /data
USER funda
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=60s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
# keep idle sockets open past the Next /api rewrite's reuse window (uvicorn's 5 s default gave ECONNRESET -> 500)
CMD ["uvicorn", "prototype.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-keep-alive", "75"]
