"""Embeddings and chat through LiteLLM with a disk cache (so reruns are free and repeatable). Settings from the repo .env."""
import os, json, hashlib, time, glob, threading
import numpy as np
ENV = os.environ.get("FUNDA_ENV", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".env"))
CACHE = os.path.dirname(os.path.abspath(__file__)) + "/cache"
os.makedirs(CACHE, exist_ok=True)
for ln in open(ENV, encoding="utf-8"):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.rstrip("\n").split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"'))
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm
EMB_MODEL = os.environ["EMBEDDING_MODEL"]; DIM = int(os.environ.get("EMBEDDING_DIMENSIONS", 768))
LLM_MODEL = os.environ["LLM_MODEL"]
_lock = threading.Lock()
_mem = {}  # text -> vector, so a rerun in one process never rereads the disk cache
calls = {"emb": 0, "llm": 0, "in": 0, "out": 0}

def _key(*a): return hashlib.sha256(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

def embed(texts):
    """Rows of unit vectors, one per text. Cached per text."""
    out, todo = {}, []
    for t in dict.fromkeys(texts):
        if t in _mem: out[t] = _mem[t]; continue
        f = f"{CACHE}/e_{_key(EMB_MODEL, DIM, t)}.npy"
        if os.path.exists(f): out[t] = _mem[t] = np.load(f)
        else: todo.append(t)
    for i in range(0, len(todo), 64):
        b = todo[i:i + 64]
        for attempt in range(5):
            try:
                r = litellm.embedding(model=EMB_MODEL, input=b, dimensions=DIM, api_key=os.environ.get("LLM_API_KEY"),
                                      api_base=os.environ.get("LLM_API_BASE") or None, timeout=60, max_retries=0)
                break
            except Exception as e:
                if attempt == 4: raise
                time.sleep(2 ** attempt)
        with _lock: calls["emb"] += 1
        for t, d in zip(b, r.data):
            v = np.array(d["embedding"], dtype=np.float32); v /= (np.linalg.norm(v) or 1.0)
            np.save(f"{CACHE}/e_{_key(EMB_MODEL, DIM, t)}.npy", v); out[t] = _mem[t] = v
    return np.stack([out[t] for t in texts])

def chat(messages, tag="", max_tokens=8000, effort=None):
    """One chat call at temperature 0, cached by (model, messages, effort). Returns the text."""
    effort = effort or os.environ.get("LLM_REASONING_EFFORT") or None
    f = f"{CACHE}/c_{_key(LLM_MODEL, messages, effort, max_tokens, os.environ.get('FUNDA_SALT', ''))}.json"  # FUNDA_SALT forces a fresh call (repeatability test)
    if os.path.exists(f): return json.load(open(f, encoding="utf-8"))["text"]
    for attempt in range(5):
        try:
            r = litellm.completion(model=LLM_MODEL, messages=messages, temperature=0, max_tokens=max_tokens,
                                   api_key=os.environ.get("LLM_API_KEY"), api_base=os.environ.get("LLM_API_BASE") or None,
                                   reasoning_effort=effort, drop_params=True, timeout=180, max_retries=0)
            break
        except Exception as e:
            if attempt == 4: raise
            time.sleep(2 ** attempt * 2)
    u = getattr(r, "usage", None); text = r.choices[0].message.content or ""
    with _lock:
        calls["llm"] += 1; calls["in"] += getattr(u, "prompt_tokens", 0); calls["out"] += getattr(u, "completion_tokens", 0)
    json.dump({"text": text, "tag": tag}, open(f, "w", encoding="utf-8"))
    return text

def seed_vectors(model="text-embedding-3-large@768"):
    SEED = os.environ.get("FUNDA_SEED", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "seed_data"))
    d = {}
    for p in sorted(glob.glob(f"{SEED}/vectors/{model}/part-*.json")):
        for r in json.load(open(p, encoding="utf-8")): d[r["item_id"]] = np.array(r["embedding"], dtype=np.float32)
    for k in d: d[k] /= (np.linalg.norm(d[k]) or 1.0)
    return d
