"""XES3G5M cold-start benchmark: which model predicts a learner's first answers on a skill best?

Data: XES3G5M question-level (real, 18k learners, 7,652 maths questions). Raw files stay outside the repo; only
aggregates are written here.

Splits (all deterministic):
  learners  source 0 (train_valid file): 80% calibration, 20% development, by uid hash
            source 1 (test file): held-out test learners, never used to fit anything
  items     20% of qids by hash are "new items": dropped from calibration entirely

Regime A (new learner or new skill, known items): test answers on calibrated items.
Regime B (new items): test answers on new items, with difficulty from a prior (neutral, kc mean, text embedding)
            or the reference difficulty fitted on calibration learners' answers to those items.

Every model predicts each answer before seeing it. Scored on each (learner, kc)'s first 21 answers.

Run: .venv/bin/python -m experiments.knowledge_tracing_study.xes3g5m_coldstart.run
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from . import item_prior as ip
from .models import (BKT, FastK, Grid1PL, ItemOnly, Laplace1PL, LearnerState, Logistic, SkillCounts,
                     fit_logistic, lkt_features, pfa_features)

SCRATCH = Path("/tmp/claude-1000/s/312203392374/scratchpad")
EVENTS = SCRATCH / "xes_events.npz"
RAW = SCRATCH / "xes_raw/XES3G5M"
OUT = Path(__file__).parent / "results"
KMAX = 20
OPEN_GUESS = 0.02  # core_loop/fastk.py guess floor for an open answer
BUCKETS = [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 9), (10, 20)]
SEED = 20261205


def h(x, mod):
    return (np.asarray(x, np.uint64) * np.uint64(2654435761) % np.uint64(2**32)) % np.uint64(mod)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- calibration
def calibrate(u, q, y, c, n_items, iters=30, prior_b=1.0, prior_t=1.0):
    """Joint 1PL MAP with known guess floors: p = c + (1-c) sigmoid(theta_u - b_q). Alternating Newton."""
    uu, ui = np.unique(u, return_inverse=True)
    th = np.zeros(len(uu))
    b = np.zeros(n_items)
    for it in range(iters):
        for side in ("b", "t"):
            z = th[ui] - b[q]
            s = 1 / (1 + np.exp(-z))
            p = np.clip(c + (1 - c) * s, 1e-9, 1 - 1e-9)
            r = (1 - c) * s * (1 - s)
            g = (y - p) * r / (p * (1 - p))  # d loglik / dz
            info = r * r / (p * (1 - p))
            if side == "b":
                gb = -np.bincount(q, g, n_items) - b / prior_b
                hb = np.bincount(q, info, n_items) + 1 / prior_b
                b = b + gb / hb
            else:
                gt = np.bincount(ui, g, len(uu)) - th / prior_t
                ht = np.bincount(ui, info, len(uu)) + 1 / prior_t
                th = th + gt / ht
    return dict(zip(uu.tolist(), th.tolist())), b


def fit_items_given_theta(u, q, y, c, theta_of, items, n_items, iters=20):
    """Reference difficulty for held-out items, with learner abilities frozen from calibration."""
    th = np.array([theta_of[x] for x in u])
    b = np.zeros(n_items)
    for _ in range(iters):
        s = 1 / (1 + np.exp(-(th - b[q])))
        p = np.clip(c + (1 - c) * s, 1e-9, 1 - 1e-9)
        r = (1 - c) * s * (1 - s)
        g = (y - p) * r / (p * (1 - p))
        info = r * r / (p * (1 - p))
        b = b + (-np.bincount(q, g, n_items) - b) / (np.bincount(q, info, n_items) + 1)
    return b


# ---------------------------------------------------------------- sequential pass
def user_slices(uid):
    cut = np.flatnonzero(np.diff(uid)) + 1
    starts = np.r_[0, cut]
    ends = np.r_[cut, len(uid)]
    return starts, ends


def replay(ev, idx_users, b_of_event, models, logistic, collect_mask=None, kmax=KMAX):
    """Walk users in order. Returns dict model -> list of (p) and parallel arrays y, k, user, gn, mask."""
    uid, kc, y, c = ev["uid"], ev["kc"], ev["correct"], ev["c"]
    preds = {m.name: [] for m in models + logistic}
    ys, ks, us, gns, rows = [], [], [], [], []
    for s0, s1 in idx_users:
        g = LearnerState()
        st = {}
        for i in range(s0, s1):
            key = kc[i]
            b = b_of_event[i]
            ci = c[i]
            yi = int(y[i])
            ss = st.get(key)
            if ss is None:
                ss = st[key] = {"_n": 0, **{m.name: m.new_skill(g) for m in models if hasattr(m, "new_skill")},
                                "_counts": SkillCounts()}
            k = ss["_n"]
            if k <= kmax:
                if collect_mask is None or collect_mask[i]:
                    for m in models:
                        preds[m.name].append(m.predict(ss.get(m.name), b, ci))
                    for m in logistic:
                        preds[m.name].append(m.predict_g(ss["_counts"], g, b, ci))
                    ys.append(yi); ks.append(k); us.append(uid[i]); gns.append(g.n); rows.append(i)
                for m in models:
                    m.observe(ss.get(m.name), b, ci, yi)
                ss["_counts"].observe(yi)
            ss["_n"] = k + 1
            g.observe(b, ci, yi)
    out = {k_: np.asarray(v, float) for k_, v in preds.items()}
    return out, np.asarray(ys, float), np.asarray(ks), np.asarray(us), np.asarray(gns), np.asarray(rows)


def logistic_design(ev, idx_users, b_of_event, featurize, kmax=KMAX, mask=None):
    uid, kc, y, c = ev["uid"], ev["kc"], ev["correct"], ev["c"]
    X, Y, C = [], [], []
    for s0, s1 in idx_users:
        g = LearnerState()
        st = {}
        for i in range(s0, s1):
            sk = st.get(kc[i])
            if sk is None:
                sk = st[kc[i]] = SkillCounts()
            if sk.n <= kmax and (mask is None or mask[i]):
                X.append(featurize(sk, g, b_of_event[i])); Y.append(y[i]); C.append(c[i])
            sk.observe(int(y[i]))
            g.observe(b_of_event[i], c[i], int(y[i]))
    return np.asarray(X), np.asarray(Y, float), np.asarray(C)


def fit_bkt(ev, idx_users, kmax=KMAX):
    """Grid search pooled BKT on calibration sequences (per kc, first kmax+1 answers)."""
    seqs = []
    uid, kc, y = ev["uid"], ev["kc"], ev["correct"]
    for s0, s1 in idx_users:
        st = {}
        for i in range(s0, s1):
            st.setdefault(kc[i], []).append(int(y[i]))
        seqs.extend(v[: kmax + 1] for v in st.values())
    best = None
    for prior in (0.3, 0.5, 0.7, 0.85):
        for learn in (0.02, 0.08, 0.2):
            for slip in (0.05, 0.1, 0.2):
                for guess in (0.1, 0.25, 0.4, 0.6):
                    m = BKT(prior, learn, slip, guess)
                    ll = 0.0
                    for seq in seqs:
                        s = m.new_skill(None)
                        for yy in seq:
                            p = min(max(m.predict(s, 0, 0), 1e-9), 1 - 1e-9)
                            ll += math.log(p if yy else 1 - p)
                            m.observe(s, 0, 0, yy)
                    if best is None or ll > best[0]:
                        best = (ll, prior, learn, slip, guess)
    return BKT(*best[1:])


# ---------------------------------------------------------------- metrics
def auc(p, y):
    if y.min() == y.max():
        return float("nan")
    order = np.argsort(p, kind="mergesort")
    ranks = np.empty(len(p)); ranks[order] = np.arange(1, len(p) + 1)
    # average ties
    sp = p[order]
    i = 0
    while i < len(sp):
        j = i
        while j + 1 < len(sp) and sp[j + 1] == sp[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = (i + j + 2) / 2
        i = j + 1
    npos = y.sum(); nneg = len(y) - npos
    return float((ranks[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def score(preds, y, ks, us, base="fastk", draws=1000, sel=None):
    rng = np.random.default_rng(SEED)
    rows = []
    for lo, hi in BUCKETS + [(0, KMAX)]:
        m = (ks >= lo) & (ks <= hi)
        if sel is not None:
            m &= sel
        if m.sum() == 0:
            continue
        users, inv = np.unique(us[m], return_inverse=True)
        idx = rng.integers(0, len(users), (draws, len(users)))
        counts = np.bincount(inv, minlength=len(users)).astype(float)
        bsq = {name: (p[m] - y[m]) ** 2 for name, p in preds.items()}
        base_sum = np.bincount(inv, bsq[base], len(users)) if base in bsq else None
        for name, p in preds.items():
            pp = np.clip(p[m], 1e-6, 1 - 1e-6)
            yy = y[m]
            row = {"bucket": f"{lo}" if lo == hi else f"{lo}-{hi}", "model": name, "n": int(m.sum()),
                   "learners": int(len(users)), "brier": float(bsq[name].mean()),
                   "logloss": float(-np.mean(yy * np.log(pp) + (1 - yy) * np.log(1 - pp))),
                   "auc": auc(pp, yy), "mean_p": float(pp.mean()), "mean_y": float(yy.mean())}
            if base_sum is not None and name != base:
                d = np.bincount(inv, bsq[name], len(users)) - base_sum
                boot = d[idx].sum(1) / counts[idx].sum(1)
                row["diff_vs_" + base] = float(d.sum() / counts.sum())
                row["ci95"] = [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))]
            rows.append(row)
    return rows


def table(rows, title, cols=("brier", "logloss", "auc")):
    lines = [f"### {title}", ""]
    buckets = list(dict.fromkeys(r["bucket"] for r in rows))
    models = list(dict.fromkeys(r["model"] for r in rows))
    by = {(r["bucket"], r["model"]): r for r in rows}
    for col in cols:
        lines += [f"**{col}** (n per bucket in the header)", "",
                  "| model | " + " | ".join(f"k={b} (n={by[(b, models[0])]['n']:,})" for b in buckets) + " |",
                  "|---|" + "---:|" * len(buckets)]
        for mname in models:
            lines.append(f"| {mname} | " + " | ".join(
                f"{by[(b, mname)][col]:.4f}" if (b, mname) in by else "" for b in buckets) + " |")
        lines.append("")
    lines += ["**Brier difference vs fastk, all k (95% learner bootstrap)**", "",
              "| model | diff | 95% CI |", "|---|---:|---|"]
    for mname in models:
        r = by.get((f"0-{KMAX}", mname))
        if r and "ci95" in r:
            lines.append(f"| {mname} | {r['diff_vs_fastk']:+.4f} | [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}] |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main
def main(max_test_users=None, fit_users=3000):
    t0 = time.time()
    OUT.mkdir(exist_ok=True)
    d = np.load(EVENTS)
    ev = {k: d[k] for k in ("uid", "qid", "kc", "correct", "source")}
    n_items = int(max(ev["qid"].max(), d["item_qid"].max())) + 1
    guess = np.full(n_items, OPEN_GUESS)
    ig = d["item_guess"].astype(float)
    guess[d["item_qid"]] = np.where(ig > 0, ig, OPEN_GUESS)
    ev["c"] = guess[ev["qid"]]
    new_item = np.zeros(n_items, bool)
    new_item[np.arange(n_items)] = h(np.arange(n_items), 5) == 0
    src = ev["source"]
    dev_user = h(ev["uid"], 5) == 0
    calib = (src == 0) & ~dev_user
    dev = (src == 0) & dev_user
    test = src == 1
    ev_new = new_item[ev["qid"]]
    log("events", len(ev["uid"]), "calib", calib.sum(), "dev", dev.sum(), "test", test.sum(),
        "new-item events in test", int((test & ev_new).sum()))

    # 1. item calibration on calibration learners, known items only
    m = calib & ~ev_new
    theta_of, b = calibrate(ev["uid"][m], ev["qid"][m], ev["correct"][m].astype(float), ev["c"][m], n_items)
    seen = np.bincount(ev["qid"][m], minlength=n_items)
    log("calibrated items", int((seen > 0).sum()), "b sd", float(b[seen > 0].std()))

    # reference difficulty for new items (calibration learners' answers, abilities frozen)
    m2 = calib & ev_new
    b_ref_new = fit_items_given_theta(ev["uid"][m2], ev["qid"][m2], ev["correct"][m2].astype(float),
                                      ev["c"][m2], theta_of, None, n_items)
    seen_new = np.bincount(ev["qid"][m2], minlength=n_items)

    # 2. difficulty priors for new items
    known = np.flatnonzero((seen >= 5) & ~new_item)
    newq = np.flatnonzero(new_item & (seen_new >= 5))
    # kc mean prior
    first_kc = {}
    for qq, kk in zip(ev["qid"], ev["kc"]):
        first_kc.setdefault(int(qq), int(kk))
    kc_sum, kc_w = {}, {}
    for qq in known:
        kk = first_kc.get(int(qq))
        kc_sum[kk] = kc_sum.get(kk, 0.0) + b[qq] * seen[qq]
        kc_w[kk] = kc_w.get(kk, 0.0) + seen[qq]
    gmean = float(np.average(b[known], weights=seen[known]))
    b_kc = np.zeros(n_items)
    for qq in range(n_items):
        kk = first_kc.get(qq)
        b_kc[qq] = (kc_sum[kk] + gmean * 20) / (kc_w[kk] + 20) if kk in kc_sum else gmean
    # embedding ridge prior
    emb = ip.load_embeddings(RAW / "metadata/embeddings/qid2content_emb.json")
    questions = json.loads((RAW / "metadata/questions.json").read_text())
    feats = ip.simple_features(questions)
    Xk = ip.build_matrix(known.tolist(), emb, feats)
    wk = np.sqrt(seen[known].astype(float))
    alpha = ip.choose_alpha(Xk, b[known], wk)
    ridge = ip.RidgePrior(alpha=alpha).fit(Xk, b[known], wk)
    b_ridge = np.zeros(n_items)
    allq = np.arange(n_items)
    b_ridge[allq] = ridge.predict(ip.build_matrix(allq.tolist(), emb, feats))
    # ridge + kc: residual-free blend chosen on known items by CV-free simple average
    b_blend = 0.5 * b_ridge + 0.5 * b_kc
    prior_quality = {}
    for name, bb in [("neutral_0", np.zeros(n_items)), ("global_mean", np.full(n_items, gmean)), ("kc_mean", b_kc),
                     ("embedding_ridge", b_ridge), ("ridge_plus_kc", b_blend)]:
        e = bb[newq] - b_ref_new[newq]
        w = seen_new[newq]
        prior_quality[name] = {"rmse_vs_reference": float(np.sqrt(np.average(e ** 2, weights=w))),
                               "corr": float(np.corrcoef(bb[newq], b_ref_new[newq])[0, 1]) if bb[newq].std() > 0 else None}
    log("prior quality", prior_quality, "ridge alpha", alpha)

    # 3. pooled fits on a sample of calibration learners
    uid = ev["uid"]
    starts, ends = user_slices(uid)
    first_uid = uid[starts]
    is_calib_user = calib[starts]
    is_dev_user = dev[starts]
    is_test_user = test[starts]
    rng = np.random.default_rng(SEED)
    cal_users = [(s, e) for s, e, ok in zip(starts, ends, is_calib_user) if ok]
    pick = rng.choice(len(cal_users), min(fit_users, len(cal_users)), replace=False)
    fit_set = [cal_users[i] for i in sorted(pick)]
    b_event_known = b[ev["qid"]]  # new items get b=0 here; masked out of fitting below
    known_mask = ~ev_new
    Xp, Yp, Cp = logistic_design(ev, fit_set, b_event_known, pfa_features, mask=known_mask)
    pfa = Logistic("pfa", pfa_features, fit_logistic(Xp, Yp, Cp))
    Xl, Yl, Cl = logistic_design(ev, fit_set, b_event_known, lkt_features, mask=known_mask)
    lkt = Logistic("lkt", lkt_features, fit_logistic(Xl, Yl, Cl))
    log("pfa coef", np.round(pfa.coef, 3).tolist(), "lkt coef", np.round(lkt.coef, 3).tolist(), "n", len(Yl))
    bkt = fit_bkt(ev, fit_set[:800])
    log("bkt", bkt.prior, bkt.learn, bkt.slip, bkt.guess)

    # 4. tune the learner-prior shrink for 1PL on development learners (grid only)
    dev_users = [(s, e) for s, e, ok in zip(starts, ends, is_dev_user) if ok][:600]
    shrink_scores = {}
    for sh in (0.0, 0.5, 1.0, 1.25, 1.5):
        for v0 in (0.5, 1.0):
            pr, yy, *_ = replay(ev, dev_users, b_event_known, [Grid1PL(v0, True, sh)], [], collect_mask=known_mask)
            shrink_scores[f"{sh}|{v0}"] = float(np.mean((list(pr.values())[0] - yy) ** 2))
    best = min(shrink_scores, key=shrink_scores.get)
    shrink, var_lp = (float(x) for x in best.split("|"))
    log("dev shrink brier", shrink_scores, "chosen", shrink)

    models = [ItemOnly(), FastK(), FastK(learner_prior=True), Laplace1PL(1.0), Grid1PL(1.0),
              Laplace1PL(var_lp, True, shrink), Grid1PL(var_lp, True, shrink), bkt]
    logistic = [pfa, lkt]
    test_users = [(s, e) for s, e, ok in zip(starts, ends, is_test_user) if ok]
    if max_test_users:
        test_users = test_users[:max_test_users]

    # 5. Regime A: known items
    log("regime A on", len(test_users), "test learners")
    pr, yy, ks, us, gns, _ = replay(ev, test_users, b_event_known, models, logistic, collect_mask=known_mask)
    rows_a = score(pr, yy, ks, us)
    rows_new_learner = score(pr, yy, ks, us, sel=gns < 10)
    log("regime A done", len(yy))

    # 6. Regime B: new items, one pass per difficulty source; known items keep calibrated b
    rows_b = {}
    small = [ItemOnly(), FastK(), FastK(learner_prior=True), Grid1PL(1.0), Grid1PL(var_lp, True, shrink)]
    for name, bb in [("neutral_0", np.zeros(n_items)), ("global_mean", np.full(n_items, gmean)), ("kc_mean", b_kc),
                     ("embedding_ridge", b_ridge), ("ridge_plus_kc", b_blend), ("reference_fitted", b_ref_new)]:
        b_event = np.where(ev_new, bb[ev["qid"]], b_event_known)
        prb, yb, kb, ub, _, _ = replay(ev, test_users, b_event, small, [lkt], collect_mask=ev_new)
        rows_b[name] = score(prb, yb, kb, ub)
        log("regime B", name, len(yb))

    meta = {
        "dataset": "XES3G5M question level (NeurIPS 2023 datasets track), real learners",
        "archive_sha256": "62d145bd995248f78726a0b6ab69612cf418e3118d0fe01bfe6f4c61b5072f73",
        "events_npz_sha256": hashlib.sha256(EVENTS.read_bytes()).hexdigest(),
        "events": int(len(uid)), "calib_events": int(calib.sum()), "dev_events": int(dev.sum()),
        "test_events": int(test.sum()), "test_learners": len(test_users),
        "new_item_share": 0.2, "kmax": KMAX, "guess_floor": "1/options for MCQ, 0.02 open",
        "fit_users": len(fit_set), "pfa_coef": pfa.coef.tolist(), "lkt_coef": lkt.coef.tolist(),
        "lkt_features": ["intercept", "b", "log1p skill wins", "log1p skill fails", "skill trace",
                         "log1p learner wins", "log1p learner fails", "learner trace", "first on skill"],
        "bkt": [bkt.prior, bkt.learn, bkt.slip, bkt.guess], "shrink": shrink, "learner_prior_var0": var_lp, "shrink_dev_brier": shrink_scores,
        "ridge_alpha": alpha, "prior_quality_new_items": prior_quality, "seconds": round(time.time() - t0),
    }
    (OUT / "results.json").write_text(json.dumps(
        {"meta": meta, "regime_a": rows_a, "regime_a_new_learner": rows_new_learner, "regime_b": rows_b},
        indent=1))
    md = ["# XES3G5M cold start: results", "", "Generated by `run.py`. Lower Brier and log loss are better.", "",
          "```json", json.dumps(meta, indent=1), "```", "",
          table(rows_a, "Regime A: known items, by the learner's answer number k on that skill"),
          table(rows_new_learner, "Regime A, brand-new learners only (fewer than 10 answers in total)"),
          ]
    for name, rows in rows_b.items():
        md.append(table(rows, f"Regime B: new items, difficulty from {name}"))
    (OUT / "RESULTS.md").write_text("\n".join(md))
    log("wrote", OUT / "RESULTS.md")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
