"""Where Plux reads the student's Notebook, without touching its storage (the isolation guard in
tests/test_notebook.py keeps the table out of this package). main.py registers the two functions from notebook.py at
start-up; until then, and in the evals, they read as an empty Notebook."""
from __future__ import annotations

from typing import Callable

_search: Callable[..., dict] | None = None
_context: Callable[..., dict] | None = None


def register(search: Callable[..., dict], context: Callable[..., dict]) -> None:
    global _search, _context
    _search, _context = search, context


def search(student_id: str, query: str, skill_id: str | None, page: dict) -> dict:
    if _search is None:
        return {"found": [], "note": "nothing matching in the student's Notebook"}
    return _search(student_id, query, skill_id, page)


def context(student_id: str, page: dict) -> dict:
    return _context(student_id, page) if _context else {}
