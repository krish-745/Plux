"""External courses and files (D016): kg/<graph>/*/resources/*.json and kg/<graph>/ext/sources.json.

A resources file holds one external course (an MIT course, a book, a repo) and its files:
  {"course": {"id": "x_...", "name", "url", "licence"},
   "resources": [{"id": "r_...", "title", "role", "ord", "url", "licence", "from_source": "src_..." | null,
                  "covers": [{"skill", "w"}], "review": {"status", ...}, optional "solution_sha256", optional "duration_s" (a video's seconds)}]}
Files we hold point at ext/sources.json through from_source (same shape as sources.json); links and videos have none.
Held rows also carry ZIP member provenance and licence metadata from pipeline/ext_apply.py. The sha256 identifies
the member's raw bytes; status is ship, ship_nc, link, or verify when archive or licence evidence is incomplete.
New skills live in course-shaped area files (ext/courses/area_*.json, "origin": "external"), read by build() as usual.
pipeline/link.py owns */notes and */questions and deletes what it did not write, so external data never uses them.
"""
import json
import re
from urllib.parse import urlsplit

ID = re.compile(r"^[a-z0-9_]+$")
ROLES = {"teach", "practice", "video", "discussion", "platform"}
STATUSES = {"proposed", "approved"}
MAX_COVERS = 4


def load_resources(root):
    """Load external rows and apply any graph-specific resource rights decisions."""
    rfiles = {p.relative_to(root).as_posix(): json.loads(p.read_text(encoding="utf-8"))
              for p in sorted(root.glob("*/resources/*.json"))}
    policy = root / "ext" / "resource_rights.json"
    rights = json.loads(policy.read_text(encoding="utf-8")) if policy.exists() else {}
    remaining = set(rights)
    loaded = {}
    for path, data in rfiles.items():
        resources = []
        for resource in data["resources"]:
            rid = resource["id"]
            if rid not in rights:
                if resource.get("licence") == "proprietary":
                    raise ValueError(f"{policy}: missing resource rights decision for {rid}")
                resources.append(resource)
                continue
            decision = rights[rid]
            if (rid not in remaining or resource.get("url") != decision["source_url"]
                    or resource.get("licence") != "proprietary" or resource.get("from_source") is not None):
                raise ValueError(f"{policy}: resource rights decision no longer matches {rid}")
            remaining.remove(rid)
            disposition = decision["disposition"]
            if disposition in {"conditional", "unverified"}:
                continue
            if disposition not in {"eligible", "link_only"}:
                raise ValueError(f"{policy}: invalid resource rights disposition for {rid}")
            url = decision.get("url", resource["url"])
            target = urlsplit(url)
            if target.scheme != "https" or not target.hostname or target.username is not None:
                raise ValueError(f"{policy}: invalid external URL for {rid}")
            reference = {**resource, "url": url, "reference_only": True,
                         "licence": decision["content_licence"] if disposition == "eligible" else "link_only"}
            if disposition == "link_only":
                reference["role"] = "platform"
            if decision.get("homepage"):
                reference["title"] += " (publisher homepage)"
            resources.append(reference)
        if resources or not data["resources"]:
            loaded[path] = {**data, "resources": resources}
    if remaining:
        raise ValueError(f"{policy}: unknown resource IDs: {', '.join(sorted(remaining))}")
    return loaded


def ext_sources(root):
    p = root / "ext" / "sources.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def check_resources(rfiles, leaf_ids, source_ids, handles):
    """Every rule for external courses and files. Returns a list of problems."""
    from build import check_weights
    errors, seen, courses = [], set(), set()
    for path, f in rfiles.items():
        c = f.get("course") or {}
        if not ID.match(c.get("id", "")) or not c.get("name"):
            errors.append(f"{path}: course needs a snake_case id and a name")
        if c.get("id") in courses:
            errors.append(f"{path}: course {c.get('id')} defined twice")
        courses.add(c.get("id"))
        for r in f.get("resources", []):
            where = f"{path}: {r.get('id')}"
            if not ID.match(r.get("id", "")):
                errors.append(f"{where}: id must be lowercase snake_case")
            if r.get("id") in seen:
                errors.append(f"{where}: duplicate id")
            seen.add(r.get("id"))
            if r.get("role") not in ROLES:
                errors.append(f"{where}: role must be one of {sorted(ROLES)}")
            if not r.get("title"):
                errors.append(f"{where}: title is missing")
            if r.get("from_source") is not None and r["from_source"] not in source_ids:
                errors.append(f"{where}: unknown from_source '{r['from_source']}'")
            if r.get("from_source") is None and not r.get("url"):
                errors.append(f"{where}: a file we do not hold needs a url")
            if "nc" in r and not isinstance(r["nc"], bool):
                errors.append(f"{where}: nc must be a boolean")
            if r.get("nc") and "attribution" in r and not all(
                    isinstance(r.get(field), str) and r[field].strip() for field in ("url", "licence", "attribution")):
                errors.append(f"{where}: noncommercial resources need a source URL, licence and attribution")
            d = r.get("duration_s")
            if d is not None and (not isinstance(d, int) or isinstance(d, bool) or d <= 0 or r.get("role") != "video"):
                errors.append(f"{where}: duration_s must be a positive whole number of seconds, on a video")
            covers = r.get("covers") or []
            if not covers or len(covers) > MAX_COVERS:
                errors.append(f"{where}: covers must list 1 to {MAX_COVERS} skills")
            for cv in covers:
                if cv.get("skill") not in leaf_ids:
                    errors.append(f"{where}: '{cv.get('skill')}' is not a leaf skill")
            errors += check_weights(where, covers, False)
            rv = r.get("review") or {}
            if rv.get("status") not in STATUSES:
                errors.append(f"{where}: review.status must be proposed or approved")
            if rv.get("status") == "approved" and rv.get("by") not in handles:
                errors.append(f"{where}: approved items need review.by set to a handle from team.yaml")
    return errors
