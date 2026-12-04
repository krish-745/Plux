"""Load reviewed contact seeds; never invent missing contact details."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
CONTACT_FIELDS = ("category", "office", "phone", "email", "hours", "scope", "source", "verified_on")
HOWTO_FIELDS = ("task", "consult", "documents", "steps", "template", "pitfalls")


def _read_rows(path, label):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{label} file must contain a list of objects")
    return rows


def load_contacts(national=ROOT / "national.json", campus=None):
    """Return validated contacts. Campus data is opt-in and stays local."""
    contacts = []
    for path, scope in ((national, "national"), (campus, "campus")):
        if path is None:
            continue
        rows = _read_rows(path, "contact")
        for row in rows:
            missing = [key for key in CONTACT_FIELDS if key not in row]
            if missing:
                raise ValueError(f"contact missing {missing[0]}")
            if row.get("scope") != scope:
                raise ValueError(f"{scope} file contains incorrect scope")
            for key in ("category", "office", "source", "verified_on"):
                if not isinstance(row.get(key), str) or not row[key].strip():
                    raise ValueError(f"contact missing {key}")
            for key in ("phone", "email", "hours"):
                if row.get(key) is not None and not isinstance(row[key], str):
                    raise ValueError(f"contact has invalid {key}")
            try:
                checked_on = date.fromisoformat(row["verified_on"])
            except ValueError as exc:
                raise ValueError("invalid verification date") from exc
            if checked_on > date.today():
                raise ValueError("verification date is in the future")
            source = urlparse(row["source"])
            if source.scheme != "https" or not source.hostname:
                raise ValueError("contact needs an HTTPS source URL")
            if not row.get("phone") and not row.get("email"):
                raise ValueError("contact needs a phone or email")
            if "example.invalid" in (row.get("email") or ""):
                raise ValueError("example contact cannot be used")
            if scope == "national" and row.get("verified_by") != "human":
                raise ValueError("contact requires human verification")
            basis = row.get("verification_basis")
            if scope == "campus" and (row.get("verified_by") not in ("human", "source_review") or
                                      (row.get("verified_by") == "source_review" and
                                       (not isinstance(basis, str) or not basis.strip()))):
                raise ValueError("campus contact requires a documented verification basis")
            contacts.append(row)
    return contacts


def load_campus_example(path=ROOT / "campus.example.json"):
    """Load the local setup template, which is not a verified contact list."""
    rows = _read_rows(path, "campus example")
    required = set(CONTACT_FIELDS)
    for row in rows:
        if not required.issubset(row) or row.get("scope") != "campus":
            raise ValueError("campus example does not match the contact template")
        if row.get("phone") is not None or row.get("verified_on") is not None:
            raise ValueError("campus example must keep phone and verification as placeholders")
        if row.get("verified_by") is not None:
            raise ValueError("campus example cannot claim human verification")
    return rows


def load_howtos(path=ROOT / "howtos.json"):
    rows = _read_rows(path, "how-to")
    for row in rows:
        for field in HOWTO_FIELDS:
            if not row.get(field):
                raise ValueError(f"how-to missing {field}")
    return rows


def load_support_tables(national=ROOT / "national.json", campus=None, howtos=ROOT / "howtos.json"):
    """Return the two read-only table-shaped collections used by support features."""
    return {
        "support_contacts": load_contacts(national=national, campus=campus),
        "campus_howtos": load_howtos(howtos),
    }
