# The server voice (§5.20): Supertonic 3 on CPU through onnxruntime, no PyTorch. The model is fetched here, at build,
# and checked by SHA-256 (models.lock); the running container downloads nothing and talks to nothing.

FROM python:3.12-slim AS models
WORKDIR /build
COPY models.lock fetch_models.py ./
RUN python fetch_models.py models.lock /models

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TTS_MODELS_DIR=/models
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt  && rm -rf /usr/local/lib/python3.12/site-packages/onnxruntime/transformers            /usr/local/lib/python3.12/site-packages/onnxruntime/quantization            /usr/local/lib/python3.12/site-packages/onnxruntime/tools  # model-conversion helpers, never imported here
COPY --from=models /models /models
WORKDIR /srv
COPY engines.py app.py egress_check.py ./
RUN useradd -m tts
USER tts
EXPOSE 8020
# one worker: the engine keeps one copy of its model in memory, and its threads are set in engines.py
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8020"]
