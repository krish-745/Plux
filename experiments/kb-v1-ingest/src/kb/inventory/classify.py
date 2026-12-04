"""Pure path-based classification: no file access, easy to test."""
import re
from pathlib import PurePosixPath

BUCKETS = [
    ("academic_Structured_Scraped_Data", "structured"),
    ("POST 2018 Papers", "post2018"),
    ("Old Question Papers", "oldqp"),
    ("course-curriculum", "curriculum"),
    ("Insti-Rules", "rules"),
    ("academic Scraped Files", "flat"),
]
# lower number = preferred as the canonical copy of a duplicate group
CANON_RANK = {"structured": 0, "post2018": 1, "oldqp": 2, "curriculum": 3,
              "rules": 4, "flat": 5, "other": 6}

TYPE_FOLDERS = {"LECTURE_SLIDE", "PYQ", "TUTORIAL", "NOTES", "BOOK", "QUESTION_BANK",
                "LAB_MANUAL", "LAB_ASSIGNMENT", "ASSIGNMENT", "READING_MATERIAL", "PROJECT"}
COURSE_RE = re.compile(r"^([A-Z]{2}\d{3,4}(?:_[A-Z]{2}\d{3,4})?)(?:\s*-\s*(.*))?$")

ALWAYS_EXCLUDE_EXT = {".avi", ".ds_store"}
ALWAYS_EXCLUDE_NAME = {"build_structure.py"}
PERSONAL_RE = re.compile(r"(resume|cover[ _-]?letter|curriculum[ _-]?vitae|(^|[^a-z])cv([^a-z]|$))", re.I)
REVIEW_RE = re.compile(r"(report|experiment|lab[ _-]?record|my[ _-]|personal)", re.I)
DOC_HINTS = [
    (re.compile(r"(pyq|question paper|mse|ese|end ?sem|mid ?sem|quiz)", re.I), "PYQ"),
    (re.compile(r"(tutorial|tut[ _-]?\d)", re.I), "TUTORIAL"),
    (re.compile(r"(assignment)", re.I), "ASSIGNMENT"),
    (re.compile(r"(lecture|slide|lec[ _.-]?\d)", re.I), "LECTURE_SLIDE"),
    (re.compile(r"(syllabus|curriculum)", re.I), "SYLLABUS"),
]


def bucket_of(parts: tuple[str, ...]) -> str:
    for marker, name in BUCKETS:
        if marker in parts:
            return name
    return "other"


def classify(rel_path: str) -> dict:
    """rel_path uses forward slashes, relative to the data root (shard folder included)."""
    parts = tuple(PurePosixPath(rel_path).parts)
    name = parts[-1]
    ext = PurePosixPath(name).suffix.lower()
    bucket = bucket_of(parts)
    out = {"bucket": bucket, "ext": ext, "doc_type": None, "course_code": None,
           "course_raw": None, "department": None, "exam_year": None,
           "semester": None, "exam_kind": None}

    if bucket == "structured" and "B.Tech" in parts:
        i = parts.index("B.Tech")
        rest = parts[i + 1:]
        if rest and rest[0] != "_Unmapped":
            out["department"] = rest[0]
        if len(rest) >= 3:
            m = COURSE_RE.match(rest[1])
            out["course_raw"] = rest[1]
            if m:
                out["course_code"] = m.group(1)
            if rest[2] in TYPE_FOLDERS:
                out["doc_type"] = rest[2]
        if "_Unmapped" in parts:
            out["doc_type"] = "UNMAPPED"
    elif bucket == "oldqp" and "B.Tech" in parts:
        rest = parts[parts.index("B.Tech") + 1:]
        if len(rest) >= 3:
            out["department"], out["course_raw"] = rest[0], rest[1].strip()
        out["doc_type"] = "PYQ"
    elif bucket == "post2018":
        rest = parts[parts.index("POST 2018 Papers") + 1:]
        if len(rest) >= 5:
            out["department"] = rest[0]
            m = re.search(r"(\d{4})-\d{2}", rest[1])
            out["exam_year"] = int(m.group(1)) if m else None
            out["semester"], out["exam_kind"] = rest[2], rest[3]
            out["course_raw"] = rest[4].split("_")[0]
        out["doc_type"] = "PYQ"
    elif bucket == "curriculum":
        out["doc_type"] = "SYLLABUS"
    elif bucket == "rules":
        out["doc_type"] = "RULES"
    if out["doc_type"] is None:
        for rx, label in DOC_HINTS:
            if rx.search(name):
                out["doc_type"] = label
                break
    return out


def exclusion(rel_path: str) -> tuple[str | None, bool]:
    """Returns (exclude_reason, review_needed)."""
    name = PurePosixPath(rel_path).name
    ext = PurePosixPath(name).suffix.lower()
    if name.lower() == ".ds_store" or ext in ALWAYS_EXCLUDE_EXT:
        return ("junk_or_video", False)
    if name in ALWAYS_EXCLUDE_NAME:
        return ("contains_personal_path", False)
    stem = PurePosixPath(name).stem
    if PERSONAL_RE.search(stem):
        return ("personal_document", False)
    return (None, bool(REVIEW_RE.search(stem)))
