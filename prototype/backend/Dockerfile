# Plux API: FastAPI over the planning engine, the course graph and the Plux agent. CPU only, no GPU, no PyTorch.
# Built by docker-compose.yml with the prototype/ folder as context (backend/ is the source, seed_data/ the seed).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LITELLM_LOCAL_MODEL_COST_MAP=True LITELLM_TELEMETRY_GROUPS= HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    P1_DATA_DIR=/data
WORKDIR /srv

COPY backend/prototype/api/requirements.lock /tmp/requirements.lock
RUN pip install --require-hashes -r /tmp/requirements.lock

# The seed data as plain files: every graph and the precomputed 768-d vectors (seed_data/), and the catalogue,
# rules, calendar and dated items as CSV/JSON (seed_data/seed/). Loaded at startup; POST /api/admin/reset restores it.
COPY seed_data/seed ./seed
COPY seed_data ./seed_data
# The source: the API, the engine and its graph builder, the core loop, the question bank's server-side parts and the
# visible seed students (their hidden truth is for scoring only and is not shipped).
COPY backend ./
# the real-code -> graph-alias map the seed students need, shipped as a plain seed file
COPY backend/prototype/api/seed/course_alias.json ./experiments/prototype_1_3/data/real/course_alias.json

RUN useradd -m plux && mkdir -p /data && chown plux /data
USER plux
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=60s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
# keep idle sockets open past the web app's /api rewrite reuse window (uvicorn's 5 s default gave ECONNRESET -> 500)
CMD ["uvicorn", "prototype.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-keep-alive", "75"]
