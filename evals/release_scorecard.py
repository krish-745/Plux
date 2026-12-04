"""T123 scorecard for an immutable packaged bank commit."""

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from evals import data_quality as dq
from evals import quality_samples as samples


V38 = "3cf6e9c01b7d7e34e9e15bb93f1c34ebdb8d57a8"
V38_AUDIT = "docs/data-completeness-report.md"
PYQ_CHECKS = {
    "exam_year": "PYQ source rows without exam year",
    "objective_with_stored_key": "Objective PYQs with an unverified stored key",
    "key_only": "PYQs with key-only structural failures",
    "missing_context": "PYQs flagged for missing context",
}
PRD = {
    "DQ-01": ("Validity", "100% schema-valid course, rule and minor rows"),
    "DQ-02": ("Integrity", "0 duplicate or unresolved references"),
    "DQ-03": ("Integrity", "0 prerequisite cycles"),
    "DQ-04": ("Consistency", "100% cross-source agreement or listed exceptions"),
    "DQ-05": ("Consistency", "100% term policy compliance or listed exceptions"),
    "DQ-06": ("Accuracy", "100% human verification of rule values"),
    "DQ-07": ("Accuracy", "Wilson lower bound ≥ 0.85 on skill-edge audit, plus frozen skill review"),
    "DQ-08": ("Accuracy", "Model vs human κ ≥ 0.6"),
    "DQ-09": ("Accuracy", "≥ 95% matching blind-solver keys on released items"),
    "DQ-10": ("Completeness", "≥ 95% complete core catalogue per programme; electives reported"),
    "DQ-11": ("Completeness", "Report goal units with ≥ 2 gradable release items"),
    "DQ-12": ("Completeness", "4/4 rule kinds sourced or marked not published"),
    "DQ-13": ("Currentness", "100% dated sources and current-semester catalogue"),
    "DQ-14": ("Traceability", "100% facts with source and page or row"),
    "DQ-15": ("Bank hygiene", "< 2% near duplicates and no released missing-figure items"),
    "DQ-16": ("Profiles", "All edge case, plannability, privacy and survey checks"),
}
# Receipts in the release's own tree. Fingerprints and inventories are recorded separately from repairs.
RECEIPTS = {
    "kg/gates/pyq_repairs_v38.json": ("Historical PYQ repairs", None),
    "kg/gates/pyq_archive_exam_dates.json": ("Source-backed exam dates", None),
    "kg/gates/pyq_repairs_t123.json": ("T123 PYQ repairs first shipped in v43", None),
    "kg/gates/t123_exam_years.json": ("T123 exam-year queue review", "items"),
    "kg/gates/t123_key_only.json": ("T123 key-only queue review", "items"),
    "kg/gates/t123_objective_keys.json": ("T123 objective-key queue review", "items"),
    "kg/gates/t123_missing_context.json": ("T123 missing-context queue review", "items"),
    "kg/gates/g4_receipts.json": ("Generated practice, including quick-check supply, G4 fingerprints", None),
    "kg/gates/g3_serving_quarantine.json": ("Disputed-key quarantine", "ids"),
    "kg/gates/served_completeness_quarantine.json": ("Served-item completeness quarantine", "groups"),
    "kg/gates/served_missing_receipt_inventory.json": ("Served items awaiting receipts, by group", "groups"),
    "kg/gates/served_key_checks.json": ("Served key rechecks", "checks"),
    "bank/receipts/t123_repairs.jsonl": ("Follow-up T123 row-level repair receipts", None),
}
FOLLOWUP_RECEIPTS = "bank/receipts/t123_repairs.jsonl"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=dq.ROOT, text=True).strip()


def read_release(commit):
    paths = git("ls-tree", "-r", "--name-only", commit, "seed_data/kg", "kg", "bank/out", "bank/receipts",
                "bank/mocks", "bank/scripts").splitlines()
    releases = {int(match[1]): path for path in paths if (match := re.fullmatch(r"kg/releases/bank_v(\d+)\.json", path))}
    if not releases:
        raise ValueError("The release ref has no packaged bank manifest")
    manifest = releases[max(releases)]
    needed = [path for path in paths if path in RECEIPTS or path in {manifest, "kg/release.py"} or re.fullmatch(
        r"seed_data/kg/[^/]+/[^/]+\.json|bank/out/[^/]+\.jsonl|kg/[^/]+/keys(?:_disputed)?\.json|"
        r"kg/gates/[^/]+\.(?:py|json)|kg/[^/]+/[^/]+/(?:courses/[^/]+\.json|out/graph\.json)|"
        # v55+: release.py hashes the Studio assessment files too (STUDIO_ASSESSMENTS)
        r"bank/mocks/(?:blueprints/goal_designer\.json|build\.py)|"
        r"bank/scripts/(?:design_ranges/(?:check\.py|schema\.json|tasks\.json)|flows/first_version/(?:harness\.py|schema\.json)|"
        r"flows/first_version_briefs\.json|framing_cases/(?:check\.py|cases_[^/]+\.json))", path
    )]
    with TemporaryDirectory(prefix="t123-release-") as temp:
        root = Path(temp)
        archive = root / "release.tar"
        git("archive", "--format=tar", "-o", str(archive), commit, "--", *needed)
        with tarfile.open(archive) as tar:
            for path in needed:
                entry = tar.getmember(path)
                if not entry.isfile():
                    raise ValueError(f"Expected a regular release file at {path}")
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(entry) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
        package = root / "evals"
        package.mkdir()
        (package / "__init__.py").touch()
        for module in (__file__, dq.__file__, samples.__file__):
            shutil.copy(module, package)
        # A fresh interpreter loads release.py and its policy from this release, not the integration base.
        result = subprocess.check_output(
            [sys.executable, "-E", "-s", "-m", "evals.release_scorecard", commit, manifest], cwd=root, text=True
        )
    return json.loads(result)


def pyq_counts(seed, judged, quarantined):
    pyqs = {row["id"]: row for graph in seed.values() for row in graph["kg_questions"]
            if row["source"] == "pyq" and row["kind"] == "question"}
    sources = [row for graph in seed.values() for row in graph["kg_question_sources"] if row["question_id"] in pyqs]
    ids = dq.pyq_evidence(seed, judged)["pyq_review_ids"]
    denominator = len(pyqs)
    objective = sum(row["format"] in dq.release.OBJECTIVE for row in pyqs.values())
    missing_year = [row["question_id"] for row in sources if not row.get("year")]
    populations = {"exam_year": (missing_year, len(sources)),
                   "objective_with_stored_key": (ids.get("objective_with_stored_key", []), objective),
                   "key_only": (ids.get("key_only", []), denominator),
                   "missing_context": (ids.get("missing_context", []), denominator)}
    return {key: {"count": len(items), "population": total,
                  "outside_quarantine": sum(item not in quarantined for item in items)}
            for key, (items, total) in populations.items()}


def receipt_inventory():
    entries = []
    for path, (purpose, key) in RECEIPTS.items():
        file = dq.ROOT / path
        if not file.is_file():
            continue
        if file.suffix == ".jsonl":
            rows = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
            if not rows or any(not isinstance(row, dict) or not row for row in rows):
                raise ValueError(f"Empty or invalid repair receipt at {path}")
        else:
            rows = dq.read_json(file)
            rows = rows[key] if key else rows
        entry = dict(path=path, purpose=purpose, records=len(rows), sha256=digest(file))
        if key == "groups":
            entry["unique_items"] = len({item for group in rows for item in group["ids"]})
        entries.append(entry)
    return entries


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _posix_relative_paths():
    """kg/release.py (v55+) hashes str(path.relative_to(ROOT)), so Windows backslashes change the hash.
    Releases are cut with "/" paths; match them here until stream 4 uses as_posix() (T196 note)."""
    if os.sep == "/":
        return
    original = pathlib.WindowsPath.relative_to
    pathlib.WindowsPath.relative_to = lambda self, *a, **k: pathlib.PurePosixPath(original(self, *a, **k).as_posix())


def measure(commit, manifest_path):
    _posix_relative_paths()
    seed = dq.load_seed()
    judged = dq.judge_bank()
    evidence = dq.collect(seed, judged, include_human_audit=False)
    bank = evidence["bank"]
    if not bank["release_sha_matches"]:
        raise ValueError("Packaged seed does not match the bank manifest SHA")
    quarantined = getattr(dq.release, "serving_quarantine", lambda: set())()
    graphs = {programme: dq.read_json(dq.ROOT / "kg" / path / "out" / "graph.json")
              for programme, path in dq.PROGRAMMES.items()}
    return dict(
        commit=commit, version=bank["release"], bank_sha=bank["sha"],
        manifest_path=manifest_path, manifest_sha=digest(dq.ROOT / manifest_path),
        queues=pyq_counts(seed, judged, quarantined),
        checks=dq.checks(evidence), receipts=receipt_inventory(),
        edge_sample=samples.edge_sample(graphs, commit), tag_sample=samples.tag_sample(graphs, seed, quarantined, commit),
        counts=dict(items=sum(bank["questions_by_source"].values()), machine_checked=sum(bank["machine_checked_by_source"].values()),
                    quarantined=len(quarantined), integrity=evidence["integrity"], provenance=evidence["provenance"],
                    catalogue={key: value["by_type"] for key, value in evidence["programme_coverage"].items()},
                    skill_prerequisite_nodes_unresolved={key: value["skill_prerequisite_nodes_unresolved"]
                                                         for key, value in evidence["programme_coverage"].items()},
                    goals={key: {k: value[k] for k in ("units", "at_least_two", "at_least_three")}
                           for key, value in bank["by_goal"].items()},
                    g3=bank["g3"], g4_keys=evidence["generated_keys"]["recorded_code_keys"],
                    g4_mismatches=len(evidence["generated_keys"]["mismatch_ids"]),
                    note_locator_anomalies=len(evidence["note_citations"]["anomalous_note_ids"]),
                    machine_checked_figures=bank["figure_items_machine_checked"], figures=bank["figure_items"]),
    )


def ratio(passed, total):
    return f"{passed:,}/{total:,} ({passed / total:.1%})" if total else "—"


def measured_rates(counts):
    integrity = counts["integrity"]
    bad_codes = integrity["duplicate_course_codes"]
    unresolved = integrity["unresolved_slots"]
    endpoints = integrity["unresolved_edge_endpoints"]
    provenance = counts["provenance"]
    g3 = counts["g3"]
    yes = g3.get("pass", 0)
    goal_rates = [f"{goal.removeprefix('goal_')} {ratio(row['at_least_two'], row['units'])}"
                  for goal, row in sorted(counts["goals"].items())]
    courses = []
    for programme, groups in sorted(counts["catalogue"].items()):
        for kind, group in sorted(groups.items()):
            courses.append(f"{programme} {kind} {ratio(group.get('all_fields', 0), group['courses'])}")
    return {
        "DQ-02": f"{bad_codes} duplicate codes, {integrity['duplicate_slots']} duplicate slots, "
                 f"{unresolved} unresolved slots, {endpoints} dangling edges",
        "DQ-03": f"{sum(counts['skill_prerequisite_nodes_unresolved'].values())} unresolved skill DAG nodes",
        "DQ-09": f"G3 verdicts {ratio(yes, sum(g3.values()))}, release coverage proxy {ratio(yes, counts['items'])}",
        "DQ-10": " · ".join(courses), "DQ-11": " · ".join(goal_rates),
        "DQ-13": ratio(provenance["documents_with_as_of"], provenance["documents"]),
        "DQ-14": f"document joins {ratio(provenance['notes_with_document'] + provenance['question_sources_with_document'], provenance['note_rows'] + provenance['question_source_rows'])}, "
                 f"{counts['note_locator_anomalies']} note locator anomalies",
        "DQ-15": f"{counts['machine_checked_figures']}/{counts['figures']} figure-flagged items machine-checked",
    }


def build_scorecard(ref, current, baseline, human):
    rates = measured_rates(current["counts"])
    gates = {key: {**current["checks"][key], "v38": baseline["checks"][key]["status"], "owner": dq.OWNERS[key],
                   "dimension": dimension, "bar": bar, "measurement": rates.get(key)}
             for key, (dimension, bar) in PRD.items()}
    issues = [dict(owner=row["owner"], check=key, detail=row["detail"])
              for key, row in gates.items() if row["status"] != "PASS"]
    for gate, strata in human.items():
        if any(row["status"] != "PASS" for row in strata.values()):
            issues.append(dict(owner="product lead", check=gate, detail="Complete and record independent human review."))
    if not any(row["path"] == FOLLOWUP_RECEIPTS for row in current["receipts"]):
        issues.append(dict(owner="tech-1", check="T123 receipts", detail=f"Follow-up ledger `{FOLLOWUP_RECEIPTS}` is absent on this release."))
    if any(row["count"] or not row["population"] for row in current["queues"].values()):
        issues.append(dict(owner="tech-1", check="T123 queues", detail="Open PYQ queues still need source-backed repairs and receipts. "
                           "Queue counts include quarantined items and track the packaged inventory."))
    if gates["DQ-16"]["status"] != "PASS":
        issues.append(dict(owner="tech-pm / product lead", check="DQ-16", detail="The synthetic profile Croissant-RAI manifest "
                           "and runtime assessment remain pending."))
    ready = all(row["status"] == "PASS" for row in gates.values()) and all(
        row["status"] == "PASS" for strata in human.values() for row in strata.values()
    ) and not issues
    return dict(
        release_ref=ref, release_commit=current["commit"], release=current["version"], bank_sha=current["bank_sha"],
        release_manifest=current["manifest_path"], release_ready=ready, checks=gates, counts=current["counts"],
        comparison={"v38_commit": V38, "v38_audit": V38_AUDIT, "v38_bank_sha": baseline["bank_sha"],
                    "v38_queues": baseline["queues"], "current_queues": current["queues"]},
        receipts=current["receipts"], human_sample={"seed": samples.SEED, "gates": human}, known_issues=issues,
        limits=["Item difficulty and discrimination require real response evidence.",
                "Privacy assessment of synthetic profiles belongs in DQ-16."],
        changelog=["v38: source-backed exam years and four historical PYQ repairs.",
                   "v43: 31 T123 repairs and expanded quick-check supply.",
                   "v47: served-item completeness quarantine and missing-receipt inventory.",
                   "v49: served-key rechecks and additional goal practice.",
                   "v51: expanded mock-band supply."] + (
                       [f"{current['version']}: follow-up T123 repair ledger included."]
                       if any(row["path"] == FOLLOWUP_RECEIPTS for row in current["receipts"]) else []),
    )


def croissant(scorecard, current):
    path = current["manifest_path"]
    return {
        "@context": {"@vocab": "https://schema.org/", "sc": "https://schema.org/",
                     "cr": "http://mlcommons.org/croissant/", "dq": "urn:funda:data-quality:",
                     "sha256": "cr:sha256", "conformsTo": {"@id": "http://purl.org/dc/terms/conformsTo", "@type": "@id"}},
        "@id": f"urn:funda:bank:{current['bank_sha']}", "@type": "sc:Dataset",
        "name": "Funda packaged practice bank", "version": current["version"],
        "description": "Versioned bank release metadata and data quality evidence. Paths resolve in the pinned Git tree.",
        "conformsTo": "http://mlcommons.org/croissant/1.0",
        "distribution": [{"@id": "bank-manifest", "@type": "cr:FileObject", "name": Path(path).name,
                          "contentUrl": path, "encodingFormat": "application/json", "sha256": current["manifest_sha"]}],
        "dq:scorecard": {"@type": "@json", "@value": scorecard},
    }


def render(card):
    gates = card["checks"]
    statuses = Counter(row["status"] for row in gates.values())
    status = "PASS" if card["release_ready"] else "INCOMPLETE"
    comp = card["comparison"]
    lines = ["# Data quality scorecard", "", f"**{card['release']} · {status}**", "",
             f"- Release `{card['release_ref']}` at `{card['release_commit']}`",
             f"- Bank SHA `{card['bank_sha']}`",
             "- PRD §6.10 gates · " + ", ".join(f"{statuses[s]} {s}" for s in ("PASS", "FAIL", "PARTIAL", "BLOCKED")),
             "", f"Historical audit `{comp['v38_commit']}:{comp['v38_audit']}`.",
             "", "## PYQ queues", "", "| Check | v38 count / population | Current count / population | Current outside quarantine |",
             "| --- | ---: | ---: | ---: |"]
    for key, label in PYQ_CHECKS.items():
        old, new = comp["v38_queues"][key], comp["current_queues"][key]
        lines.append(f"| {label} | {ratio(old['count'], old['population'])} | {ratio(new['count'], new['population'])} | {new['outside_quarantine']:,} |")
    lines.extend(["", "## PRD §6.10 checks", "", "| Check | Dimension | Bar | v38 | Current | Measured evidence |",
                  "| --- | --- | --- | --- | --- | --- |"])
    for key, row in gates.items():
        lines.append(f"| {key} | {row['dimension']} | {row['bar']} | {row['v38']} | {row['status']} | {row['measurement'] or '—'} |")
    lines.extend(["", "## Human sample", "", "| Gate | Stratum | Sample / target | Assessed | Sensible / bar | Wilson 95% | Paired | κ | Status |",
                  "| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |"])
    for gate, strata in card["human_sample"]["gates"].items():
        for key, row in strata.items():
            interval = "–".join(f"{bound:.1%}" for bound in row["wilson95"]) if row["wilson95"] else "—"
            kappa = f"{row['kappa']:.3f}" if row["kappa"] is not None else "—"
            detail = f": {row['detail']}" if row["status"] == "BLOCKED" else ""
            lines.append(f"| {gate} | {key} | {row['sampled']}/{row['target']} | {row['assessed']} | "
                         f"{row['sensible']}/{row['bar']} | {interval} | {row['paired']} | {kappa} | {row['status']}{detail} |")
    lines.extend(["", "Review sheets `g_edge_labels.csv` and `g_tag_labels.csv` are bound to the release commit.",
                  "", "## Known issues", ""])
    lines.extend(f"- **{row['check']} · {row['owner']}** — {row['detail']}" for row in card["known_issues"])
    lines.extend(["", "## Limits", "", *(f"- {limit}" for limit in card["limits"]), "", "## Changelog", ""])
    lines.extend(f"- {item}" for item in card["changelog"])
    lines.extend(["", "## DATA receipts", "", "Paths refer to the pinned release tree.", ""])
    for row in card["receipts"]:
        items = f" covering {row['unique_items']:,} items" if "unique_items" in row else ""
        lines.append(f"- {row['purpose']} ({row['records']:,} records{items}) · `{card['release_commit'][:8]}:{row['path']}`")
    return "\n".join(lines) + "\n"


def run(ref, out_dir, scorecard_out=None, md=None):
    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    baseline = read_release(V38)
    current = baseline if commit == V38 else read_release(commit)
    out_dir.mkdir(parents=True, exist_ok=True)
    edge = samples.read_or_create_sheet(out_dir / "g_edge_labels.csv", current["edge_sample"], samples.EDGE_FIELDS)
    tag = samples.read_or_create_sheet(out_dir / "g_tag_labels.csv", current["tag_sample"], samples.TAG_FIELDS)
    human = {
        "G-EDGE": {p: samples.tally([row for row in edge if row["programme"] == p], 50, 45)
                   for p in sorted(dq.PROGRAMMES)},
        "G-TAG": {"All programmes": samples.tally(tag, 20, 18)},
    }
    card = build_scorecard(ref, current, baseline, human)
    json_path = scorecard_out or out_dir / "manifest.jsonld"
    md_path = md or out_dir / "scorecard.md"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(croissant(card, current), indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(render(card), encoding="utf-8")
    print(f"{card['release']} · {'PASS' if card['release_ready'] else 'INCOMPLETE'}")
    return 0 if card["release_ready"] else 1


if __name__ == "__main__":
    print(json.dumps(measure(*sys.argv[1:]), sort_keys=True))
