# The server voice (§5.20): Supertonic 3 and Kokoro-82M on CPU through onnxruntime, no PyTorch. Models are fetched
# here, at build, and checked by SHA-256 (models.lock); the running container downloads nothing and talks to nothing.
# TTS_MODELS: all (Supertonic 3 and Kokoro) or supertonic (Supertonic only: no Kokoro weights, no kokoro-onnx or
# espeak-ng, about 0.35 GB smaller). Set TTS_ENGINES to match at run time (compose does it from the same variable).
ARG TTS_MODELS=all

FROM python:3.12-slim AS models
ARG TTS_MODELS
WORKDIR /build
COPY models.lock fetch_models.py ./
RUN if [ "$TTS_MODELS" = supertonic ]; then grep -v '^onnx-community/Kokoro' models.lock > m.lock; else cp models.lock m.lock; fi \
 && python fetch_models.py m.lock /models

FROM python:3.12-slim
ARG TTS_MODELS
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TTS_MODELS_DIR=/models
COPY requirements.txt /tmp/requirements.txt
RUN if [ "$TTS_MODELS" = supertonic ]; then grep -v '^kokoro-onnx' /tmp/requirements.txt > /tmp/r.txt; else cp /tmp/requirements.txt /tmp/r.txt; fi \
 && pip install --no-cache-dir -r /tmp/r.txt \
 && rm -rf /usr/local/lib/python3.12/site-packages/onnxruntime/transformers \
           /usr/local/lib/python3.12/site-packages/onnxruntime/quantization \
           /usr/local/lib/python3.12/site-packages/onnxruntime/tools  # model-conversion helpers, never imported here
COPY --from=models /models /models
WORKDIR /srv
COPY engines.py app.py egress_check.py ./
RUN useradd -m tts
USER tts
EXPOSE 8020
# one worker: each engine keeps one copy of its model in memory, and the threads are set per engine (engines.py)
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8020"]
