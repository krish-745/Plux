"""Stage 2: the model picks skills from each topic's shortlist. One call per course. Cached on disk."""
import json, re, sys, os, collections
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retr, emb
D = retr.D
PROMPT = """You map the topics of a NEW university course onto skills that already exist in a curriculum.

For each topic you get a candidate list, `skill_id | skill name (aliases)`{ctxnote}. Choose the candidates that a student
learns when they study that topic. Rules:
- Pick only from that topic's own candidate list. Never invent an id.
- Pick a skill only if the topic really teaches it. Related-but-different skills are wrong picks.
- A topic may have no matching skill: then return an empty list. Do not force a match.
- Give each pick a score: 3 = clearly taught by this topic, 2 = probably taught, 1 = weak or partial.
- At most {maxpick} picks per topic, best first.

Answer with one JSON object per line and nothing else:
{{"topic": "<topic id>", "picks": [{{"skill": "<skill id>", "score": 3}}], "reason": "<at most 15 words>"}}

Course: {course}
"""
def cand_line(P, i, ctx):
    s = P.ids[i]; v = retr.D["skills"][s]; al = ", ".join(v.get("aliases") or [])
    line = f"{s} | {v['name']}" + (f" ({al})" if al else "")
    if ctx:
        ts = [retr.D["topics"][t]["name"] for t in retr.D["skill_topics"][s] if t in retr.D["topics"] and t not in P.drop][:2]
        if ts: line += f"  [under: {'; '.join(ts)}]"
    return line

def pick_course(cname, topics, P, shorts, ctx=False, maxpick=5, effort=None):
    """topics: [(id, name, desc)], shorts: {topic id: [skill index...]}. Returns {topic id: [(skill id, score)]}."""
    body = PROMPT.format(ctxnote=" (with the topics it already sits under)" if ctx else "", maxpick=maxpick, course=cname)
    for tid, tn, desc in topics:
        body += f"\nTopic {tid}: {tn}" + (f" - {desc}" if desc else "") + "\nCandidates:\n" + "\n".join(cand_line(P, i, ctx) for i in shorts[tid]) + "\n"
    txt = emb.chat([{"role": "user", "content": body}], tag="pick", effort=effort)
    out = {tid: [] for tid, _, _ in topics}; ok = {P.ids[i] for tid in shorts for i in shorts[tid]}
    for ln in txt.splitlines():
        ln = ln.strip().strip("`")
        if not ln.startswith("{"): continue
        try: o = json.loads(ln)
        except Exception: continue
        if o.get("topic") not in out: continue
        allowed = {P.ids[i] for i in shorts[o["topic"]]}
        for p in o.get("picks") or []:
            if isinstance(p, dict) and p.get("skill") in allowed and isinstance(p.get("score"), (int, float)):
                out[o["topic"]].append((p["skill"], float(p["score"])))
    return out
