"""Reset: back to the fresh starting state.

Two scopes:
- "students": wipe student data (progress, plans, facts). Nothing to wipe yet: student tables arrive with the
  engine and memory work, and register a step here.
- "everything": "students" plus the lab's call log and cache, and a reload of stream 4's graph (its files,
  or its seed into Postgres).
  The graph is built offline and only reloaded, never rebuilt.

References are kept unless the caller asks to clear them, so results can still be compared after a reset.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .store import Store


@dataclass(frozen=True)
class ResetStep:
    name: str
    scope: str  # "students" | "everything"
    run: Callable[[], int]  # returns how many rows or items it removed or reloaded


def default_steps(store: Store, graph=None, students=None) -> list[ResetStep]:
    steps = [
        ResetStep("model call log", "everything", store.wipe_calls),
        ResetStep("model answer cache", "everything", store.wipe_cache),
    ]
    if students is not None:
        steps.insert(0, ResetStep("students (profiles, evidence, checks, plans, conversations)", "students", students.wipe))
    if graph is not None:
        name = "graph reloaded from seed (nodes)" if hasattr(graph, "reload_from_seed") else "graph reloaded from files (nodes)"
        steps.append(ResetStep(name, "everything", lambda: _reload(graph)))
    return steps


def _reload(graph) -> int:
    info = graph.reload_from_seed() if hasattr(graph, "reload_from_seed") else graph.load()
    return sum(sum(p["counts"].values()) for p in info["programmes"])


def run_reset(steps: list[ResetStep], store: Store, scope: str, clear_references: bool) -> dict:
    if scope not in {"students", "everything"}:
        raise ValueError("scope must be 'students' or 'everything'")
    wanted = {"students"} if scope == "students" else {"students", "everything"}
    done = [{"step": s.name, "count": s.run()} for s in steps if s.scope in wanted]
    if clear_references:
        done.append({"step": "references", "count": store.clear_references()})
    note = None
    if scope == "students" and not any(s.scope == "students" for s in steps):
        note = "No student data exists yet. Student tables arrive with the engine and memory work."
    return {"scope": scope, "done": done, "references_kept": not clear_references, "note": note}
