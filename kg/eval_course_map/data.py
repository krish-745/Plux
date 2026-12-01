"""Load the seed graph (read-only, plain JSON) for the course-mapping eval."""
import json, hashlib, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
# the seed folder: FUNDA_SEED, else seed_data at the repo root (this folder is kg/eval_course_map)
SEED = os.environ.get("FUNDA_SEED", os.path.join(HERE, "..", "..", "seed_data"))
ROOT = SEED + "/kg/"
POOL_GRAPHS = {"cs": ["cs", "common"], "me": ["me", "common"], "econ": ["econ", "common"]}

def load(g):
    r = lambda n: json.load(open(f"{ROOT}{g}/{n}.json", encoding="utf-8"))
    return r("kg_courses"), r("kg_topics"), r("kg_skills"), r("kg_edges")

def build(graphs=("cs", "me", "econ", "common")):
    skills, topics, courses, topic_course, skill_topics = {}, {}, {}, {}, collections.defaultdict(list)
    for g in graphs:
        c, t, s, e = load(g)
        for x in s: skills[x["id"]] = {**x, "graph": g}
        for x in t: topics[x["id"]] = {**x, "graph": g}
        for x in c:
            if x.get("course_type") in ("Core", "DE", "IDE"): courses[x["id"]] = {**x, "graph": g}
        for x in e:
            if x["type"] != "part_of": continue
            if x["src"] in topics and x["dst"] in courses: topic_course[x["src"]] = x["dst"]
            elif x["src"] in skills and x["dst"] in topics: skill_topics[x["src"]].append(x["dst"])
    course_topics = collections.defaultdict(list)
    for t, c in topic_course.items(): course_topics[c].append(t)
    topic_skills = collections.defaultdict(list)
    for s, ts in skill_topics.items():
        for t in ts: topic_skills[t].append(s)
    return dict(skills=skills, topics=topics, courses=courses, course_topics=course_topics, topic_skills=topic_skills,
                skill_topics=skill_topics)

def pick_courses(D, per_graph={"cs": 24, "me": 10, "econ": 10}, seed="funda-map-1"):
    """Courses with >=3 topics, each topic with >=2 skills. Sorted by hash so the pick is reproducible."""
    out = []
    for g, n in per_graph.items():
        ok = [c for c, v in D["courses"].items() if v["graph"] == g and len(D["course_topics"][c]) >= 3
              and all(len(D["topic_skills"][t]) >= 2 for t in D["course_topics"][c]) and len(D["course_topics"][c]) <= 8]
        ok.sort(key=lambda c: hashlib.sha256((seed + c).encode()).hexdigest())
        out += ok[:n]
    return out

def split_of(D, cs):
    """Alternate tune / report down each graph's hash order, so the halves are the same size."""
    out, n = {}, collections.Counter()
    for c in cs:
        g = D["courses"][c]["graph"]; out[c] = "tune" if n[g] % 2 == 0 else "report"; n[g] += 1
    return out

if __name__ == "__main__":
    D = build()
    cs = pick_courses(D)
    print(len(D["skills"]), "skills", len(D["topics"]), "topics", len(D["courses"]), "internal courses; picked", len(cs))
    sp = split_of(D, cs); n = collections.Counter((D["courses"][c]["graph"], sp[c]) for c in cs); print(dict(n))
    shared = sum(1 for s, ts in D["skill_topics"].items() if len(ts) > 1); print("skills with >1 parent topic:", shared)
    for c in cs[:3]:
        print(c, D["courses"][c]["name"], [(D["topics"][t]["name"], len(D["topic_skills"][t])) for t in D["course_topics"][c]])
