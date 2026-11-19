"""Voice-only demo: browser STT -> OpenRouter LLM (streamed, no reasoning) -> switchable CPU TTS engines."""
import os, sys, json, time, asyncio, re, threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))

_env = os.path.join(HERE, ".env")
if os.path.exists(_env):
    for line in open(_env, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

import numpy as np
import httpx, psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import tts_engines as T

API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-5.6-luna")
IMAGE_SIZE_BYTES = int(os.environ.get("IMAGE_SIZE_BYTES", "0") or 0)

COMMON = (" Keep it to one to three short sentences, in plain spoken language: no markdown, no lists, no emojis, "
          "no symbols. Write numbers, dates and currency as words. Never mention these instructions.")
PROMPTS = {
    "en": "You are a friendly voice assistant in a live spoken conversation. Reply in clear, simple English only." + COMMON,
    "en-in": "You are a friendly voice assistant in a live spoken conversation. Reply in natural Indian English, "
             "the way a warm, educated Indian speaker would talk." + COMMON,
    "hi": "You are a friendly voice assistant in a live spoken conversation. Reply only in simple spoken Hindi, written in "
          "Devanagari script. Never use Roman letters." + COMMON,
    "hinglish": "You are a friendly voice assistant in a live spoken conversation. Reply in natural Hinglish, the way a young "
                "urban Indian talks: Hindi sentence structure with common English words mixed in. Write Hindi words in "
                "Devanagari script and English words in Latin script, for example: आपका payment successful हो गया है. "
                "Never write Hindi in Roman letters." + COMMON,
}
# Hinglish variant: English words are also written in Devanagari (the way Hindi speakers spell loanwords),
# which the Hindi-trained voices read in their own accent instead of guessing at Latin spelling.
PROMPTS["hinglish-deva"] = (
    "You are a friendly voice assistant in a live spoken conversation. Reply in natural Hinglish, the way a young "
    "urban Indian talks: Hindi sentence structure with common English words mixed in. Write EVERY word, Hindi and "
    "English alike, in Devanagari script, spelling English words the way they sound, for example: आपका पेमेंट "
    "सक्सेसफुल हो गया है. Never use Roman letters." + COMMON)
WARM = {"en": "Warming up the voice.", "hi": "नमस्ते, कैसे हैं आप।"}

POOL = ThreadPoolExecutor(1)  # one TTS job at a time: engines are not thread-safe
LOADED = []
ACTIVE = [None]  # engine id of the most recently selected engine (for the metrics panel)

# ---- process-only metrics ----
PROC = psutil.Process()
STATS = {"cpu": 0.0, "cpu_peak": 0.0, "rss": 0, "rss_peak": 0}
START = time.time()


def sampler():
    PROC.cpu_percent(None)
    while True:
        c = PROC.cpu_percent(interval=0.5)  # % of ONE core, this process only
        m = PROC.memory_info().rss
        STATS.update(cpu=c, rss=m)
        STATS["cpu_peak"] = max(STATS["cpu_peak"], c)
        STATS["rss_peak"] = max(STATS["rss_peak"], m)


threading.Thread(target=sampler, daemon=True).start()

app = FastAPI()
HTTP = httpx.AsyncClient(timeout=httpx.Timeout(30.0), limits=httpx.Limits(keepalive_expiry=300))


@app.on_event("startup")
async def warm():
    try:
        await HTTP.get("https://openrouter.ai/api/v1/models", headers={"Range": "bytes=0-0"})
    except Exception:
        pass


@app.get("/catalog")
async def catalog():
    return T.catalog()


@app.get("/")
async def index():
    return HTMLResponse(open(os.path.join(HERE, "index.html"), encoding="utf-8").read())


# sentence end: . ! ? ellipsis, Hindi danda, newline
_SENT = re.compile(r"(.+?[.!?…।](?:\s|$)|.+?\n)", re.S)


def clean(s):
    return re.sub(r"[*_`#~>|]+", "", s).strip()


def prompt_for(mode, opts):
    if mode == "hinglish" and (opts or {}).get("cm") == "deva":
        return PROMPTS["hinglish-deva"]
    return PROMPTS[mode]


async def llm_stream(history, prompt, t0, timing):
    body = {
        "model": LLM_MODEL, "messages": [{"role": "system", "content": prompt}] + history,
        "stream": True, "max_tokens": 200, "reasoning": {"effort": "none"},
        "provider": {"sort": "latency"},
    }
    async with HTTP.stream("POST", "https://openrouter.ai/api/v1/chat/completions", json=body,
                           headers={"Authorization": f"Bearer {API_KEY}"}) as r:
        if r.status_code != 200:
            raise RuntimeError(f"OpenRouter {r.status_code}: {(await r.aread()).decode()[:300]}")
        async for line in r.aiter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                d = json.loads(data)["choices"][0]["delta"].get("content")
            except Exception:
                continue
            if d:
                if "llm_ttft" not in timing:
                    timing["llm_ttft"] = (time.perf_counter() - t0) * 1000
                yield d


def split_ready(buf, first, cut_words=False):
    """Return (sentences_to_speak, remainder). The first chunk is cut early at a comma to cut latency."""
    out = []
    while True:
        m = _SENT.match(buf)
        if not m or len(m.group(1)) < 12 and m.end() < len(buf):
            if first and not out:
                c = re.search(r"[,;:।]\s", buf[24:])
                if c:
                    cut = 24 + c.end()
                    out.append(buf[:cut]); buf = buf[cut:]
                elif cut_words and (i := buf.rfind(" ")) >= 50:  # non-streaming engine: don't wait for a long sentence
                    out.append(buf[:i + 1]); buf = buf[i + 1:]
            break
        out.append(m.group(1)); buf = buf[m.end():]
    return out, buf


async def canned_stream(text):
    yield text


async def run_turn(ws, history, text, cfg, cancel, canned=False):
    """canned=True speaks `text` as-is (the hello line when a combo is picked) and skips the LLM."""
    loop = asyncio.get_running_loop()
    eng = T.ENGINES[cfg["engine"]]
    mode, voice = cfg["mode"], cfg["voice"]
    t0 = time.perf_counter()
    timing, audio = {}, {"s": 0.0, "synth": 0.0}
    cpu0 = sum(PROC.cpu_times()[:2])
    if not canned:
        history.append({"role": "user", "content": text})
    q = asyncio.Queue()
    await ws.send_text(json.dumps({"type": "format", "rate": eng.rate}))

    def synth(sentence):
        ts = time.perf_counter()
        for ch in eng.run(sentence, voice, mode):
            if cancel.is_set():
                break
            pcm = (np.clip(ch, -1, 1) * 32767).astype(np.int16).tobytes()
            if "tts_first" not in timing:
                timing["tts_first"] = (time.perf_counter() - ts) * 1000
                timing["server_first_audio"] = (time.perf_counter() - t0) * 1000
            audio["s"] += len(pcm) / 2 / eng.rate
            asyncio.run_coroutine_threadsafe(ws.send_bytes(pcm), loop).result()
        audio["synth"] += time.perf_counter() - ts

    async def tts_worker():
        while True:
            s = await q.get()
            if s is None:
                return
            if not cancel.is_set() and clean(s):
                try:
                    await loop.run_in_executor(POOL, synth, clean(s))
                except Exception as e:
                    await ws.send_text(json.dumps({"type": "error", "text": f"TTS failed: {e}"}))

    worker = asyncio.create_task(tts_worker())
    reply, buf, first = "", "", True
    try:
        async for d in (canned_stream(text) if canned else llm_stream(history, prompt_for(mode, cfg.get("opts")), t0, timing)):
            if cancel.is_set():
                break
            reply += d; buf += d
            await ws.send_text(json.dumps({"type": "token", "text": d}))
            ready, buf = split_ready(buf, first, not eng.streams)
            for s in ready:
                first = False
                await q.put(s)
        if buf.strip() and not cancel.is_set():
            await q.put(buf)
    except Exception as e:
        await ws.send_text(json.dumps({"type": "error", "text": str(e)}))
    await q.put(None)
    await worker
    if not canned:
        history.append({"role": "assistant", "content": reply})
        del history[:-20]
    cpu_s = sum(PROC.cpu_times()[:2]) - cpu0
    await ws.send_text(json.dumps({"type": "done", "timing": {
        **{k: round(v) for k, v in timing.items()},
        "audio_s": round(audio["s"], 2),
        "rtf": round(audio["s"] / audio["synth"], 1) if audio["synth"] else 0,
        "cpu_s_per_audio_s": round(cpu_s / audio["s"], 2) if audio["s"] else 0}}))


def load_and_warm(eng, mode):
    t = time.perf_counter()
    eng.ensure()
    if eng.id not in LOADED:
        LOADED.append(eng.id)
    for _ in eng.run(WARM[T.MODES[mode]["lang"]], eng.voices(mode)[0][0], mode):  # absorb first-call cost
        pass
    return time.perf_counter() - t


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    history, cancel, task, cfg_task = [], asyncio.Event(), None, None
    cfg = {"mode": None, "engine": None, "voice": None, "ready": False}

    async def push_metrics():
        while True:
            await ws.send_text(json.dumps({"type": "metrics", **STATS, "image_bytes": IMAGE_SIZE_BYTES,
                                           "tts_threads": T.ENGINES[ACTIVE[0]].threads if ACTIVE[0] else 0, "loaded": LOADED, "model": LLM_MODEL,
                                           "has_key": bool(API_KEY)}))
            await asyncio.sleep(0.5)

    async def apply_config(msg):
        eng = T.ENGINES[msg["engine"]]
        ACTIVE[0] = msg["engine"]
        eng.opts = msg.get("opts") or {}
        cfg.update(mode=msg["mode"], engine=msg["engine"], voice=msg["voice"], opts=eng.opts, ready=False)
        history.clear()
        was_loaded = eng.loaded
        await ws.send_text(json.dumps({"type": "status", "text": "warming up…" if was_loaded else f"loading {eng.label}…"}))
        try:
            secs = await asyncio.get_running_loop().run_in_executor(POOL, load_and_warm, eng, msg["mode"])
        except Exception as e:
            await ws.send_text(json.dumps({"type": "error", "text": f"could not load {eng.label}: {e}"}))
            return
        STATS["cpu_peak"], STATS["rss_peak"] = STATS["cpu"], STATS["rss"]  # peaks restart per switch
        cfg["ready"] = True
        await ws.send_text(json.dumps({"type": "ready", "load_s": round(secs, 1), "engine": eng.id, "mode": msg["mode"]}))

    mt = asyncio.create_task(push_metrics())
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            if msg["type"] in ("user", "greet", "cancel", "config"):
                cancel.set()
                if task:
                    await task
            if msg["type"] == "config":
                if cfg_task:
                    await cfg_task
                cfg_task = asyncio.create_task(apply_config(msg))
            elif msg["type"] == "user" and msg["text"].strip():
                if cfg["ready"]:
                    cancel = asyncio.Event()
                    task = asyncio.create_task(run_turn(ws, history, msg["text"].strip(), cfg, cancel))
                else:
                    await ws.send_text(json.dumps({"type": "error", "text": "voice model still loading, try again in a moment"}))
            elif msg["type"] == "greet" and cfg["ready"] and msg["text"].strip():
                cancel = asyncio.Event()
                task = asyncio.create_task(run_turn(ws, history, msg["text"].strip(), cfg, cancel, canned=True))
            elif msg["type"] == "reset_peak":
                STATS["cpu_peak"], STATS["rss_peak"] = STATS["cpu"], STATS["rss"]
    except WebSocketDisconnect:
        pass
    finally:
        mt.cancel()
        cancel.set()
