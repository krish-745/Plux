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


def shape_errors(groups: list[dict]) -> list[str]:
    """Wrong types in the model's answer, found before anything else reads it (check() and split_oversized() assume
    the shapes are right): pids a list of strings, a string title, covers a list of {skill: str, w: number}."""
    errors = []
    for n, g in enumerate(groups, 1):
        if "_bad" in g:
            errors.append(f"line {n}: not JSON")
            continue
        pids, covers = g.get("pids"), g.get("covers") or []
        if not isinstance(pids, list) or not all(isinstance(p, str) for p in pids):
            errors.append(f"line {n}: pids must be a list of strings")
        if not isinstance(g.get("title", ""), str):
            errors.append(f"line {n}: title must be a string")
        if not isinstance(g.get("sha", ""), str):
            errors.append(f"line {n}: sha must be a string")
        if not isinstance(covers, list) or not all(
                isinstance(c, dict) and isinstance(c.get("skill"), str)
                and isinstance(c.get("w"), (int, float)) and not isinstance(c.get("w"), bool) for c in covers):
            errors.append(f'line {n}: covers must be a list of {{"skill": "<id>", "w": <number>}}')
    return errors


def validate(text: str, bt: str, words: dict, leaves: set[str]) -> tuple[list[dict], list[str]]:
    """(groups after the code fixes, errors): shapes first, then oversized groups split in code, then check()."""
    groups = parse(text)
    errors = shape_errors(groups)
    if errors:
        return groups, errors
    groups = split_oversized(groups, words)
    return groups, check(bt, _lines(groups), leaves)


def tag_batch(conn, sha: str, pieces: list[dict], list_text: str, leaves: set[str]) -> tuple[list[dict], dict]:
    """Groups for one batch (empty when the model's answer fails twice) and the batch's stats.
    Only a batch's final good answer is stored, under its first request's key: reprocessing then reads it back, even
    when it took a retry (the model would answer the first request differently next time). A dropped batch stores
    nothing, so trying again asks the model again."""
    bt = batch_text(sha, pieces)
    words = {p["pid"]: p["words"] for p in pieces}
    user = f"# Skill list\n{list_text}\n\n# Pieces\n{bt}"
    first = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    stats = Counter()
    stored = model.get(conn, "tag", PROMPT_VERSION, first)
    if stored is not None:
        groups, errors = validate(stored["text"], bt, words, leaves)
        if not errors:
            stats["cached"] += 1
            return groups, dict(stats)

    def ask(messages):
        r = model.complete(messages)
        model.beat()
        stats["calls"] += 1
        stats["secs"] += r.get("secs", 0)
        stats["tokens_in"] += r.get("in", 0)
        stats["tokens_out"] += r.get("out", 0)
        return r

    r = ask(first)
    groups, errors = validate(r["text"], bt, words, leaves)
    if errors:
        stats["retried"] += 1
        r = ask(first + [{"role": "assistant", "content": r["text"]},
                         {"role": "user", "content": "A checker found these mistakes. Answer again in full, fixed:\n"
                          + "\n".join(errors[:30])}])
        groups, errors = validate(r["text"], bt, words, leaves)
    if errors:
        stats["dropped_batches"] += 1
        stats["dropped_pieces"] += len(pieces)
        return [], dict(stats, errors=errors[:10])
    final = model.put(conn, "tag", PROMPT_VERSION, first, r)
    if final["text"] != r["text"]:  # another worker stored its answer first: use that one, so both agree
        groups, _ = validate(final["text"], bt, words, leaves)
    return groups, dict(stats)


def tag(conn, sha: str, pieces: list[dict], list_text: str, leaves: set[str]) -> tuple[list[dict], dict]:
    """All groups of the file, in order, tidied: unknown skills and weights under MIN_W dropped, weights summing to at
    most 1. Returns (groups, stats); stats["dropped_pieces"] counts pieces of batches that failed twice."""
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
