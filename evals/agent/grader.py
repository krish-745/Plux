"""Configuration check for the on-request blind fresh-eyes row."""

import os


def configured() -> bool:
    return bool(os.environ.get("T089_GRADER", "").strip())
