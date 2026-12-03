"""T5 (Part 5 v3 §5.10): the voice service talks to nothing. Run inside the container:

    docker compose exec voice python egress_check.py            # as configured (HF_HUB_OFFLINE=1)
    docker compose exec -e HF_HUB_OFFLINE= voice python egress_check.py   # proves the loader doesn't depend on it

Records every socket connect while the model loads and speaks one English and one Hindi sentence. Exit 1 on any
connection other than loopback.
"""

from __future__ import annotations

import socket
import sys

seen: list[str] = []
_orig = socket.socket.connect


def _connect(self, address):  # noqa: ANN001
    host = address[0] if isinstance(address, tuple) else str(address)
    seen.append(str(host))
    return _orig(self, address)


socket.socket.connect = _connect  # type: ignore[method-assign]
_orig_cc = socket.create_connection


def _create_connection(address, *a, **k):  # noqa: ANN001
    seen.append(str(address[0]))
    return _orig_cc(address, *a, **k)


socket.create_connection = _create_connection  # type: ignore[assignment]

import os  # noqa: E402

os.environ.setdefault("VOICE_FAKE", "0")
sys.path.insert(0, "/srv")
import app  # noqa: E402

app._load()
n = 0
for text, lang in (("Your next step is stacks, about thirty minutes.", "en"), ("आपका अगला कदम तैयार है।", "hi")):
    for chunk in app._speak.stream(app._model, app._voice, text, normalize_text=(lang == "hi")):
        n += chunk.numel()
others = sorted({h for h in seen if h not in ("127.0.0.1", "localhost", "::1")})
print(f"synthesised {n / 24000:.2f} s of audio; HF_HUB_OFFLINE={os.environ.get('HF_HUB_OFFLINE')!r}; "
      f"connections: {others or 'none'}")
sys.exit(1 if others else 0)
