"""Which scraped files does the final product actually use?

A manifest row is relevant when the seed (read from a git ref, default origin/v2-final)
references it by SHA-256 (documents.json, kg_resources.json) or by URL (kg_resources.json),
or when it comes from the deep-goal collection.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

GRAPHS = ("common", "cs", "me", "econ", "design", "founder", "upsc")
ROOT = Path(__file__).resolve().parents[2]


def git_json(ref: str, path: str):
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout
    return json.loads(out.decode("utf8"))


def norm_url(u: str | None) -> str:
    return (u or "").rstrip("/").lower()


def seed_refs(ref: str = "origin/v2-final"):
    """(set of sha256, set of normalised urls) referenced by the seed."""
    shas: set[str] = set()
    urls: set[str] = set()
    for g in GRAPHS:
        for d in git_json(ref, f"seed_data/kg/{g}/documents.json"):
            shas.add(d["sha256"])
        for r in git_json(ref, f"seed_data/kg/{g}/kg_resources.json"):
            if r.get("sha256"):
                shas.add(r["sha256"])
            if r.get("url"):
                urls.add(norm_url(r["url"]))
    return shas, urls


def relevant_external(ext_dir: Path, ref: str = "origin/v2-final"):
    """Yield manifest rows (dicts) with a file that the seed uses. ext_dir = External Scrapped Data folder."""
    shas, urls = seed_refs(ref)
    deep = ext_dir / "deep-goals-v6" / "manifest.jsonl"
    deep_shas: set[str] = set()
    if deep.exists():
        for line in deep.open(encoding="utf8"):
            if line.strip():
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                if j.get("sha256"):
                    deep_shas.add(j["sha256"])
    with (ext_dir / "manifest.jsonl").open(encoding="utf8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if not r.get("file"):
                continue
            if r.get("sha256") in shas or r.get("sha256") in deep_shas or norm_url(r.get("url")) in urls:
                yield r
