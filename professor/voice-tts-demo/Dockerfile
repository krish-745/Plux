FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PYTHONWARNINGS=ignore \
    HF_HOME=/models/hf SUPERTONIC_DIR=/models/supertonic
WORKDIR /app
COPY mithi-v1-flash/requirements.txt /tmp/mithi-requirements.txt
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install https://github.com/kyutai-labs/pocket-tts/archive/0c2db3b.zip \
      -r /tmp/mithi-requirements.txt kokoro supertonic \
      fastapi "uvicorn[standard]" httpx psutil huggingface_hub \
 && python -m spacy download en_core_web_sm
# bake third-party weights into the image so nothing downloads at runtime
RUN python -c "from huggingface_hub import snapshot_download; snapshot_download('hexgrad/Kokoro-82M', allow_patterns=['config.json','kokoro-v1_0.pth','voices/a*','voices/b*','voices/h*'])" \
 && python -c "from supertonic import TTS; TTS(model_dir='/models/supertonic', auto_download=True)"
COPY indus-pocket-tts /app/indus-pocket-tts
COPY mithi-v1-flash /app/mithi-v1-flash
COPY tts_engines.py server.py index.html /app/
EXPOSE 7860
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "7860"]
