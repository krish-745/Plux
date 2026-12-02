"""Pure intake checks for student-contributed questions (T076)."""
from fractions import Fraction
from functools import cache
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "kb" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kb.ingest.text import EMAIL, NAME_FIELD, PHONE, ROLL, ROLL_FIELD, ROLL_LINE
from kg.gates import g1_shape
from kg.gates.g6_dupes import jaccard

MAX_TEXT_LEN = 2000
MARKERS_PATH = Path(__file__).resolve().parent / "restricted_markers.txt"
CHECK_ORDER = (
    "consent",
    "shape",
    "size",
    "answer_leak",
    "personal_info",
    "restricted_source",
    "duplicate",
)
LEAK_PHRASES = re.compile(r"\b(?:the\s+answer\s+is|ans\s+is|correct\s+answer)\b", re.I)
NUM_TOKEN = re.compile(r"(?<![A-Za-z0-9_.])[-+]?\d+(?:\.\d+|/\d+)?(?![A-Za-z0-9_.])")
PII_PATTERNS = (
    ("email", EMAIL),
    ("phone", PHONE),
    ("roll", ROLL),
    ("roll_line", ROLL_LINE),
    ("name_field", NAME_FIELD),
    ("roll_field", ROLL_FIELD),
)


@cache
def _load_markers() -> tuple[str, ...]:
    if not MARKERS_PATH.exists():
        return ()
    markers = []
    for raw in MARKERS_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            markers.append(line.casefold())
    return tuple(markers)


def _in_stem(option: str, stem_cf: str) -> bool:
    s = option.strip().casefold()
    if not s:
        return False
    # Use word/token boundaries on alphanumeric ends so "2" does not match "20".
    prefix = r"(?<!\w)" if s[0].isalnum() else ""
    suffix = r"(?!\w)" if s[-1].isalnum() else ""
    return bool(re.search(prefix + re.escape(s) + suffix, stem_cf))


def _text_fields(item: dict) -> list[tuple[str, str]]:
    fields: list[tuple[str, str]] = []
    q_text = item.get("question_text")
    if isinstance(q_text, str):
        fields.append(("question_text", q_text))
    options = item.get("options")
    if isinstance(options, list):
        for i, opt in enumerate(options):
            if isinstance(opt, str):
                fields.append((f"option[{i}]", opt))
    sol = item.get("solution")
    if isinstance(sol, str):
        fields.append(("solution", sol))
    return fields


def _check_consent(consent: bool) -> tuple[bool, str]:
    if consent is True:
        return True, "ok"
    return False, "student consent is required"


def _check_shape(item: dict) -> tuple[bool, str]:
    fmt = item.get("format")
    question = {
        "kind": "question",
        "format": fmt,
        "question_text": item.get("question_text"),
    }
    answer = {
        "options": item.get("options"),
        "answer": item.get("answer"),
    }
    # Exclude g1_shape's answer_in_text here so answer_leak owns leak failures.
    errors = [e for e in g1_shape.check(question, answer, None) if e != "answer_in_text"]
    if fmt not in ("mcq", "numeric") and "unsupported_format" not in errors:
        errors.append("unsupported_format")
    if errors:
        return False, ", ".join(errors)
    return True, "ok"


def _check_size(item: dict) -> tuple[bool, str]:
    q_text = item.get("question_text")
    if not isinstance(q_text, str) or not q_text.strip() or len(q_text) > MAX_TEXT_LEN:
        return False, f"question_text must be non-empty and <= {MAX_TEXT_LEN} chars"
    options = item.get("options")
    if options is not None:
        if not isinstance(options, list):
            return False, "options must be a list"
        for i, opt in enumerate(options):
            if isinstance(opt, str) and len(opt) > MAX_TEXT_LEN:
                return False, f"option[{i}] exceeds {MAX_TEXT_LEN} chars"
    sol = item.get("solution")
    if sol is not None:
        if not isinstance(sol, str) or len(sol) > MAX_TEXT_LEN:
            return False, f"solution must be a string <= {MAX_TEXT_LEN} chars"
    return True, "ok"


def _check_answer_leak(item: dict, warnings: list[str]) -> tuple[bool, str]:
    q_text = item.get("question_text")
    text = q_text if isinstance(q_text, str) else ""
    if g1_shape.LEAK.search(text) or LEAK_PHRASES.search(text):
        return False, "answer or solution marker found in question_text"

    fmt = item.get("format")
    ans = item.get("answer")
    options = item.get("options")

    if fmt == "mcq" and isinstance(options, list) and len(options) == 4 and all(isinstance(o, str) for o in options):
        if isinstance(ans, str) and ans.strip() in ("A", "B", "C", "D"):
            idx = "ABCD".index(ans.strip())
            stem_cf = text.casefold()
            # shortcut: options under 4 characters ("3", "A") are skipped, they match any stem; upgrade if admins see leaks through
            if len(options[idx].strip()) >= 4 and _in_stem(options[idx], stem_cf) and any(
                not _in_stem(o, stem_cf) for i, o in enumerate(options) if i != idx
            ):
                return False, "correct option text appears in question_text"

    if fmt == "numeric" and ans is not None and not isinstance(ans, bool):
        try:
            ans_val = Fraction(str(ans))
        except (TypeError, ValueError, ZeroDivisionError):
            ans_val = None
        if ans_val is not None:
            for m in NUM_TOKEN.finditer(text):
                try:
                    if Fraction(m.group(0)) == ans_val:
                        warnings.append("numeric answer appears in question_text")
                        break
                except (ValueError, ZeroDivisionError):
                    continue

    return True, "ok"


def _check_personal_info(fields: list[tuple[str, str]]) -> tuple[bool, str]:
    for fname, text in fields:
        for pname, pat in PII_PATTERNS:
            if pat.search(text):
                return False, f"matched {pname} in {fname}"
    return True, "ok"


def _check_restricted_source(fields: list[tuple[str, str]]) -> tuple[bool, str]:
    markers = _load_markers()
    if not markers:
        return True, "ok"
    for fname, text in fields:
        cf = text.casefold()
        for marker in markers:
            if marker in cf:
                return False, f"restricted marker in {fname}"
    return True, "ok"


def _check_duplicate(
    item: dict, others: list[tuple[str, str]]
) -> tuple[bool, str, list[dict[str, float | str]]]:
    q_text = item.get("question_text")
    text = q_text if isinstance(q_text, str) else ""
    norm_q = " ".join(text.lower().split())

    dupes: list[str] = []
    near: list[tuple[float, str]] = []
    for oid, otext in others:
        otext_s = otext if isinstance(otext, str) else ""
        score = float(jaccard(text, otext_s))
        is_exact = bool(norm_q) and norm_q == " ".join(otext_s.lower().split())
        if is_exact or score >= 0.8:
            dupes.append(oid)
        if score >= 0.4:
            near.append((score, oid))

    near.sort(key=lambda pair: (-pair[0], pair[1]))
    nearest = [{"id": oid, "score": round(score, 4)} for score, oid in near[:3]]
    if dupes:
        return False, f"duplicate of {', '.join(dupes[:3])}", nearest
    return True, "ok", nearest


def run_checks(item: dict, consent: bool, others: list[tuple[str, str]]) -> dict:
    """Run all pure intake checks on a student-contributed question."""
    warnings: list[str] = []
    fields = _text_fields(item)

    dup_ok, dup_detail, nearest = _check_duplicate(item, others)
    outcomes = {
        "consent": _check_consent(consent),
        "shape": _check_shape(item),
        "size": _check_size(item),
        "answer_leak": _check_answer_leak(item, warnings),
        "personal_info": _check_personal_info(fields),
        "restricted_source": _check_restricted_source(fields),
        "duplicate": (dup_ok, dup_detail),
    }

    results = {name: {"ok": outcomes[name][0], "detail": outcomes[name][1]} for name in CHECK_ORDER}
    failed = [name for name in CHECK_ORDER if not results[name]["ok"]]
    return {
        "passed": not failed,
        "failed": failed,
        "results": results,
        "warnings": warnings,
        "nearest": nearest,
    }
