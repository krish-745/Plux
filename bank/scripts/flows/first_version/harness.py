"""Run the Founder first-version visitor against a local JSON page spec."""

import argparse
import json
from datetime import date
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
FUNNEL = ("page_view", "cta_click", "submit", "done")
CHECKS = (
    "first_viewport", "brief_fields", "invalid_feedback", "valid_confirmation",
    "success_once", "funnel_order",
)
ROWS = {"headline": 2, "value": 1, "cta": 1, "list": 2}
VIEWPORT_ROWS = 4
VALIDATOR = Draft202012Validator(json.loads((HERE / "schema.json").read_text(encoding="utf-8")))


def accepts(field, value):
    if not value:
        return not field["required"]
    if field["type"] == "choice":
        return value in field["options"]
    if field["type"] == "date":
        try:
            return date.fromisoformat(value).isoformat() == value
        except ValueError:
            return False
    return True


def submit(form, confirmation, values, events):
    """Return inline field errors and any confirmation reached by this submission."""
    errors = {
        field["name"]: field.get("error", "")
        for field in form["fields"]
        if not accepts(field, values.get(field["name"], "").strip())
    }
    if errors:
        return errors, None
    events.extend(form.get("events", []))
    events.extend(confirmation.get("events", []))
    return {}, confirmation["text"]


def result(steps, events):
    count = sum(step["passed"] for step in steps.values())
    return {"passed": count == len(CHECKS), "score": round(100 * count / len(CHECKS)),
            "steps": steps, "events": events}


def run(spec, brief):
    """Evaluate a submitted page against a trusted, repository-authored brief."""
    steps = {}
    events = []

    def record(check, passed, success, failure):
        steps[check] = {"passed": passed, "reason": success if passed else failure}

    blocks = {}
    problem = next(VALIDATOR.iter_errors(spec), None)
    if problem:
        message = f"Invalid page spec at {problem.json_path}: {problem.message}"
    else:
        for block in spec["blocks"]:
            blocks.setdefault(block["kind"], []).append(block)
        required = {"headline", "value", "cta", "form", "confirmation"}
        missing = sorted(required - blocks.keys())
        duplicates = sorted(kind for kind, rows in blocks.items() if len(rows) > 1)
        message = f"Missing blocks: {missing}. Repeated blocks: {duplicates}." if missing or duplicates else ""

    if message:
        for check in CHECKS:
            record(check, False, "", message)
        return result(steps, events)

    initial = {kind: rows[0] for kind, rows in blocks.items()}
    form, confirmation = initial["form"], initial["confirmation"]
    fields = {field["name"]: field for field in form["fields"]}
    if len(fields) != len(form["fields"]):
        for check in CHECKS:
            record(check, False, "", "Form field names must be unique.")
        return result(steps, events)

    used_rows = 0
    above_fold = set()
    for kind in initial:
        used_rows += ROWS.get(kind, 0)
        if used_rows <= VIEWPORT_ROWS:
            above_fold.add(kind)
    below_fold = sorted({"value", "cta"} - above_fold)
    record("first_viewport", not below_fold, "Value line and CTA fit in the first viewport.",
           f"Scroll needed to reach: {', '.join(below_fold)}.")

    wrong_fields = [
        name for name, probe in brief["fields"].items()
        if name not in fields or not fields[name]["required"] or fields[name]["type"] != probe["type"]
    ]
    record("brief_fields", not wrong_fields, "The brief's required fields and types are present.",
           f"Missing, optional, or wrong field type: {', '.join(wrong_fields)}.")

    events.extend(initial["headline"].get("events", []))
    # The visitor scrolls if needed, so a hidden CTA does not mask later defects.
    events.extend(initial["cta"].get("events", []))
    valid = {name: probe["valid"] for name, probe in brief["fields"].items()}
    feedback_failures = []
    for name, probe in brief["fields"].items():
        trial_events = []
        errors, shown = submit(form, confirmation, {**valid, name: probe["invalid"]}, trial_events)
        if set(errors) != {name} or not errors.get(name) or shown is not None or trial_events:
            feedback_failures.append(name)
    record("invalid_feedback", not feedback_failures,
           "Each invalid input shows its field error and stays on the form.",
           f"No isolated field error without completion for: {', '.join(feedback_failures)}.")

    errors, shown = submit(form, confirmation, valid, events)
    copy = " ".join(shown.casefold().replace("’", "'").split()) if shown else ""
    confirms = any(
        copy == phrase or copy.startswith((f"{phrase}.", f"{phrase}!"))
        for phrase in brief["confirmation_phrases"]
    )
    record("valid_confirmation", confirms, "Valid input reaches the expected confirmation.",
           f"Valid input was rejected for: {', '.join(errors)}." if errors
           else "Confirmation copy does not describe the expected outcome.")

    successes = events.count("done")
    record("success_once", successes == 1, "One done event was logged.",
           f"Expected one done event; observed {successes}.")
    record("funnel_order", tuple(events) == FUNNEL, "The funnel events occurred in order.",
           f"Expected {' → '.join(FUNNEL)}; observed {' → '.join(events) or '(empty)'}.")
    return result(steps, events)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    parser.add_argument("--brief", default="term_break_rides")
    args = parser.parse_args()
    briefs = json.loads((HERE.parent / "first_version_briefs.json").read_text(encoding="utf-8"))
    brief = next((brief for brief in briefs if brief["id"] == args.brief), None)
    if brief is None:
        parser.error(f"unknown brief: {args.brief}")
    try:
        spec = json.loads(args.page.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    outcome = run(spec, brief)
    print(json.dumps(outcome, indent=2))
    return 0 if outcome["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
