"""Durable answer traces for offline scoring of the T144 shadow arms."""

import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile


def _encode(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _name(row):
    identity = {key: row[key] for key in ("student", "seed", "simulator", "weeks")}
    return f"{hashlib.sha256(_encode(identity)).hexdigest()}.jsonl.gz"


def write_trace_sidecar(directory, row, records):
    """Publish a complete sidecar before the caller emits any row referring to it."""
    directory.mkdir(parents=True, exist_ok=True)
    name = _name(row)
    target = directory / name
    header = {
        "type": "replay",
        "schema": "t144-answer-trace-v1",
        **{key: row[key] for key in ("student", "seed", "simulator", "weeks")},
        "blocked": "blocked" in row,
    }
    payload = gzip.compress(b"".join(_encode(record) for record in (header, *records)), mtime=0)
    with tempfile.NamedTemporaryFile(dir=directory) as pending:
        pending.write(payload)
        pending.flush()
        try:
            os.link(pending.name, target)
        except FileExistsError:
            if target.read_bytes() != payload:
                raise ValueError(f"T144 trace already exists with different evidence: {name}") from None
    return {"trace_sidecar_file": name, "trace_sidecar_sha256": hashlib.sha256(payload).hexdigest()}


def read_trace_sidecar(directory, row):
    """Read the ordered records only after verifying the row's compressed-file digest."""
    name = _name(row)
    if row["trace_sidecar_file"] != name:
        raise ValueError("T144 trace sidecar filename does not match the replay identity")
    payload = (Path(directory) / name).read_bytes()
    if hashlib.sha256(payload).hexdigest() != row["trace_sidecar_sha256"]:
        raise ValueError("T144 trace sidecar SHA-256 does not match the replay row")
    return [json.loads(line) for line in gzip.decompress(payload).splitlines()]
