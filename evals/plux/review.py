"""Review export and validation of batch- and row-bound approvals."""
from __future__ import annotations

import csv
import hmac
import io
import json
import os
import re
import secrets
from pathlib import Path
from tempfile import NamedTemporaryFile

from evals.plux.privacy_cases import REVIEW_NOTES
from evals.plux.spec import ROOT, Case, encode, sha256

SALT = ROOT / "review" / ".blind-salt"
REVIEWERS = ROOT / "review" / "REVIEWERS"
BLIND_FIELDS = {"claims": "decision", "guard": "action", "claims_hard": None}
REVIEW_FIELDS = ("batch_id", "id", "case_sha256", "input", "draft_expected", "review_note")
APPROVAL_FIELDS = {"id", "row_sha256", "reviewer", "label"}
HANDLE = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")


def blind_salt(*, create: bool = False) -> bytes:
    if create and not SALT.exists():
        SALT.parent.mkdir(parents=True, exist_ok=True)
        # Publish a complete 0600 file atomically, allowing concurrent builds.
        with NamedTemporaryFile(dir=SALT.parent, prefix=".blind-salt-") as file:
            file.write(secrets.token_bytes(32))
            file.flush()
            try:
                os.link(file.name, SALT)
            except FileExistsError:
                pass
    try:
        salt = SALT.read_bytes()
    except FileNotFoundError as exc:
        raise ValueError("blind export has no local secret salt") from exc
    if len(salt) != 32:
        raise ValueError("invalid blind review salt")
    return salt


def review_rows(suite: str, rows: list[Case]) -> tuple[str, list[dict[str, str]], dict[str, str | None]]:
    blind = suite in BLIND_FIELDS
    salt = blind_salt() if blind else None
    exported, labels = [], {}
    for row in rows:
        encoded = encode(row).encode()
        if blind:
            identifier = hmac.digest(salt, f"id:{suite}:{row['id']}".encode(), "sha256").hex()[:32]
            digest = hmac.digest(salt, b"row:" + encoded, "sha256").hex()
        else:
            identifier, digest = row["id"], sha256(encoded)
        gold = row["expected"]
        exported.append({"id": identifier, "case_sha256": digest, "input": encode(row["input"]),
                         "draft_expected": "" if blind else encode(gold),
                         "review_note": REVIEW_NOTES.get(row["id"], "") if suite == "memory" else ""})
        field = BLIND_FIELDS.get(suite)
        labels[identifier] = None if gold.get("status") == "UNLABELLED" else gold[field] if field else "approve"
    exported.sort(key=lambda row: row["id"])
    batch = sha256(encode({"suite": suite, "rows": exported}).encode())
    return batch, [{"batch_id": batch, **row} for row in exported], labels


def review_csv(suite: str, rows: list[Case]) -> str:
    _, exported, _ = review_rows(suite, rows)
    dest = io.StringIO(newline="")
    writer = csv.DictWriter(dest, fieldnames=REVIEW_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(exported)
    return dest.getvalue()


def approved_count(root: Path, suite: str, rows: list[Case]) -> int:
    path = root / "review" / f"{suite}.csv"
    artifact = path.with_suffix(".approvals.json")
    if not path.exists():
        if artifact.exists():
            raise ValueError(f"{suite}: approval artifact has no review export")
        return 0
    batch, exported, labels = review_rows(suite, rows)
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != REVIEW_FIELDS or list(reader) != exported:
            raise ValueError(f"{suite}: review export does not match the fixture")
    if not artifact.exists():
        return 0
    bundle = json.loads(artifact.read_bytes())
    if (not isinstance(bundle, dict) or set(bundle) != {"batch_id", "approvals"}
            or bundle["batch_id"] != batch or not isinstance(bundle["approvals"], list)):
        raise ValueError(f"{suite}: invalid approval artifact or batch ID")
    allowed = {line.strip() for line in REVIEWERS.read_text(encoding="utf-8").splitlines() if line.strip()}
    if any(not HANDLE.fullmatch(handle) for handle in allowed):
        raise ValueError("invalid handle in the fixed reviewer allowlist")
    digests = {row["id"]: row["case_sha256"] for row in exported}
    seen = set()
    for approval in bundle["approvals"]:
        if (not isinstance(approval, dict) or set(approval) != APPROVAL_FIELDS
                or not all(isinstance(value, str) for value in approval.values())):
            raise ValueError(f"{suite}: invalid structured approval")
        identifier = approval["id"]
        if (identifier in seen or identifier not in digests or approval["row_sha256"] != digests[identifier]
                or approval["reviewer"] not in allowed or not approval["label"].strip()):
            raise ValueError(f"{suite}: duplicate row, stale digest or unauthorized approval")
        seen.add(identifier)
    return sum(labels[approval["id"]] == approval["label"] for approval in bundle["approvals"])
