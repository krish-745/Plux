"""Detect course-like tokens outside the catalogue in a reply."""

import re

from kg.course_facts import is_known

# Graph catalogues use compact codes, optional programme suffixes, and external x_ slugs.
_COURSE_TOKEN = re.compile(r"\b(?:[A-Z]{2,4}[0-9]{2,3}(?:_[A-Z]+)?|(?:[a-z]{3}_)?x_[a-z0-9]+(?:_[a-z0-9]+)*)\b")


def unknown_codes(text: str) -> list[str]:
    return [match.group() for match in _COURSE_TOKEN.finditer(text) if not is_known(match.group())]
