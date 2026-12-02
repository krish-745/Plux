# Prototype 1 API: FastAPI over tech-2's engine, tech-1's graph and the Professor (PrototypePlan_v1 section 4).
# CPU only, linux/amd64. Built from the repo root: docker compose -f prototype/compose.yaml --profile app up --build
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LITELLM_LOCAL_MODEL_COST_MAP=True HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    P1_DATA_DIR=/data
WORKDIR /srv

COPY prototype/api/requirements.lock /tmp/requirements.lock
RUN pip install -r /tmp/requirements.lock
# Dev-only Langfuse tracing (D015): only compose.tracing.yaml sets TRACING=1. The submitted image never has it,
# and app/tracing.py is a no-op without the package.
ARG TRACING=0
RUN if [ "$TRACING" = "1" ]; then pip install "langfuse==4.18.0"; fi

# Only what runs: the engine and its graph builder, the CSE graph seed, the stream-6 LLM wrapper, our API.
COPY app ./app
COPY engine/data ./engine/data
# prototype 2 (the default engine since 2026-12-02, P1_BELIEF=p2) and the engine package it imports (fsrs, personal,
# review): without them every student request fails with ModuleNotFoundError
COPY engine/*.py ./engine/
COPY experiments/prototype_2 ./experiments/prototype_2
COPY experiments/kg ./experiments/kg
COPY experiments/prototype_1_3 ./experiments/prototype_1_3
COPY experiments/prototype_2 ./experiments/prototype_2
COPY kg ./kg
COPY kb/migrations ./kb/migrations
COPY kb/src ./kb/src
COPY prototype/__init__.py ./prototype/__init__.py
COPY prototype/api ./prototype/api
# the real-code -> graph-alias map the seed students need (built by experiments.prototype_1_3.course_alias from git
# history, so a clean clone can't rebuild it inside the image): shipped as a plain seed file
COPY prototype/api/seed/course_alias.json ./experiments/prototype_1_3/data/real/course_alias.json
# the seed students: the visible synthetic profiles only. Their hidden truth (evals/students/hidden) is for the
# eval harness and never goes into the image.
COPY evals/students/profiles ./evals/students/profiles
COPY evals/students/named ./evals/students/named
COPY evals/students/memory_seed.json ./evals/students/memory_seed.json

RUN useradd -m funda && mkdir -p /data && chown funda /data
USER funda
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=60s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
CMD ["uvicorn", "prototype.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
