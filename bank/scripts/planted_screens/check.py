"""Measured checks for the declarative screen format."""

from copy import deepcopy
import re


def luminance(color):
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError("Expected a six-digit RGB color")
    rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def contrast(text_color, surface_color):
    dark, light = sorted((luminance(text_color), luminance(surface_color)))
    return (light + 0.05) / (dark + 0.05)


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def measure(screen, design):
    """Return the result of every check, including checks that passed before."""
    return {
        "contrast": contrast(design["text_color"], design["surface_color"]) >= 4.5,
        "target": min(design["target_size"]) >= 24,
        "grid": all(abs(x - round(x / 8) * 8) <= 1 for x in design["column_starts"]),
        "error_state": has_text(design["error_message"]),
        "primary_action": (
            design["primary_labels"] == [screen["expected_action"]]
        ),
        "system_status": has_text(design["status_message"]),
        "user_control": has_text(design["back_label"]),
    }


def planted_design(screen):
    return deepcopy({**screen["reference"], **screen["planting"]})


def issue_list(screen):
    """The field edits are the construction record. Measurements validate it."""
    field_rules = {
        "text_color": "contrast",
        "target_size": "target",
        "column_starts": "grid",
        "error_message": "error_state",
        "primary_labels": "primary_action",
        "status_message": "system_status",
        "back_label": "user_control",
    }
    return {field_rules[field] for field in screen["planting"]}


def solve(screen):
    return {rule for rule, passed in measure(screen, planted_design(screen)).items() if not passed}


def score_critique(screen, matches):
    expected = issue_list(screen)
    matches = set(matches)
    found = len(matches & expected)
    return {
        "recall": found / len(expected),
        "precision": found / len(matches) if matches else 0.0,
    }


def accepts_fix(screen, design):
    try:
        target = design["target_size"]
        starts = design["column_starts"]
        valid_geometry = (
            len(target) == 2 and len(starts) >= 2
            and all(type(n) is int and n > 0 for n in target)
            and all(type(x) is int and x >= 0 for x in starts)
            and all(left < right for left, right in zip(starts, starts[1:]))
        )
        return valid_geometry and all(measure(screen, design).values())
    except (KeyError, TypeError, ValueError):
        return False
