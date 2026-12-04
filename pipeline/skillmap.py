"""T019: rebuild a graph's external skills from External Scrapped Data/Skill Map.xlsx (L1 > L2 > L3).

Usage (FUNDA_GRAPH=cs|founder|design):
  uv run --with openpyxl --project kb python pipeline/skillmap.py --tree    write the L1 files to work/<graph>/skillmap/
  uv run --with openpyxl --project kb python pipeline/skillmap.py --apply   replace kg/<graph>/ext/courses with them

L1 is a course-shaped file (kg/<graph>/ext/courses/<prefix>l1_*.json), L2 a topic, L3 a leaf skill. An L3 that sits under
several L2s is defined once and referenced elsewhere ({"ref": id}). In cs an L3 whose name equals exactly one internal
skill's name refs that skill instead of making a new one (D016: match CSE first). Sheets: cs reads "SDE Skills" and
"AI-ML Engineering", founder reads "Product-Founder", design reads "Designer" ("(shared with Product)" is dropped
from an L2 name: the two graphs are standalone, D016). A same-named L2 with different L3s in two sheets gets the
second sheet's tag as a suffix (Interview Prep > Coding Round).

--apply in cs also needs pipeline/skillmap_map.json ({old x_ leaf: new leaf id or null}); every old external leaf must be
listed. It rewrites resource covers (weights of merged covers add up; a resource left with none goes to
work/cs/skillmap/dropped_resources.jsonl), the goals' external part (sheet L3s, each at the max old rating merged into
it, else 0.4; "Mobile (optional)" at most 0.2; founder from its journeys.md cards), the goals' "groups" (GROUPS:
alternatives, where a goal needs n of the listed L3s and not all), skill_aliases.json and skill_same.json.
Run it again after ext_apply.py or apply_goals.py: they write from work/ and bring the old ids back.
"""
import json, re, shutil, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kg"))
from paths import GRAPH, KG, WORK, kg_glob  # noqa: E402

def _xlsx_path():
    p = REPO / "External Scrapped Data" / "Skill Map.xlsx"
    if not p.exists() and (REPO / ".git").is_file():
        gitdir = Path((REPO / ".git").read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
        p = gitdir.parent.parent.parent / "External Scrapped Data" / "Skill Map.xlsx"
    return p


XLSX = _xlsx_path()
SHEETS = {"cs": {"SDE Skills": ("sde", "goal_software_engineer"), "AI-ML Engineering": ("ai", "goal_ai_engineer")},
          "founder": {"Product-Founder": ("fnd", "goal_founder")},
          "design": {"Designer": ("des", "goal_designer")}}
PREFIX = {"cs": "x_", "founder": "fnd_", "design": "des_"}
OUT = WORK / "skillmap"
DEFAULT_W, OPTIONAL_W, DEEPER_W = 0.4, 0.2, 0.4
# Founder and design L2s are journeys.md cards: core 1.0, support 0.7, Deeper 0.4 (the SDE and AI sheets do not match
# their cards). "Framing a problem" is core for a founder and support for a designer.
CARD_W = {"founder": {"Framing a problem": 1.0, "Customer interviews": 1.0, "Picking a segment": 0.7, "Metrics": 1.0,
                      "Prioritising": 0.7, "Prototyping": 1.0, "Unit economics": 1.0, "Getting users": 0.7, "Pitching": 1.0,
                      "A first version": 1.0, "Mock investor round": 1.0, "Market sizing": 0.7},
          "design": {"Visual hierarchy": 1.0, "Layout and spacing": 1.0, "Colour and contrast": 1.0,
                     "Customer interviews": 1.0, "Framing a problem": 0.7, "Laws of UX": 1.0, "Usability testing": 0.7,
                     "Wireframing": 1.0, "Prototyping": 1.0, "Working in a design tool": 0.7, "A case study": 1.0,
                     "Design critique round": 1.0, "UX research": 0.7, "Accessibility": 0.7,
                     "Agent experience": 1.0}}.get(GRAPH, {})
# Rows the sheet lacks, from the deep-goal cards (T034 B.7 to B.9; docs/sources/deep-goals/source-map.yaml: q_mental_arithmetic,
# q_estimation, q_market_making, q_options_and_betting, f_market_sizing, d_ux_research, d_accessibility, d_agent_experience).
# Kept here, not in the gitignored sheet. An (L1, L2) the sheet already has gets these L3s appended; a name already in the
# graph (TAM/SAM/SOM) becomes a ref, not a copy. cs rows accept an optional 4th goal field (default goal_quant).
EXTRA = {"cs": [("Quant", "Mental Arithmetic", ["Speed arithmetic", "Fractions and percentages", "Number sequence patterns"]),
                ("Quant", "Estimation", ["Fermi estimation", "Estimation sanity checks"]),
                ("Quant", "Market Making", ["Two-sided quotes", "Inventory skew", "Updating quotes on order flow"]),
                ("Quant", "Options and Betting", ["Option payoffs and profit", "Put-call parity", "Kelly sizing"]),
                ("GATE General Aptitude", "Verbal Aptitude",
                 ["Grammatically correct sentences and subject-verb agreement", "Tenses", "Active and passive voice",
                  "Advanced vocabulary", "Reading comprehension, interpretation and critical analysis", "Verbal reasoning"],
                 "goal_gate_cs"),
                ("GATE General Aptitude", "Quantitative Aptitude",
                 ["Fractions and percentages", "Number sequence patterns", "Numerical aptitude", "Data interpretation"],
                 "goal_gate_cs"),
                ("GATE General Aptitude", "Analytical and Spatial Aptitude",
                 ["Analytical reasoning", "Spatial reasoning"],
                 "goal_gate_cs")],
         "founder": [("Business", "Market sizing", ["Top-down sizing", "Bottom-up sizing", "Sanity-checking an estimate",
                                                    "TAM/SAM/SOM"])],
         "design": [("People", "UX research", ["Research planning", "Recruiting and sampling", "Synthesis across methods",
                                               "Research ops"]),
                    ("People", "Accessibility", ["Target size", "Focus order", "Error identification"]),
                    ("Making", "Agent experience", ["Tool and capability descriptions", "Confirm and undo",
                                                    "Failure and hand-off", "Showing uncertainty", "Conversation design"])]}
# Alternatives: (group id, n, L3 names). A goal needs n of the listed L3s, not all; L3s outside a group stay compulsory.
# A group named by an L1 lists no names: its L2s are the options, and n counts L2s (learn every L3 of n of them).
_SDE = [("x_l1_languages", 1, None),  # one language in depth
        ("x_l2_frameworks", 1, ["Node.js/Express", "Django/FastAPI", "Spring Boot"]),
        ("x_l2_state_management", 1, ["Redux", "Context API", "Zustand", "React Query"]),
        ("x_l2_relational_dbs", 1, ["PostgreSQL", "MySQL"]),
        ("x_l2_nosql", 1, ["MongoDB", "Cassandra", "DynamoDB"]),
        ("x_l2_caching_and_cdn", 1, ["Redis", "Memcached"]),
        ("x_l2_message_queues", 1, ["Kafka", "RabbitMQ"]),
        ("x_l2_ci_cd", 1, ["GitHub Actions", "Jenkins"]),
        ("x_l2_iac", 1, ["Terraform", "CloudFormation"]),
        ("x_l2_lld_problems", 2, ["Parking lot", "Elevator", "BookMyShow", "Splitwise", "Rate limiter"]),
        ("x_l2_design_problems", 2, ["URL shortener", "Chat app", "News feed", "Uber", "YouTube"])]
_AI = [("x_l2_visualization", 1, ["Matplotlib", "Seaborn", "Plotly"]),
       ("x_l2_ml_libraries", 1, ["XGBoost", "LightGBM"]),
       ("x_l2_dl_frameworks", 1, ["PyTorch", "TensorFlow/Keras", "JAX"]),
       ("x_l2_cnns", 1, ["VGG", "EfficientNet"]),
       ("x_l2_embeddings", 1, ["Word2Vec", "GloVe", "FastText"]),
       ("x_l1_specialized_ml", 1, None),  # one of recommenders, time series, RL
       ("x_l2_experiment_tracking", 1, ["MLflow", "Weights & Biases"]),
       ("x_l2_model_serving", 1, ["FastAPI", "TorchServe", "Triton", "ONNX"]),
       ("x_l2_cloud_ml_platforms", 1, ["AWS SageMaker", "GCP Vertex AI", "Azure ML"]),
       ("x_l2_ml_system_design_design_problems", 2, ["Recommendation feed", "Search ranking", "Fraud detection", "Ad click prediction",
                                       "RAG chatbot"])]
_FND = [("fnd_l2_prioritising", 2, ["RICE", "MoSCoW", "Impact vs effort", "Kano model"]),
        ("fnd_l2_prototyping", 1, ["Clickable mockups (Figma)", "No-code tools"]),
        ("fnd_l2_getting_users", 2, ["Cold outreach", "Content & SEO", "Communities", "Referral loops"])]
GROUPS = {"cs": {"goal_software_engineer": _SDE, "goal_ai_engineer": _AI}, "founder": {"goal_founder": _FND}}


def slug(s):
    s = s.lower().replace("&", " and ").replace("+", "p").replace("#", "sharp")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def split_l3(cell):
    """Comma split that keeps parentheses whole; drops a trailing 'Goal: ...' pass criterion."""
    cell = re.split(r"\.\s*Goal:", str(cell))[0]
    out, depth, cur = [], 0, ""
    for ch in cell:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return [x for x in out if x]


def read_sheets():
    import openpyxl
    wb = openpyxl.load_workbook(XLSX, read_only=True)
    rows = []
    for title, (tag, goal) in SHEETS[GRAPH].items():
        for r in list(wb[title].iter_rows(values_only=True))[1:]:
            if r and r[0]:
                rows.append((tag, goal, r[0].strip(), r[1].replace("(shared with Product)", "").strip(), split_l3(r[2])))
    for row in EXTRA.get(GRAPH, []):
        l1, l2, items, *rest = row
        goal = rest[0] if rest else "goal_quant"
        if GRAPH == "cs":
            rows.append((goal.removeprefix("goal_"), goal, l1, l2, items))
            continue
        row = next((r for r in rows if r[2] == l1 and r[3].replace(" (Deeper)", "") == l2), None)
        if row:
            row[4].extend(i for i in items if i not in row[4])
        else:
            tag, goal = next(iter(SHEETS[GRAPH].values()))
            rows.append((tag, goal, l1, l2, items))
    return rows


def norm(name):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name.lower().replace("&", " and ")).split())


def internal_names():
    """normalised name or alias -> internal leaf id, where it names one skill (same_as duplicates count as one)."""
    canon = {}
    same = KG / "skill_same.json"
    for k, dups in (json.loads(same.read_text(encoding="utf-8")) if same.exists() else {}).items():
        for d in dups if k != "_review" else []:
            canon[d] = k
    names, seen = {}, defaultdict(set)

    def walk(ts):
        for t in ts:
            if "ref" in t:
                continue
            if t.get("children"):
                walk(t["children"])
            else:
                names[t["id"]] = t["name"]
    for p in kg_glob("*/courses/*.json"):
        if p.parent.parent.name != "ext":
            walk(json.loads(p.read_text(encoding="utf-8")).get("topics", []))
    al = KG / "skill_aliases.json"
    aliases = json.loads(al.read_text(encoding="utf-8")) if al.exists() else {}
    for i, n in names.items():
        for x in [n] + (aliases.get(i) or []):
            seen[norm(x)].add(canon[i] if canon.get(i) in names else i)  # an external canonical is about to go
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def tree(rows):
    """Returns (files {id: course dict}, l3 {id: {name, goals: {goal: default weight}, internal, home}})."""
    p, inner = PREFIX[GRAPH], internal_names() if GRAPH == "cs" else {}
    files, l2s, l3, byname = {}, {}, {}, {}
    for tag, goal, l1, l2, items in rows:
        cid = f"{p}l1_{slug(l1.replace('(optional)', ''))}"
        f = files.setdefault(cid, {"course_id": cid, "course_name": l1.replace(" (optional)", ""), "course_type": "External",
                                   "semester": 99, "credits": 0, "origin": "external", "areas": [], "topics": []})
        deeper = "(Deeper)" in l2
        l2 = l2.replace(" (Deeper)", "")
        w0 = OPTIONAL_W if "optional" in l1.lower() else CARD_W.get(l2, DEEPER_W if deeper else DEFAULT_W)
        if goal in ("goal_quant", "goal_gate_cs"):
            w0 = 1.0
        key = (cid, l2)
        if key in l2s and l2s[key][1] != items:  # same L2 name, other L3s: keep both
            key = (cid, f"{l2} ({tag})")
        new = key not in l2s  # else the same L2 in a second sheet (DSA): only the goal is new
        if new:
            tid = f"{p}l2_{slug(key[1])}"
            if any(t["id"] == tid for c in files.values() for t in c["topics"]):  # same L2 name under another L1
                tid = f"{p}l2_{slug(l1)}_{slug(key[1])}"
            topic = {"id": tid, "name": l2, "children": []}
            l2s[key] = (topic["id"], items)
            f["topics"].append(topic)
        for i in items:
            sid = l3_id(i, p, inner, byname, l2)
            if new and all((c.get("id") or c["ref"]) != sid for c in topic["children"]):
                topic["children"].append({"ref": sid} if sid in l3 or sid in inner.values() else {"id": sid, "name": i})
            l3.setdefault(sid, {"name": i, "goals": {}, "internal": sid in inner.values(),
                                "home": None if sid in inner.values() else l2s[key][0]})
            l3[sid]["goals"][goal] = max(l3[sid]["goals"].get(goal, 0), w0)
    return files, l3


def groups(l3, files):
    """{goal: {group id: (n, [l3 ids])}} from GROUPS, names resolved to ids (an L1 group: every L3 of the L1)."""
    byname = {v["name"].lower(): k for k, v in l3.items()}
    out = {}
    for goal, gs in GROUPS.get(GRAPH, {}).items():
        for gid, n, names in gs:
            if names is None:
                tops = files[gid]["topics"]
                ids = list(dict.fromkeys(c.get("id") or c["ref"] for t in tops for c in t["children"]))
                assert 0 < n < len(tops), gid
            else:
                ids = [byname[x.lower()] for x in names]  # KeyError: a name not in the sheet
                assert 0 < n < len(ids), gid
            out.setdefault(goal, {})[gid] = (n, ids)
    return out


def l3_id(name, p, inner, byname, l2):
    """One id per L3 name. A one-word name gets its L2 in the id (x_linked_lists_reversal, not x_reversal)."""
    k = name.strip().lower()
    if k not in byname:
        s = slug(name)
        byname[k] = inner.get(norm(name)) or p + (s if "_" in s else f"{slug(l2)}_{s}")
    return byname[k]


def old_leaves():
    out = {}

    def walk(ts):
        for t in ts:
            if "ref" in t:
                continue
            if t.get("children"):
                walk(t["children"])
            else:
                out[t["id"]] = t["name"]
    for p in (KG / "ext" / "courses").glob("*.json"):
        walk(json.loads(p.read_text(encoding="utf-8"))["topics"])
    return out


def old_requires():
    out = {}

    def walk(ts):
        for t in ts:
            if t.get("children"):
                walk(t["children"])
            elif "id" in t and t.get("requires"):
                out[t["id"]] = t["requires"]
    src = OUT / "backup_courses" if (OUT / "backup_courses").exists() else KG / "ext" / "courses"  # a rerun reads the old
    for p in src.glob("*.json"):
        walk(json.loads(p.read_text(encoding="utf-8"))["topics"])
    return out


def remap_covers(covers, m):
    acc = {}
    for c in covers:
        s = m.get(c["skill"], c["skill"])
        if s:
            acc[s] = round(acc.get(s, 0) + c["w"], 3)
    return [{"skill": s, "w": min(w, 1.0)} for s, w in sorted(acc.items(), key=lambda kv: -kv[1])][:4]


def apply(files, l3):
    old, grp = {k for k in old_leaves() if k not in l3}, groups(l3, files)  # a rerun finds no old leaves left
    old_req = old_requires()
    m = {}
    if GRAPH == "cs":
        m = json.loads((REPO / "pipeline" / "skillmap_map.json").read_text(encoding="utf-8"))
        m = {k: v for k, v in m.items() if not k.startswith("_")}
        missing = sorted(old - set(m))
        bad = sorted({v for v in m.values() if v and v not in l3})
        if missing or bad:
            sys.exit(f"skillmap_map.json: {len(missing)} old leaves unmapped {missing[:5]}, "
                     f"{len(bad)} targets not in the sheet {bad[:5]}")
        old |= set(m)
    # 1. courses ("areas" stays empty: ext_batches and ext_se read it as manifest areas, which an L1 does not have)
    cdir = KG / "ext" / "courses"
    to = defaultdict(list)  # new L3 -> the old leaves folded into it
    for o, t in m.items():
        if t:
            to[t].append(o)
    lifted, cut, adj = 0, 0, defaultdict(set)

    def reaches(a, b, seen=None):
        seen = seen if seen is not None else set()
        return a == b or any(n not in seen and not seen.add(n) and reaches(n, b, seen) for n in adj[a])
    for f in files.values():
        for t in f["topics"]:
            for c in t["children"]:
                if "id" in c:
                    rq = {m.get(r) if r in m else r for o in [c["id"]] + to[c["id"]] for r in old_req.get(o, [])} - {None, c["id"]}
                    keep = []
                    for r in sorted(rq):  # folding can close a loop (HTML semantics <-> DOM): first edge wins
                        if reaches(r, c["id"]):
                            cut += 1
                        else:
                            adj[c["id"]].add(r)
                            keep.append(r)
                    if keep:
                        c["requires"], lifted = keep, lifted + len(keep)
    if not (OUT / "backup_courses").exists():  # first run only: a rerun must not back up the new files over the old
        shutil.copytree(cdir, OUT / "backup_courses")
    for q in cdir.glob("*.json"):
        q.unlink()
    for cid, f in files.items():
        (cdir / f"{cid}.json").write_text(json.dumps(f, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    # 2. resources
    dropped = []
    for q in sorted((KG / "ext" / "resources").glob("*.json")):
        f = json.loads(q.read_text(encoding="utf-8"))
        keep = []
        for r in f["resources"]:
            r["covers"] = remap_covers(r["covers"], m)
            (keep if r["covers"] else dropped).append(r)
        f["resources"] = keep
        q.write_text(json.dumps(f, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    if dropped:  # a rerun drops nothing and must not empty the first run's list
        (OUT / "dropped_resources.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in dropped),
                                                 encoding="utf-8")
    # 3. goals: a sheet goal (SDE, AI, founder, design) is exactly its sheet's L3s (product lead, 2026-12-01: no CSE
    # skill the sheet does not name); other goals (quant, GATE) keep their internal edges and gain the sheet's extra L3s
    gpath = KG / "goals.json"
    goals = json.loads(gpath.read_text(encoding="utf-8")) if gpath.exists() else []
    names = {"goal_software_engineer": "Software engineer", "goal_ai_engineer": "AI engineer", "goal_founder": "Founder",
             "goal_designer": "Designer", "goal_quant": "Quant", "goal_gate_cs": "GATE CS"}
    for gid in {g for v in l3.values() for g in v["goals"]} - {g["id"] for g in goals}:
        goals.append({"id": gid, "name": names[gid], "skills": [], "review": {"status": "proposed", "tagged_by": "skill-map"}})
    for g in goals:
        old_w = defaultdict(float)
        for s in g["skills"]:
            if s["skill"] in old:
                t = m.get(s["skill"])
                if t:
                    old_w[t] = max(old_w[t], s["w"])
        kept = {s["skill"]: s["w"] for s in g["skills"] if s["skill"] not in old}
        sheet_goals = {g2 for _, g2 in SHEETS.get(GRAPH, {}).values()}
        if g["id"] in sheet_goals:
            kept = {s: w for s, w in kept.items() if g["id"] in l3.get(s, {}).get("goals", {})}
        else:
            for sid, w_old in old_w.items():
                if sid in l3:
                    kept[sid] = max(kept.get(sid, 0), w_old)
        for sid, v in l3.items():
            w0 = v["goals"].get(g["id"])
            if w0:
                kept[sid] = w0 if w0 <= OPTIONAL_W else max(kept.get(sid, 0), old_w.get(sid, 0), w0)
        gs = grp.get(g["id"], {})
        member = {sid: gid for gid, (n, ids) in gs.items() for sid in ids}
        g["skills"] = [{"skill": s, "w": w, **({"group": member[s]} if s in member else {})}
                       for s, w in sorted(kept.items(), key=lambda kv: (-kv[1], kv[0]))]
        if gs:
            g["groups"] = {gid: n for gid, (n, ids) in gs.items()}
    if goals:
        gpath.write_text(json.dumps(goals, indent=1) + "\n", encoding="utf-8")
    # 4. aliases and same_as: old ids follow the map; a group that collapses to one id disappears
    for name in ("skill_aliases.json", "skill_same.json"):
        p = KG / name
        if not p.exists():
            continue
        d, out = json.loads(p.read_text(encoding="utf-8")), {}
        for k, v in d.items():
            if k == "_review":
                out[k] = v
                continue
            if name == "skill_aliases.json":
                k2 = k if k not in old or m.get(k) == k else None  # a merged L3 is not called by the old skill's names
                if k2:
                    out[k2] = sorted(set(out.get(k2, [])) | set(v), key=str.lower)
            else:
                ids = [m.get(i, i) if i in old else i for i in [k] + v]
                ids = list(dict.fromkeys(i for i in ids if i))
                if len(ids) > 1:
                    out[ids[0]] = ids[1:]
        if name == "skill_aliases.json":  # dedupe case-insensitively, keep first spelling
            out = {k: (v if k == "_review" else list({a.lower(): a for a in reversed(v)}.values())[::-1]) for k, v in out.items()}
        p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{GRAPH}: {len(files)} L1, {sum(len(f['topics']) for f in files.values())} L2, {len(l3)} L3 "
          f"({sum(v['internal'] for v in l3.values())} internal refs); {len(old)} old ids remapped; "
          f"{lifted} requires lifted ({cut} cut to avoid cycles); {len(dropped)} resources lost every cover -> {OUT / 'dropped_resources.jsonl'}")


def main(argv):
    files, l3 = tree(read_sheets())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "l3.json").write_text(json.dumps(l3, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if "--tree" in argv:
        for cid, f in files.items():
            for t in f["topics"]:
                print(f"{cid} > {t['id']}")
                for c in t["children"]:
                    sid = c.get("id") or c["ref"]
                    print(f"    {sid}{' (ref)' if 'ref' in c else ''}: {l3[sid]['name']}")
    elif "--apply" in argv:
        apply(files, l3)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
