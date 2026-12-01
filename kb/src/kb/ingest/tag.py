"""Steps 6 and 7: the model groups the pieces and picks skills from the short list; code checks every answer.

- One call per batch of 40 pieces (offline's batch size), temperature 0, cached (model.cached).
- A group over 600 words is split in code, never sent back: that was about 80% of first-pass check failures in tests.
- check() (the offline checker) with the short list as the known skills, so a skill not on the list is refused.
- Any other error: one retry with the errors listed; still wrong, the batch is dropped and the rest of the file goes on.
- Skills under weight 0.2 are dropped (tests: precision 62.7% -> 64.7% for 79.1% -> 78.6% agreement).
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from kb.ingest import model
from kb.ingest.tags import MAX_WORDS, check, links

BATCH = 40
MIN_W = 0.2
PROMPT_VERSION = "group-and-tag-1"
SYSTEM = (Path(__file__).parent / "prompts" / "group_and_tag.md").read_text(encoding="utf-8")


def batch_text(sha: str, pieces: list[dict]) -> str:
    return "\n\n".join(f"=== chunk sha={sha} pid={p['pid']} words={p['words']} pages={json.dumps(p['pages'])} | "
                       f"{p['title']}\n{p['text']}" for p in pieces)


def parse(text: str) -> list[dict]:
    out = []
    for line in text.splitlines():
        line = line.strip().strip(",")
        if line.startswith("{"):
            try:
                out.append(json.loads(line))
            except ValueError:
                out.append({"_bad": line})  # kept so check() reports it
    return out


def split_oversized(groups: list[dict], words: dict[str, int]) -> list[dict]:
    """A group of several pieces over MAX_WORDS becomes consecutive parts of at most MAX_WORDS, each keeping the
    group's tags; a part after the first gets ' (part k)' in its title."""
    out = []
    for g in groups:
        pids = g.get("pids") or []
        if len(pids) < 2 or sum(words.get(p, 0) for p in pids) <= MAX_WORDS:
            out.append(g)
            continue
        parts, cur, n = [], [], 0
        for p in pids:
            w = words.get(p, 0)
            if cur and n + w > MAX_WORDS:
                parts.append(cur)
                cur, n = [], 0
            cur.append(p)
            n += w
        parts.append(cur)
        for k, part in enumerate(parts, 1):
            out.append({**g, "pids": part, "title": g.get("title", "") + (f" (part {k})" if k > 1 else "")})
    return out


def _lines(groups):
    return "\n".join(json.dumps(g, ensure_ascii=False) for g in groups if "_bad" not in g) + "".join(
        "\n" + g["_bad"] for g in groups if "_bad" in g)


def tag_batch(conn, sha: str, pieces: list[dict], list_text: str, leaves: set[str]) -> tuple[list[dict], dict]:
    """Groups for one batch (empty when the model's answer fails twice) and the batch's stats."""
    bt = batch_text(sha, pieces)
    words = {p["pid"]: p["words"] for p in pieces}
    user = f"# Skill list\n{list_text}\n\n# Pieces\n{bt}"
    stats = Counter()

    def ask(messages):
        r = model.cached(conn, "tag", PROMPT_VERSION, messages, lambda: model.complete(messages))
        stats["calls"] += 1
        stats["secs"] += r.get("secs", 0)
        stats["tokens_in"] += r.get("in", 0)
        stats["tokens_out"] += r.get("out", 0)
        groups = split_oversized(parse(r["text"]), words)
        return groups, check(bt, _lines(groups), leaves)

    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    groups, errors = ask(messages)
    if errors:
        stats["retried"] += 1
        messages = messages + [{"role": "assistant", "content": _lines(groups)},
                               {"role": "user", "content": "A checker found these mistakes. Answer again in full, fixed:\n"
                                + "\n".join(errors[:30])}]
        groups, errors = ask(messages)
    if errors:
        stats["dropped_batches"] += 1
        stats["dropped_pieces"] += len(pieces)
        return [], dict(stats, errors=errors[:10])
    return groups, dict(stats)


def tag(conn, sha: str, pieces: list[dict], list_text: str, leaves: set[str]) -> tuple[list[dict], dict]:
    """All groups of the file, in order, tidied: unknown skills and weights under MIN_W dropped, weights summing to at
    most 1. Returns (groups, stats)."""
    groups, stats = [], Counter()
    for i in range(0, len(pieces), BATCH):
        g, s = tag_batch(conn, sha, pieces[i:i + BATCH], list_text, leaves)
        groups += g
        stats.update({k: v for k, v in s.items() if isinstance(v, (int, float))})
    dropped = Counter()
    for g in groups:
        g["covers"] = [c for c in links(g.get("covers"), leaves, dropped, "", False) if c["w"] >= MIN_W]
        if g.get("junk"):
            g["covers"] = []
    return groups, dict(stats)
