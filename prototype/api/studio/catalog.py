"""An image-packaged slice of published briefs. Expose briefs without reference keys."""

from dataclasses import dataclass
import json
from pathlib import Path

from prototype.api.studio.marking import Criterion


@dataclass(frozen=True)
class Task:
    id: str
    kind: str
    workspace: str
    title: str
    brief: str
    reference: tuple[Criterion, ...]
    word_limit: int | None = None
    prep_skills: tuple[str, ...] = ()

    def public(self) -> dict:
        return {"id": self.id, "kind": self.kind, "workspace": self.workspace,
                "title": self.title, "brief": self.brief, "word_limit": self.word_limit}


def _load() -> dict[str, Task]:
    source = Path(__file__).with_name("catalog.json")
    tasks = {}
    for row in json.loads(source.read_text(encoding="utf-8")):
        reference = tuple(Criterion(key, tuple(values)) for key, values in row.pop("reference").items())
        prep_skills = tuple(row.pop("prep_skills", ()))
        task = Task(**row, reference=reference, prep_skills=prep_skills)
        tasks[task.id] = task
    return tasks


TASKS = _load()
