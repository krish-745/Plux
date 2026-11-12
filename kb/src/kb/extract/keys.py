"""Datalab API key holder that can be swapped mid-run.

The keys live in a dotenv-style file outside the repo (KB_DATALAB_KEY_FILE). It can hold one key
or a list, used in file order:
    DATALABS_SECRET_KEYS=key1,key2,key3
    DATALABS_SECRET_KEY=key1
    DATALABS_SECRET_KEY_2=key2
When a key is exhausted the run moves to the next unspent key in the file with no pause
(`next_key`). Only when every key is spent does it call `wait_for_new`, which blocks until either:
  - the user pastes a new key at the hidden prompt (interactive terminal), or
  - the key file is saved with a key that has not been spent (edit a key or add one to the list).
A pasted key is appended to the file (mode 600) so a restart picks it up. Spent keys are
remembered only as SHA-256 hashes. The key itself is never printed; logs show `…last4`.
"""
import atexit
import getpass
import hashlib
import os
import queue
import re
import sys
import threading
from pathlib import Path

KEY_NAMES = ("DATALABS_SECRET_KEY", "DATALAB_API_KEY", "CHANDRA_API_KEY")


def mask(key: str) -> str:
    return f"…{key[-4:]}" if key else "(none)"


def _digest(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def read_key_file(path: Path) -> tuple[str, str]:
    """Returns (var_name, key). Empty key if the file or variable is missing."""
    if not path.exists():
        return KEY_NAMES[0], ""
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, val = line.split("=", 1)
        name = name.strip().removeprefix("export ").strip()
        found[name] = val.strip().strip('"').strip("'")
    for n in KEY_NAMES:
        if found.get(n):
            return n, found[n]
    return next((n for n in KEY_NAMES if n in found), KEY_NAMES[0]), ""


_NAME_RE = re.compile(r"^(%s)S?(_\d+)?$" % "|".join(KEY_NAMES))


def read_keys(path: Path) -> list[str]:
    """Every key in the file, in file order, without blanks or duplicates. A variable named
    like a key name (plural, or with a _N suffix) may hold one key or a comma-separated list."""
    if not path.exists():
        return []
    out: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, val = line.split("=", 1)
        name = name.strip().removeprefix("export ").strip()
        if not _NAME_RE.match(name):
            continue
        for k in val.strip().strip('"').strip("'").split(","):
            k = k.strip().strip('"').strip("'")
            if k and k not in out:
                out.append(k)
    return out


def add_key_to_file(path: Path, key: str) -> None:
    """Append a key as the next numbered DATALABS_SECRET_KEY_N line, keeping every other line."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if key in read_keys(path):
        return
    n = 2
    names = {ln.split("=", 1)[0].strip().removeprefix("export ").strip() for ln in lines if "=" in ln}
    if KEY_NAMES[0] in names:
        while f"{KEY_NAMES[0]}_{n}" in names:
            n += 1
        name = f"{KEY_NAMES[0]}_{n}"
    else:
        name = KEY_NAMES[0]
    _write_lines(path, lines + [f"{name}={key}"])


def _write_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def write_key_file(path: Path, key: str) -> None:
    """Replace the key line in place, keeping every other line."""
    name, _ = read_key_file(path)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    out, done = [], False
    for line in lines:
        bare = line.strip().removeprefix("export ").strip()
        if not done and bare.split("=", 1)[0].strip() == name:
            out.append(f"{name}={key}")
            done = True
        else:
            out.append(line)
    if not done:
        out.append(f"{name}={key}")
    _write_lines(path, out)


class KeyRing:
    def __init__(self, key_file: Path, spent_file: Path, interactive: bool | None = None,
                 poll_seconds: float = 2.0, out=None):
        self.key_file = Path(key_file)
        self.spent_file = Path(spent_file)
        self.interactive = sys.stdin.isatty() if interactive is None else interactive
        self.poll = poll_seconds
        self.out = out or sys.stderr
        self._spent = set()
        if self.spent_file.exists():
            self._spent = {x.strip() for x in self.spent_file.read_text().splitlines() if x.strip()}
        self._typed: queue.Queue[str] = queue.Queue()
        self._reader: threading.Thread | None = None
        self.used = 0  # keys handed out in this run

    # -- state ---------------------------------------------------------------
    def is_spent(self, key: str) -> bool:
        return _digest(key) in self._spent

    def mark_spent(self, key: str) -> None:
        h = _digest(key)
        if h in self._spent:
            return
        self._spent.add(h)
        self.spent_file.parent.mkdir(parents=True, exist_ok=True)
        with self.spent_file.open("a") as f:
            f.write(h + "\n")

    def _file_key(self) -> str:
        """The first unspent key in the file, or ""."""
        return next((k for k in read_keys(self.key_file) if not self.is_spent(k)), "")

    def counts(self) -> tuple[int, int]:
        """(unspent, total) keys in the file."""
        keys = read_keys(self.key_file)
        return sum(1 for k in keys if not self.is_spent(k)), len(keys)

    def next_key(self, reason: str) -> str:
        """After a key is marked spent: the next unspent key in the file, or wait for one."""
        key = self._file_key()
        if key:
            left, total = self.counts()
            print(f"[ocr] {reason}\n[ocr] Switching to key {mask(key)} ({left} of {total} keys left).",
                  file=self.out, flush=True)
            self.used += 1
            return key
        return self.wait_for_new(reason + " Every key in the file is spent.")

    def current(self) -> str:
        """The usable key from the file, or block until one is supplied."""
        key = self._file_key()
        if key:
            self.used += 1
            return key
        return self.wait_for_new(f"No unspent Datalab key in {self.key_file}.")

    # -- waiting for a new key -----------------------------------------------
    def _start_reader(self) -> None:
        if self._reader is not None:
            return
        try:
            import termios
            fd = sys.stdin.fileno()
            saved = termios.tcgetattr(fd)
            atexit.register(lambda: termios.tcsetattr(fd, termios.TCSADRAIN, saved))
        except Exception:  # noqa: BLE001  (not a POSIX tty)
            pass

        def loop():
            while True:
                try:
                    self._typed.put(getpass.getpass("").strip())
                except (EOFError, OSError):
                    return

        self._reader = threading.Thread(target=loop, daemon=True)
        self._reader.start()

    def wait_for_new(self, reason: str) -> str:
        how = f"edit and save {self.key_file}"
        if self.interactive:
            how = f"paste a new key below (hidden) and press Enter, or {how}"
            self._start_reader()
        print(f"\n[ocr] {reason}\n[ocr] Paused. To resume, {how}.", file=self.out, flush=True)
        while True:
            key = self._file_key()
            if key:
                print(f"[ocr] Picked up key {mask(key)} from the file. Resuming.", file=self.out, flush=True)
                self.used += 1
                return key
            try:
                typed = self._typed.get(timeout=self.poll)
            except queue.Empty:
                continue
            if not typed:
                continue
            if self.is_spent(typed):
                print(f"[ocr] Key {mask(typed)} is already spent. Try another.", file=self.out, flush=True)
                continue
            add_key_to_file(self.key_file, typed)
            print(f"[ocr] Added key {mask(typed)} to {self.key_file}. Resuming.", file=self.out, flush=True)
            self.used += 1
            return typed
