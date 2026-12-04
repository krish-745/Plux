# voice_local: local speech for the Board demo

Speaks with Supertonic 3 (text to speech) and listens with NVIDIA Parakeet tdt-0.6b-v3 (speech to text).
Both run on this machine's CPU. No Docker, no cloud speech service. The page `prototype/demo/board.html`
talks to this server on `127.0.0.1:8098` and shows "voice off" when it is not running.

## One-time setup
1. Make a venv (Python 3.12) and install:
   `python -m venv C:/Users/vinay/.funda/voice-venv`
   `C:/Users/vinay/.funda/voice-venv/Scripts/pip install fastapi uvicorn python-multipart onnx-asr onnxruntime supertonic soundfile numpy psutil`
2. Download the models once (needs internet, only this step) into `C:/Users/vinay/.funda/voice-models/`:
   - `Supertone/supertonic-3` -> `voice-models/supertonic-3` (folders `onnx/` and `voice_styles/`)
   - the ONNX build of `nvidia/parakeet-tdt-0.6b-v3` -> `voice-models/parakeet-tdt-0.6b-v3`
     (`encoder-model.onnx`, `encoder-model.onnx.data`, `decoder_joint-model.onnx`, `vocab.txt`, `config.json`)
   Model files are never committed to git.

## Start
    HF_HUB_OFFLINE=1 C:/Users/vinay/.funda/voice-venv/Scripts/python.exe prototype/voice_local/server.py

Loading both models takes a few seconds; then `curl http://127.0.0.1:8098/health` says `"ok": true`.

## Routes
- `GET /health`: which models loaded, load time, memory, whether ffmpeg was found.
- `POST /tts` JSON `{"text": "...", "voice": "F1"}` returns `audio/wav`. Voices F1-F5, M1-M5.
- `POST /stt` multipart field `audio` (webm/opus from the browser, or wav) returns `{"text", "ms"}`.

## Audio conversion
Browser webm/opus is converted with `ffmpeg` (found on PATH, or `FFMPEG_BIN`, or the winget install folder).
Without ffmpeg only wav/flac/ogg uploads work. CORS allows only `http://localhost:8099` and `http://127.0.0.1:8099`.
