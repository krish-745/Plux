# The voice service (Part 5 v3 §5.3): Indus Pocket TTS on CPU. Models are fetched here, at build, and checked by
# SHA-256 (models.lock); the running container downloads nothing and talks to nothing.
FROM python:3.12-slim AS models
WORKDIR /build
COPY models.lock fetch_models.py ./
RUN python fetch_models.py models.lock /models

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    VOICE_MODELS_DIR=/models OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
# CPU-only PyTorch (skips the multi-GB CUDA build), then pocket-tts at the commit the weights were validated on
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir "pocket-tts @ git+https://github.com/kyutai-labs/pocket-tts@0c2db3b" \
    "fastapi>=0.110" "uvicorn>=0.29" && apt-get purge -y git && apt-get autoremove -y
COPY --from=models /models /models
WORKDIR /srv
COPY app.py egress_check.py ./
RUN useradd -m tts
USER tts
EXPOSE 8010
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port 8010 --workers ${VOICE_WORKERS:-2}"]
