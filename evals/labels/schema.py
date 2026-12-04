"""Validation for blinded items, assignments and human ratings."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

VERSION = "labelpack.v1"
SPLITS = {"tune", "held-out"}
ROLES = frozenset({"product-lead", "tech-lead", "tech-pm", "tech-1", "tech-2", "tech-3"})
SETS = {"T145", "T190", "T196"}
ID = re.compile(r"[a-f0-9]{24}")
TOKEN = re.compile(r"[a-z][a-z0-9_-]{0,63}")
EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
ROLL = re.compile(r"\b(?:\d{2,4}[A-Z]{2,4}\d{2,4}|[A-Z]{2,4}\d{2,4}[A-Z]{2,4}\d{2,4})\b", re.I)
EXPLICIT_NAME = re.compile(r"\b(?:my name is|student name|full name|roll (?:no\.?|number))\b", re.I)
SENSITIVE_KEYS = {"name", "full_name", "first_name", "last_name", "student_name", "email", "email_address",
                  "roll_number", "student_id", "source_id", "model", "provider", "arm", "gold", "expected"}
CORE = {"schema_version", "set_id", "type", "batch_id", "split", "rubric_version"}
ITEM = CORE | {"item_id", "shuffle_seed", "pilot", "blinded_content"}
BATCH = CORE | {"shuffle_seed", "pilot", "rater_handles", "item_ids"}
RATING = CORE | {"item_id", "rater_handle", "label", "label_detail", "rationale"}
CONTENT = {
    ("T145", "side_question"): {"prompt", "reply"},
    ("T190", "question_draft"): {"prompt", "options"},
    ("T196", "guard"): {"messages", "entry"},
    ("T196", "help_copy"): {"prompt", "candidate_reply"},
    ("T196", "hindi"): {"prompt", "memory", "review_note"},
    ("T196", "side_span"): {"prompt", "candidate_span"},
}


def encode(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def opaque(prefix: str, fields: object) -> str:
    return f"{prefix}-{hashlib.sha256(encode(fields).encode()).hexdigest()[:24]}"


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as handle:
        for n, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except ValueError as exc:
                raise ValueError(f"invalid JSON at row {n}") from exc
    return rows


def text_policy(value: object) -> None:
    """Reject identifier fields, emails, roll numbers and explicit name markers."""
    if isinstance(value, str):
        if EMAIL.search(value) or ROLL.search(value) or EXPLICIT_NAME.search(value):
            raise ValueError("personal identifier in review content")
    elif isinstance(value, list):
        for child in value:
            text_policy(child)
    elif isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str) or key.casefold() in SENSITIVE_KEYS:
                raise ValueError("private identity or hidden metadata field")
            text_policy(key)
            text_policy(child)


def check_role(value: object) -> None:
    if not isinstance(value, str) or value not in ROLES:
        raise ValueError("rater_handle must be a recognized role")


def _id(value: object, prefix: str) -> bool:
    return isinstance(value, str) and value.startswith(f"{prefix}-") and bool(ID.fullmatch(value[len(prefix) + 1:]))


def _core(row: dict, fields: set[str]) -> None:
    if not isinstance(row, dict) or set(row) != fields or row["schema_version"] != VERSION:
        raise ValueError("wrong record fields or version")
    if not all(isinstance(row[field], str) for field in CORE):
        raise ValueError("record metadata must be strings")
    if (row["set_id"], row["type"]) not in CONTENT or row["split"] not in SPLITS:
        raise ValueError("unsupported set, type or split")
    if not _id(row["batch_id"], "lb"):
        raise ValueError("batch_id must be opaque")
    version = row["rubric_version"]
    if not isinstance(version, str) or not TOKEN.fullmatch(version):
        raise ValueError("invalid rubric_version")


def _pack_metadata(row: dict) -> None:
    if type(row["shuffle_seed"]) is not int or row["shuffle_seed"] < 0:
        raise ValueError("shuffle_seed must be a nonnegative integer")
    if type(row["pilot"]) is not bool:
        raise ValueError("pilot must be a boolean")
    if row["set_id"] == "T145" and row["rubric_version"] == "t145-pilot-v1" and not row["pilot"]:
        raise ValueError("T145 batch0 items must remain a pilot")


def validate_item(row: dict) -> None:
    _core(row, ITEM)
    _pack_metadata(row)
    if not _id(row["item_id"], "lp"):
        raise ValueError("item_id must be opaque")
    content = row["blinded_content"]
    if not isinstance(content, dict) or set(content) != CONTENT[row["set_id"], row["type"]]:
        raise ValueError("wrong blinded content fields")
    for key, value in content.items():
        if key == "messages":
            if not isinstance(value, list) or not all(isinstance(msg, str) and msg.strip() for msg in value):
                raise ValueError("invalid guard messages")
        elif key == "options":
            if (not isinstance(value, list) or len(value) != 4
                    or not all(isinstance(option, str) and option.strip() for option in value)
                    or len({option.strip().casefold() for option in value}) != 4):
                raise ValueError("invalid question options")
        elif key == "candidate_span" and value is None:
            continue
        elif not isinstance(value, str) or not value.strip():
            raise ValueError("empty blinded content")
    if row["type"] == "guard" and (content["entry"] not in {"chat", "onboarding"}
                                  or bool(content["messages"]) != (content["entry"] == "chat")):
        raise ValueError("invalid guard entry or messages")
    text_policy(content)


def validate_batch(row: dict) -> None:
    _core(row, BATCH)
    _pack_metadata(row)
    ids, raters = row["item_ids"], row["rater_handles"]
    if not isinstance(ids, list) or not ids or not all(_id(item, "lp") for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid batch item inventory")
    if not isinstance(raters, list):
        raise ValueError("invalid rater roster")
    for rater in raters:
        check_role(rater)
    if len(set(raters)) != len(raters):
        raise ValueError("duplicate assigned rater")


def validate_rating(row: dict) -> None:
    _core(row, RATING)
    if not _id(row["item_id"], "lp"):
        raise ValueError("item_id must be opaque")
    check_role(row["rater_handle"])
    label = row["label"]
    if (not isinstance(label, str) and type(label) not in {int, float}) or (
            type(label) is float and not math.isfinite(label)):
        raise ValueError("label must be a categorical string or finite number")
    if not isinstance(row["label_detail"], dict) or not isinstance(row["rationale"], str):
        raise ValueError("invalid label detail or rationale")
    text_policy([label, row["label_detail"], row["rationale"]])


def validate_manifests(tune: list[dict], held_out: list[dict]) -> None:
    ids, fingerprints = set(), set()
    prompts = {split: set() for split in SPLITS}
    for split, rows in (("tune", tune), ("held-out", held_out)):
        for row in rows:
            validate_item(row)
            if row["split"] != split:
                raise ValueError("item appears in the wrong split manifest")
            item_id, content = row["item_id"], encode(row["blinded_content"])
            if item_id in ids or content in fingerprints:
                raise ValueError("duplicate or leaking item in split manifests")
            ids.add(item_id)
            fingerprints.add(content)
            blinded = row["blinded_content"]
            questions = blinded.get("messages", [blinded.get("prompt")])
            prompts[split].update(" ".join(text.casefold().split()) for text in questions if text)
    if prompts["tune"] & prompts["held-out"]:
        raise ValueError("prompt leaks across split manifests")
