"""The per-card scene cache and pre-generation (04b:98, LLM-RULES "Caching").

Key: (card, level, language, scene_version, seed). scene_version = prompt version + registry hash, so a prompt or
component change misses old entries instead of replaying them. The value is the validated draft (the NDJSON lines
that passed, after repair), so a replay recompiles it through the same lints and is exact. The door's own response
cache (prompt version, model, input hash) sits underneath this one, unchanged.

Storage: memory, plus one JSON file per key when a directory is given (P1_DATA_DIR/board_scenes). Postgres can
replace the files later without changing the key.

`Pregen` runs the next two cards in the background when a plan is made (04b:98, DECISIONS 9: generate after the
first request, serve from cache next time), two at a time, never the same key twice at once.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from . import prompt


def key_id(key: tuple) -> str:
    return hashlib.sha256(json.dumps(list(key)).encode()).hexdigest()[:32]


class SceneCache:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root else None
        self.mem: dict[str, dict] = {}
        self.lock = threading.Lock()
        if self.root:
            self.root.mkdir(parents=True, exist_ok=True)

    def get(self, key: tuple) -> dict | None:
        kid = key_id(key)
        with self.lock:
            if kid in self.mem:
                return self.mem[kid]
        if self.root and (self.root / f"{kid}.json").exists():
            try:
                value = json.loads((self.root / f"{kid}.json").read_text(encoding="utf-8"))
            except ValueError:
                return None
            if value.get("key") != list(key):
                return None
            with self.lock:
                self.mem[kid] = value
            return value
        return None

    def put(self, key: tuple, value: dict) -> None:
        kid = key_id(key)
        value = {**value, "key": list(key)}
        with self.lock:
            self.mem[kid] = value
        if self.root:
            tmp = self.root / f"{kid}.json.tmp"
            tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.root / f"{kid}.json")

    def __contains__(self, key: tuple) -> bool:
        return self.get(key) is not None


class Pregen:
    """Pre-generates scenes for upcoming cards. `make_run(card, **kw)` builds a SceneRun bound to this cache."""

    def __init__(self, cache: SceneCache, make_run: Callable, workers: int = 2):
        self.cache, self.make_run = cache, make_run
        self.pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="scene-pregen")
        self.inflight: dict[str, Future] = {}
        self.lock = threading.Lock()

    def schedule(self, cards: list[prompt.Card], *, level: str = "beginner", language: str = "en",
                 seed: int = 0, ahead: int = 2) -> list[Future]:
        out = []
        for card in cards[:ahead]:
            key = (card.skill_id, level, language, prompt.scene_version(), seed)
            kid = key_id(key)
            with self.lock:
                if kid in self.inflight or key in self.cache:
                    continue
                fut = self.pool.submit(self._run, card, level, language, seed)
                self.inflight[kid] = fut
                fut.add_done_callback(lambda _f, k=kid: self._done(k))
            out.append(fut)
        return out

    def _run(self, card, level, language, seed):
        run = self.make_run(card, level=level, language=language, seed=seed, cache=self.cache)
        for _ in run.events():
            pass
        return run

    def _done(self, kid: str) -> None:
        with self.lock:
            self.inflight.pop(kid, None)

    def shutdown(self) -> None:
        self.pool.shutdown(wait=True)
