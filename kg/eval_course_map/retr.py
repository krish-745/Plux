"""Stage 1: the shortlist. Flat embedding, keyword, hybrid (RRF) and top-down variants, scored against the seed's real links."""
import json, re, math, collections, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data, emb
D = data.build()
SV = emb.seed_vectors()
STOP = set("a an the of and or in on for to with by as at from is are be its it this that into using use via their".split())
tok = lambda s: [w for w in re.findall(r"[a-z0-9+#]+", s.lower()) if w not in STOP]

def pool_of(graph): return [s for s, v in D["skills"].items() if v["graph"] in data.POOL_GRAPHS[graph]]

def sk_text_name(s): v = D["skills"][s]; return " · ".join(x for x in [v["name"], ", ".join(v.get("aliases") or [])] if x)
def ctx_text(s, drop):
    v = D["skills"][s]; names = sorted({D["topics"][t]["name"] for t in D["skill_topics"][s] if t not in drop})
    return " · ".join(x for x in [", ".join(names), v["name"], ", ".join(v.get("aliases") or [])] if x)

class Pool:
    """Everything for one graph's pool, with the held-out course's topic names stripped from the context vectors."""
    def __init__(self, graph, course):
        self.graph, self.course = graph, course
        self.ids = pool_of(graph); self.ix = {s: i for i, s in enumerate(self.ids)}
        drop = self.drop = set(D["course_topics"].get(course, []))
        self.V_name = emb.embed([sk_text_name(s) for s in self.ids])
        over = [s for s in self.ids if drop & set(D["skill_topics"][s])]
        ov = emb.embed([ctx_text(s, drop) for s in over]) if over else []
        self.V_ctx = np.stack([SV[s] for s in self.ids]); 
        for s, v in zip(over, ov): self.V_ctx[self.ix[s]] = v
        # existing topics (not the held-out course's) with their seed vectors, for the top-down variant
        self.T = [t for t, v in D["topics"].items() if v["graph"] in data.POOL_GRAPHS[graph] and t not in drop and t in SV and D["topic_course"].get(t)] if False else \
                 [t for t, v in D["topics"].items() if v["graph"] in data.POOL_GRAPHS[graph] and t not in drop and t in SV]
        self.TV = np.stack([SV[t] for t in self.T])
        self.tix = {t: i for i, t in enumerate(self.T)}
        self.parents = [[self.tix[t] for t in D["skill_topics"][s] if t in self.tix] for s in self.ids]
        # BM25 over name + aliases
        docs = [tok(sk_text_name(s)) for s in self.ids]; self.df = collections.Counter(w for d in docs for w in set(d))
        self.docs = [collections.Counter(d) for d in docs]; self.dl = np.array([len(d) for d in docs], float); self.avg = self.dl.mean()
    def bm25(self, q, k1=1.2, b=0.75):
        N = len(self.ids); sc = np.zeros(N)
        for w in set(tok(q)):
            if w not in self.df: continue
            idf = math.log(1 + (N - self.df[w] + .5) / (self.df[w] + .5))
            for i, d in enumerate(self.docs):
                f = d.get(w, 0)
                if f: sc[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * self.dl[i] / self.avg))
        return sc

def ranks(score): 
    order = np.argsort(-score, kind="stable"); r = np.empty(len(score), int); r[order] = np.arange(len(score)); return r

def shortlist(P, qv, qtext, mode, K, lam=0.5, vecs="ctx"):
    """Indexes of the top-K skills for one topic. mode: flat | bm25 | rrf | hier."""
    V = P.V_ctx if vecs == "ctx" else P.V_name
    s = V @ qv
    if mode == "flat": sc = s
    elif mode == "bm25": sc = P.bm25(qtext) + 1e-6 * s
    elif mode == "rrf": sc = 1 / (60 + ranks(s)) + 1 / (60 + ranks(P.bm25(qtext) + 1e-6 * s))
    elif mode == "hier":
        ts = P.TV @ qv; tm = np.array([max((ts[j] for j in ps), default=0.0) for ps in P.parents]); sc = s + lam * tm
    else: raise ValueError(mode)
    return list(np.argsort(-sc, kind="stable")[:K]), s

def queries(c, t, variant, sets_d):
    cn = sets_d["course_name"]; tn = sets_d["topic_name"][t]; desc = sets_d.get("desc", {}).get(t, "")
    sib = [sets_d["topic_name"][x] for x in sets_d["topic_order"] if x != t]
    return {"name": tn, "course": f"{cn}: {tn}", "sib": f"{cn}: {tn}. Other topics in this course: " + "; ".join(sib),
            "desc": f"{tn}. {desc}".strip(), "cdesc": f"{cn}: {tn}. {desc}".strip()}[variant]

def union_shortlist(P, qv, qtext, K, K2, lam=0.3):
    """Flat embedding top-K (name vectors) plus the top-K2 of the top-down variant (context vectors) that are not already in."""
    a, s = shortlist(P, qv, qtext, "flat", K, vecs="name")
    b, _ = shortlist(P, qv, qtext, "hier", K2, lam, vecs="ctx")
    return a + [i for i in b if i not in set(a)], s
