"""T205: read a transcript (PDF or photo) into proposed record rows. Nothing here saves anything.

Route: the configured model (LLM_MODEL) reads page images through litellm.completion, the only outbound call.
Our code then checks each row against the course catalogue. Credits come from the catalogue when the code is
known; an unknown code is flagged, never guessed. If the model can't read images, a clean PDF is read as text
locally, and anything else falls back to typing.
"""

from __future__ import annotations

import base64
import csv
import io
import json
import os
import re
import time
from dataclasses import asdict, dataclass, field
from difflib import get_close_matches
from pathlib import Path
from typing import Any

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / "seed" / "course.csv"
PHOTO_WIDTH = 1500
PDF_TYPES = {"application/pdf"}

# Common Indian letter grades on a 10-point scale. A grade we can't map stays as text and the row is flagged.
LETTER_POINTS = {"O": 10, "EX": 10, "AA": 10, "A+": 9, "AB": 9, "A": 8, "BB": 8, "B+": 7, "BC": 7, "B": 6,
                 "CC": 6, "C+": 5, "CD": 5, "C": 5, "DD": 4, "D": 4, "P": 4, "F": 0, "FF": 0, "FR": 0, "AB.": 0}
# Pass/no-pass grades for no-credit courses (NSS, NSO, NCC): a result, no grade points, no credits.
NO_POINT_GRADES = {"PP": "pass", "NP": "fail"}

SYSTEM = (
    "You read university transcripts. Copy what is printed; never invent a row or a value. "
    "Return one row per course. term is the semester number (1, 2, ...) the course is listed under; null if unclear. "
    "grade is the grade exactly as printed (a letter like A+ or a number like 8). credits is the number printed, "
    "or null. result is pass, fail, backlog or repeat as the transcript shows; unknown if it doesn't say."
)
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["rows"],
    "properties": {"rows": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["term", "course_code", "course_name", "credits", "grade", "result"],
        "properties": {
            "term": {"type": ["integer", "null"]},
            "course_code": {"type": "string"},
            "course_name": {"type": "string"},
            "credits": {"type": ["number", "null"]},
            "grade": {"type": "string"},
            "result": {"type": "string", "enum": ["pass", "fail", "backlog", "repeat", "unknown"]},
        },
    }}},
}


@dataclass
class Row:
    term: int | None
    course_code: str
    course_name: str
    credits: float | None
    grade_raw: str
    grade_points: float | None
    result: str
    in_catalogue: bool
    confidence: str  # "high" or "low"; low rows are shown yellow
    notes: list[str] = field(default_factory=list)


@dataclass
class ReadResult:
    route: str  # "vision", "pdf_text" or "type"
    rows: list[Row]
    terms_found: list[int]
    missing_terms: list[int]
    message: str = ""
    pages: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float | None = None
    seconds: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


# ---------- catalogue ----------

def load_catalogue(path: Path = CATALOGUE) -> dict[str, dict]:
    with path.open(newline="") as f:
        lines = (line for line in f if not line.startswith("#"))
        return {r["code"].upper(): r for r in csv.DictReader(lines)}


def _norm(code: str) -> str:
    code = re.sub(r"[\s\-_.]", "", code.upper())
    # Digits misread as letters only in the number part (after the letter prefix).
    m = re.match(r"^([A-Z]+)(.*)$", code)
    if m:
        code = m.group(1) + m.group(2).translate(str.maketrans("OIlSB", "01158"))
    return code


def match_code(raw: str, catalogue: dict[str, dict]) -> tuple[str | None, str]:
    """Return (catalogue code or None, how it matched): exact, normalised, near (one unique close match) or none."""
    up = raw.strip().upper()
    if up in catalogue:
        return up, "exact"
    n = _norm(raw)
    norm_index = {_norm(c): c for c in catalogue}
    if n in norm_index:
        return norm_index[n], "normalised"
    near = get_close_matches(n, list(norm_index), n=2, cutoff=0.85)
    if len(near) == 1:
        return norm_index[near[0]], "near"
    return None, "none"


def grade_to_points(raw: str) -> float | None:
    s = raw.strip().upper()
    try:
        v = float(s)
        return v if 0 <= v <= 10 else None
    except ValueError:
        return LETTER_POINTS.get(s)


def check_rows(raw_rows: list[dict], catalogue: dict[str, dict]) -> list[Row]:
    out = []
    for r in raw_rows:
        notes = []
        code, how = match_code(str(r.get("course_code", "")), catalogue)
        credits = r.get("credits")
        name = str(r.get("course_name") or "")
        if code and how != "near":
            cat = catalogue[code]
            name, credits = cat["title"], float(cat["credits"])
            if how != "exact":
                notes.append(f"Code read as {r.get('course_code')!r}, matched to {code}; please check")
        else:
            # A near code is only a suggestion: keep what was read, never swap in another course's data.
            suggestion = f" Did you mean {code}?" if code else ""
            code, how = str(r.get("course_code", "")).strip().upper(), "none"
            notes.append("Not in our catalogue, please check." + suggestion)
        notes += r.get("_notes", [])
        grade_raw = str(r.get("grade", "")).strip()
        points = grade_to_points(grade_raw)
        no_point = NO_POINT_GRADES.get(grade_raw.upper())
        if no_point:
            credits = 0.0
        elif points is None:
            notes.append("Grade not recognised, please check")
        term = r.get("term")
        if not isinstance(term, int) or term <= 0:
            term = None
            notes.append("Semester unclear, please pick one")
        if credits is None:
            notes.append("Credits missing, please add")
        result = no_point or r.get("result") or "unknown"
        if result == "unknown" and points is not None:
            result = "pass" if points >= 4 else "fail"
        out.append(Row(term=term, course_code=code, course_name=name, credits=credits, grade_raw=grade_raw,
                       grade_points=points, result=result, in_catalogue=bool(how != "none"),
                       confidence="high" if not notes else "low", notes=notes))
    return out


def verify_with_text(raw_rows: list[dict], text: str) -> list[dict]:
    """Check each model-read grade against a clean PDF's own text on that course's line.

    If they disagree and the line holds exactly one known letter grade, the text wins and the row is flagged.
    """
    known = set(LETTER_POINTS) | set(NO_POINT_GRADES)
    lines = [(re.sub(r"\s", "", ln.upper()), ln.upper()) for ln in text.splitlines()]
    out = []
    for r in raw_rows:
        code = re.sub(r"\s", "", str(r.get("course_code", "")).upper())
        grade = str(r.get("grade", "")).strip().upper()
        hits = [ln for squashed, ln in lines if code and code in squashed]
        tokens = {t for ln in hits for t in re.findall(r"(?<![A-Z])([A-Z]{1,2}\+?)(?![A-Z+])", ln) if t in known}
        if len(hits) == 1 and len(tokens) == 1 and grade not in tokens:
            (fixed,) = tokens
            r = r | {"grade": fixed, "_notes": [f"Grade read as {grade}, the PDF text says {fixed}; please check"]}
        out.append(r)
    return out


def missing_terms(rows: list[Row], current_semester: int | None) -> tuple[list[int], list[int]]:
    found = sorted({r.term for r in rows if r.term})
    if not current_semester:
        return found, []
    return found, [t for t in range(1, current_semester) if t not in found]


# ---------- files to images or text (all local) ----------

def _is_pdf(data: bytes, mime: str | None) -> bool:
    return (mime in PDF_TYPES) or data[:5] == b"%PDF-"


def to_images(data: bytes, mime: str | None = None) -> list[bytes]:
    """JPEG bytes, about PHOTO_WIDTH wide: one per PDF page, or the photo upright and shrunk."""
    from PIL import Image, ImageOps

    images = []
    if _is_pdf(data, mime):
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(data)
        try:
            for page in pdf:
                scale = PHOTO_WIDTH / page.get_width()
                images.append(page.render(scale=scale).to_pil())
        finally:
            pdf.close()
    else:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        if img.width > PHOTO_WIDTH:
            img = img.resize((PHOTO_WIDTH, round(img.height * PHOTO_WIDTH / img.width)))
        images.append(img)
    out = []
    for img in images:
        buf = io.BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=85)
        out.append(buf.getvalue())
    return out


def pdf_text(data: bytes) -> str:
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(data)
    try:
        return "\n".join(page.get_textpage().get_text_range() for page in pdf)
    finally:
        pdf.close()


_CODE = r"[A-Z]{2,4}\s?-?\d{3,4}[A-Z]?"
_SEM = re.compile(r"(?:semester|sem)\s*[-:]?\s*([IVX]+|\d{1,2})\b", re.IGNORECASE)
_ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}


def parse_text_rows(text: str) -> list[dict]:
    """Rows from a clean PDF's text: a course code, then a name, credits and a grade on the same line."""
    rows, term = [], None
    for line in text.splitlines():
        sem = _SEM.search(line)
        if sem and not re.search(_CODE, line):
            v = sem.group(1).upper()
            term = _ROMAN.get(v) or (int(v) if v.isdigit() else term)
            continue
        m = re.match(rf"^\s*({_CODE})\s+(.*?)\s+(\d+(?:\.\d+)?)\s+([A-Z]{{1,2}}[+]?|\d+(?:\.\d+)?)\s*(\S.*)?$", line)
        if m:
            rows.append({"term": term, "course_code": m.group(1), "course_name": m.group(2),
                         "credits": float(m.group(3)), "grade": m.group(4), "result": "unknown"})
    return rows


# ---------- the model ----------

def model_name() -> str | None:
    return os.environ.get("LLM_MODEL") or None


def supports_vision(model: str | None) -> bool:
    override = os.environ.get("LLM_SUPPORTS_VISION", "").lower()
    if override in ("1", "true", "yes"):
        return True
    if override in ("0", "false", "no") or not model:
        return False
    import litellm

    names = [model]
    if model.startswith("openrouter/"):
        names.append(model.removeprefix("openrouter/"))  # LiteLLM's map knows the underlying model, not the route
    for name in names:
        try:
            if litellm.supports_vision(model=name):
                return True
        except Exception:  # noqa: BLE001, S112 - unknown model name, try the next
            continue
    return False


def read_page(image: bytes, model: str, completion: Any = None) -> tuple[list[dict], Any]:
    import litellm

    completion = completion or litellm.completion
    url = "data:image/jpeg;base64," + base64.b64encode(image).decode()
    kwargs: dict[str, Any] = {}
    if os.environ.get("LLM_API_KEY"):
        kwargs["api_key"] = os.environ["LLM_API_KEY"]
    resp = completion(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [
                {"type": "text", "text": "Read this transcript page and return the JSON."},
                {"type": "image_url", "image_url": {"url": url}},
            ]},
        ],
        temperature=0,
        drop_params=True,
        response_format={"type": "json_schema",
                         "json_schema": {"name": "transcript", "strict": True, "schema": SCHEMA}},
        max_tokens=int(os.environ.get("TRANSCRIPT_MAX_TOKENS", "4000")),  # else it reserves the whole window
        timeout=float(os.environ.get("TRANSCRIPT_TIMEOUT_S", "90")),
        **kwargs,
    )
    content = resp.choices[0].message.content or "{}"
    content = re.sub(r"^```(?:json)?|```$", "", content.strip()).strip()
    return json.loads(content).get("rows", []), resp


def _usage(resp: Any) -> tuple[int, int, float | None]:
    u = getattr(resp, "usage", None)
    p = getattr(u, "prompt_tokens", 0) or 0
    c = getattr(u, "completion_tokens", 0) or 0
    cost = getattr(u, "cost", None)
    if cost is None:
        try:
            import litellm

            cost = litellm.completion_cost(completion_response=resp)
        except Exception:  # noqa: BLE001 - cost is best effort
            cost = None
    return p, c, cost


# ---------- the pipeline ----------

TYPE_MESSAGE = "We couldn't read this here, please type your courses."


def read_transcript(data: bytes, mime: str | None = None, *, current_semester: int | None = None,
                    catalogue: dict[str, dict] | None = None, completion: Any = None) -> ReadResult:
    """Read one file into proposed rows. Never raises for a bad file or a failed model call: it falls back."""
    t0 = time.monotonic()
    catalogue = catalogue if catalogue is not None else load_catalogue()
    model = model_name()
    is_pdf = _is_pdf(data, mime)
    result: ReadResult

    def done(route: str, raw: list[dict], message: str = "", **extra: Any) -> ReadResult:
        rows = check_rows(raw, catalogue)
        found, missing = missing_terms(rows, current_semester)
        return ReadResult(route=route, rows=rows, terms_found=found, missing_terms=missing, message=message,
                          seconds=round(time.monotonic() - t0, 2), **extra)

    if model and (completion is not None or supports_vision(model)):
        try:
            pages = to_images(data, mime)
            raw, pt, ct, cost = [], 0, 0, 0.0
            for img in pages:
                rows, resp = read_page(img, model, completion)
                raw += rows
                p, c, k = _usage(resp)
                pt, ct = pt + p, ct + c
                cost = None if (cost is None or k is None) else cost + k
            if is_pdf:
                try:  # noqa: SIM105
                    raw = verify_with_text(raw, pdf_text(data))
                except Exception:  # noqa: BLE001, S110 - a PDF without a text layer keeps the model's read
                    pass
            result = done("vision", raw, pages=len(pages), prompt_tokens=pt, completion_tokens=ct, cost_usd=cost)
            if result.rows:
                return result
        except Exception as exc:  # noqa: BLE001 - any model or image failure falls back below
            failure = type(exc).__name__
        else:
            failure = "no rows read"
    else:
        failure = "model can't read images" if model else "no model configured"

    if is_pdf:
        try:
            raw = parse_text_rows(pdf_text(data))
            if raw:
                return done("pdf_text", raw, message=f"Read as text ({failure}).")
        except Exception:  # noqa: BLE001, S110 - fall through to typing
            pass
    return done("type", [], message=f"{TYPE_MESSAGE} ({failure})")
