"""The server voice talks to nothing (§5.20). Run inside the container:

    docker compose exec tts python egress_check.py

Records every socket connect while the engines this container runs (TTS_ENGINES) load and speak a line. Exit 1 on any connection other than loopback.
"""

from __future__ import annotations

import os
import socket
import sys

seen: list[str] = []
_orig = socket.socket.connect


def _connect(self, address):  # noqa: ANN001
    seen.append(str(address[0] if isinstance(address, tuple) else address))
    return _orig(self, address)


socket.socket.connect = _connect  # type: ignore[method-assign]
_orig_cc = socket.create_connection


def _create_connection(address, *a, **k):  # noqa: ANN001
    seen.append(str(address[0]))
    return _orig_cc(address, *a, **k)


socket.create_connection = _create_connection  # type: ignore[assignment]

sys.path.insert(0, "/srv")
import engines as E  # noqa: E402

want = [e for e in os.environ.get("TTS_ENGINES", "supertonic").split(",") if e in E.ENGINES]
n = 0
for name in want:
    eng = E.ENGINES[name]()
    for chunk in E.stream(eng, "Your next step is stacks, about thirty minutes. Ready?", eng.voices[0], 5):
        n += len(chunk)
others = sorted({h for h in seen if h not in ("127.0.0.1", "localhost", "::1")})
print(f"synthesised {n / E.RATE:.2f} s of audio with {', '.join(want)}; connections: {others or 'none'}")
sys.exit(1 if others else 0)
