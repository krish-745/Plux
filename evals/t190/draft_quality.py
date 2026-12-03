"""Deterministic format, key, duplicate and manifest checks for T190 scale MCQs."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from kg import release

from .export_drafts import EXPECTED_COUNT, SEED, SOURCE

_CASE_LABEL = re.compile(
    r"^(?:case|variant|trial|scenario)\s+(?:\d+|[a-z])(?:\s*\([^)]*\))?\s*[:.\-]\s*",
    re.IGNORECASE,
)
_PLACEHOLDER = re.compile(
    r"\b(?:alternative|option|candidate|distractor|determinant/value)\s*\d+\b|"
    r"none of the listed calculations|incorrectly rounded",
    re.IGNORECASE,
)
_QUESTION_ID = re.compile(r"g_[a-z0-9_]+")
_SKILL_ID = re.compile(r"[a-z][a-z0-9_]*")
_CURRICULUM_PATH = re.compile(r"kg/(?:[a-z0-9_-]+/)+courses/[A-Z0-9]+\.json")
_SKILL_PATH = re.compile(r"seed_data/kg/([a-z0-9_]+)/kg_skills\.json#([a-z0-9_]+)")
_PATH_LOCATOR = re.compile(r"[\w/.-]+#[\w]+")
_WORDS = re.compile(r"[\w]+")
_ANCHOR = re.compile(r"(?<![\w])(?:[nq]_|note_)[a-z0-9_]+(?![\w])")
_SHA = re.compile(r"[a-f0-9]{64}")
_RESOURCE_PATH = re.compile(r"kg/[a-z0-9_-]+/ext/resources/[a-z0-9_]+\.json")
_RESOURCE_ID = re.compile(r"r_[a-z0-9_]+")
_SOURCE_SHA = "2632f71abc82c38247e313c4b5b79a540306e4bddfd8b5ad2631650775592d09"


def text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def clean(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).split())


def normalize_stem(value: str) -> str:
    # Retain the legacy checker's case folding and preserve operators and numbers.
    return _CASE_LABEL.sub("", clean(value)).casefold().rstrip("?.!").rstrip()


def token_key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def identity(row: object) -> tuple[str | None, dict | None]:
    if not isinstance(row, dict):
        return None, None
    graph, draft = row.get("graph"), row.get("draft")
    return (graph if text(graph) else None, draft if isinstance(draft, dict) else None)


def read_drafts(payload: bytes) -> list[object]:
    rows = []
    if not payload:
        return rows
    for line in payload.removesuffix(b"\n").split(b"\n"):
        try:
            row = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_keys)
            # Also reject lone surrogates expressed via JSON escapes.
            encode(row).encode("utf-8")
            rows.append(row)
        except (UnicodeError, ValueError, RecursionError):
            rows.append(None)
    return rows


def _unique_keys(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def load_bank(repo: Path) -> tuple[list[tuple[str, str, str, str]], str]:
    # The v37 JSON is an index/receipt. Verify the canonical seed package hash
    # before computing in-memory fingerprints of its compiled question rows.
    path = repo / "kg" / "releases" / "bank_v37.json"
    manifest = json.loads(path.read_bytes())
    if manifest["version"] != "bank v37":
        raise ValueError("expected the v37 release manifest")
    seed = repo / "seed_data" / "kg"
    graphs = sorted(path.name for path in seed.iterdir() if path.is_dir())
    bank_sha = release.bank_sha(graphs, seed)
    if bank_sha != manifest["bank_sha"]:
        raise ValueError("v37 seed package hash mismatch")
    records = []
    for graph in graphs:
        rows = release.read(graph, "kg_questions", seed)
        for row in rows:
            if row["kind"] != "question":
                continue
            qid, stem = row["id"], row["question_text"]
            if not text(qid) or (stem is not None and not isinstance(stem, str)):
                raise ValueError("invalid v37 record")
            records.append((graph, qid, token_key(stem) if text(stem) else "",
                            token_key(normalize_stem(stem)) if text(stem) else ""))
    expected = {graph: sum(group["items"] for group in groups)
                for graph, groups in manifest["counts"].items()}
    if (dict(Counter(record[0] for record in records)) != expected
            or len({(graph, qid) for graph, qid, _, _ in records}) != len(records)
            or {qid for _, qid, _, _ in records} != set(manifest["bands"])):
        raise ValueError("v37 record membership mismatch")
    return records, bank_sha


def skill_tags(value: object) -> set[str]:
    if not isinstance(value, list) or not value:
        return set()
    weights = {}
    for tag in value:
        if not isinstance(tag, dict):
            return set()
        skill, weight = tag.get("skill"), tag.get("w")
        if (not text(skill) or not _SKILL_ID.fullmatch(skill) or skill in weights
                or type(weight) not in (int, float) or not 0 < weight <= 1):
            return set()
        weights[skill] = weight
    return set(weights) if math.isclose(sum(weights.values()), 1.0) else set()


def _evidence_locator(evidence: object) -> str | None:
    if not isinstance(evidence, dict):
        return None
    kind = evidence.get("kind")
    if kind == "reference":
        url = evidence.get("url")
        if text(url) and urlsplit(url).scheme in ("http", "https") and urlsplit(url).netloc:
            return url
    if kind in ("note", "past_question"):
        item_id, path, sha = evidence.get("id"), evidence.get("path"), evidence.get("sha256")
        documented = (text(sha) and _SHA.fullmatch(sha)) or (
            kind == "note" and "sha256" not in evidence and text(evidence.get("section"))
        )
        if (text(item_id) and _ANCHOR.fullmatch(item_id) and text(path)
                and path.startswith("seed_data/kg/") and documented):
            return item_id
    if kind == "resource":
        item_id, path = evidence.get("id"), evidence.get("path")
        if (text(item_id) and _RESOURCE_ID.fullmatch(item_id) and text(path)
                and _RESOURCE_PATH.fullmatch(path) and text(evidence.get("section"))):
            return f"{path}#{item_id}"
    return None


def source_check(draft: dict, sources: dict, skills: set[str], graph: str) -> tuple[str | None, dict]:
    provenance = draft.get("provenance")
    if not isinstance(provenance, dict) or not text(provenance.get("reference")):
        return "source_locator_missing", {}
    if (provenance.get("kind") not in ("original", "original_eval_only")
            or provenance.get("quote", False) is not False):
        return "source_provenance_invalid", {}
    ref = provenance["reference"]
    explicit = [provenance[key] for key in ("anchor", "skill") if key in provenance]
    if any(not text(value) or value not in skills for value in explicit) or not skills:
        return "source_locator_unresolved", {}
    linked = {}
    ref_words = set(_WORDS.findall(ref))
    ref_paths = set(_PATH_LOCATOR.findall(ref))
    ref_ids = set(_ANCHOR.findall(ref))
    skill_paths = set(_SKILL_PATH.findall(ref))
    for skill in sorted(skills):
        row = sources.get(skill)
        if not isinstance(row, dict) or not isinstance(row.get("curriculum"), dict):
            continue
        path, topic = row["curriculum"].get("path"), row["curriculum"].get("topic")
        evidence = row.get("evidence")
        if not text(path) or not _CURRICULUM_PATH.fullmatch(path) or not text(topic):
            continue
        if not isinstance(evidence, list) or not evidence:
            continue
        locators = [_evidence_locator(entry) for entry in evidence]
        if any(locator is None for locator in locators):
            continue
        curriculum_locator = f"{path}#{skill}"
        evidence_hits = sorted(set(locators) & (ref_ids | ref_paths))
        evidence_hits.extend(locator for locator in locators if locator.startswith("http") and locator in ref)
        matched_by = None
        if evidence_hits:
            matched_by = "manifest_evidence"
        elif curriculum_locator in ref_paths:
            matched_by = "curriculum_locator"
        elif (graph, skill) in skill_paths:
            matched_by = "skill_alias"
        elif skill in explicit or (not ref_paths and Path(path).stem in ref_words):
            matched_by = "curriculum_skill" if skill in explicit else "curriculum_course"
        if matched_by:
            linked[skill] = {"curriculum": curriculum_locator, "matched_by": matched_by,
                             "matched_evidence": evidence_hits}
    return (None if set(linked) == skills else "source_locator_unresolved"), linked


def _shape(draft: dict, graph: str | None, skills: set[str]) -> set[str]:
    reasons = set()
    if graph not in ("cs", "common") or not text(draft.get("id")) or not _QUESTION_ID.fullmatch(draft["id"]):
        reasons.add("invalid_identity")
    if draft.get("format") != "mcq" or not text(draft.get("question_text")):
        reasons.add("invalid_question_schema")
    if not text(draft.get("solution")) or not text(draft.get("reasoning_form")):
        reasons.add("missing_solution_or_reasoning_form")
    if not skills:
        reasons.add("invalid_skill_tags")
    if draft.get("needs_figure") is not False:
        reasons.add("needs_figure_or_missing_flag")
    options = draft.get("options")
    if not isinstance(options, list) or len(options) != 4 or not all(map(text, options)):
        reasons.add("invalid_options")
    else:
        if len({clean(option).casefold() for option in options}) != 4:
            reasons.add("ambiguous_options")
        if any(_PLACEHOLDER.search(option) for option in options):
            reasons.add("placeholder_options")
    if draft.get("answer") not in ("A", "B", "C", "D"):
        reasons.add("invalid_key")
    elif reasons & {"invalid_options", "ambiguous_options"}:
        reasons.add("key_not_unique")
    if "invalid_identity" not in reasons and "invalid_question_schema" not in reasons:
        gates = release.g1({**draft, "kind": "question"}, draft)
        reasons.update(f"g1_{gate}" for gate in gates if gate in ("needs_figure", "answer_in_text"))
    return reasons


def check_drafts(
    rows: list[object], bank: list[tuple[str, str, str, str]], sources: dict
) -> list[dict]:
    bank_exact, bank_norm, bank_ids = defaultdict(list), defaultdict(list), defaultdict(list)
    for graph, qid, exact, normalized in bank:
        match = f"{graph}/{qid}"
        bank_ids[qid].append(match)
        if exact:
            bank_exact[exact].append(match)
            bank_norm[normalized].append(match)
    draft_exact, draft_norm, draft_ids = defaultdict(list), defaultdict(list), defaultdict(list)
    identities = [identity(row) for row in rows]
    for line, (_, draft) in enumerate(identities, 1):
        if draft is None:
            continue
        if text(draft.get("id")):
            draft_ids[draft["id"]].append(line)
        if text(draft.get("question_text")):
            stem = draft["question_text"]
            draft_exact[stem].append(line)
            draft_norm[normalize_stem(stem)].append(line)
    results = []
    for line, (graph, draft) in enumerate(identities, 1):
        qid = draft.get("id") if draft and text(draft.get("id")) else None
        result = {"line": line, "graph": graph, "draft_id": qid}
        if draft is None:
            results.append({**result, "verdict": "drop", "reasons": ["unreadable_draft"]})
            continue
        skills = skill_tags(draft.get("tests"))
        issues = _shape(draft, graph, skills)
        source_issue, links = source_check(draft, sources, skills, graph)
        if source_issue:
            issues.add(source_issue)
        provenance = draft.get("provenance")
        if isinstance(provenance, dict) and (
            provenance.get("locator_audit_pending") is True
            or provenance.get("locator_audit") == "pending"
            or provenance.get("locator_audit_status") == "pending"
        ):
            issues.add("locator_audit_pending")
        dupe = {}
        if qid in bank_ids:
            dupe["v37_duplicate_id"] = sorted(bank_ids[qid])
        if len(draft_ids[qid]) > 1:
            dupe["draft_duplicate_id"] = [item for item in draft_ids[qid] if item != line]
        stem = draft.get("question_text")
        if text(stem):
            normalized = normalize_stem(stem)
            exact_v37 = set(bank_exact[token_key(stem)])
            near_v37 = set(bank_norm[token_key(normalized)]) - exact_v37
            exact_drafts = set(draft_exact[stem]) - {line}
            near_drafts = set(draft_norm[normalized]) - exact_drafts - {line}
            for key, matches in (
                ("v37_exact_duplicate", exact_v37), ("v37_normalized_duplicate", near_v37),
                ("draft_exact_duplicate", exact_drafts), ("draft_normalized_duplicate", near_drafts),
            ):
                if matches:
                    dupe[key] = sorted(matches)
        reasons = sorted(issues | dupe.keys())
        verdict = "drop" if dupe else "fix" if reasons else "pass"
        results.append({**result, "verdict": verdict, "reasons": reasons,
                        "duplicates": dupe, "sources": links})
    return results


def encode(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False)


def run(inputs: Path, out: Path, repo: Path) -> dict:
    """Check every draft line; raise ValueError if the inputs cannot be trusted."""
    try:
        raw = (inputs / "drafts.jsonl").read_bytes()
        rows = read_drafts(raw)
        if len(rows) != EXPECTED_COUNT:
            raise ValueError(f"expected {EXPECTED_COUNT} draft records, found {len(rows)}")
        manifest = (inputs / "sources.json").read_bytes()
        if hashlib.sha256(manifest).hexdigest() != _SOURCE_SHA:
            raise ValueError("source manifest hash mismatch")
        sources = json.loads(manifest, object_pairs_hook=_unique_keys)
        bank, bank_sha = load_bank(repo)
        results = check_drafts(rows, bank, sources)
    except (OSError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(str(exc)) from exc
    counts = dict.fromkeys(("pass", "fix", "drop"), 0)
    reasons = {verdict: Counter() for verdict in counts}
    for row in results:
        verdict = row["verdict"]
        counts[verdict] += 1
        reasons[verdict].update(row["reasons"])
    payload = "".join(encode(row) + "\n" for row in results).encode("utf-8")
    receipt = {
        "draft_count": len(rows), "draft_sha256": hashlib.sha256(raw).hexdigest(),
        "source_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        "draft_source_commit": SOURCE, "wave": "scale", "seed": SEED,
        "v37_release_hash": bank_sha, "v37_records": len(bank),
        "v37_records_with_stem": sum(bool(record[2]) for record in bank),
        "verdict_counts": counts, "reasons_by_verdict": reasons,
        "verdicts_sha256": hashlib.sha256(payload).hexdigest(),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "verdicts.jsonl").write_bytes(payload)
    (out / "summary.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        print(encode(run(args.input, args.out, args.repo)))
    except ValueError as exc:
        parser.exit(2, f"T190 checks unavailable: {exc}\n")


if __name__ == "__main__":
    main()
