"""Choose an independent release or a paired release-membership counterfactual."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from evals.learning_loop.adapters import DEFAULT_RELEASE, ROOT, Release, path_label, sha256


@dataclass(frozen=True)
class BankArm:
    release: Release
    excluded: frozenset[str] = frozenset()
    membership_pin: dict | None = None

    @property
    def question_ids(self) -> set[str]:
        return self.release.questions.keys() - self.excluded

    @property
    def metadata(self) -> dict:
        metadata = {**self.release.metadata, "questions": len(self.question_ids)}
        if self.membership_pin:
            metadata["membership_counterfactual"] = self.membership_pin
        return metadata


def default_reference(release: Release) -> BankArm:
    """On v37 use the prior released membership with v37 keys, graph and trust."""
    if release.version != "bank v37":
        raise ValueError("v37 membership mode requires bank v37; choose comparison or determinism")
    pin = ROOT / "kg/releases/bank_v36.json"
    content = pin.read_bytes()
    manifest = json.loads(content)
    v37 = json.loads(DEFAULT_RELEASE.read_bytes())
    introduced = set(v37["bands"]) - set(manifest["bands"])
    if release.bank_sha != v37["bank_sha"] or not introduced or not introduced <= release.questions.keys():
        raise ValueError("v37 comparison requires the base membership delta or an explicit reference release")
    return BankArm(release, frozenset(introduced), {
        "path": path_label(pin), "sha256": sha256(content), "version": manifest["version"],
        "bank_sha": manifest["bank_sha"], "excluded_questions": len(introduced),
        "method": "remove v37 additions from the pinned v37 seed; retain v37 graph, keys and trust",
    })


def material_diff(shipped: BankArm, reference: BankArm) -> dict[str, set[str]]:
    """Map each added, removed or changed question to skills affected on either side."""
    shipped_ids, reference_ids = shipped.question_ids, reference.question_ids
    changed = {}
    for qid in sorted(shipped_ids | reference_ids):
        new = shipped.release.material_signatures[qid] if qid in shipped_ids else None
        old = reference.release.material_signatures[qid] if qid in reference_ids else None
        new_edges = shipped.release.test_edges.get(qid, frozenset()) if qid in shipped_ids else frozenset()
        old_edges = reference.release.test_edges.get(qid, frozenset()) if qid in reference_ids else frozenset()
        if new != old or new_edges != old_edges:
            changed[qid] = {skill for skill, _ in new_edges | old_edges}
    return changed


def changed_test_skills(shipped: BankArm, reference: BankArm) -> set[str]:
    return set().union(*material_diff(shipped, reference).values())
