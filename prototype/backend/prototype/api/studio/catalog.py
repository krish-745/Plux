"""An image-packaged slice of published briefs. Expose briefs without reference keys."""

from dataclasses import dataclass
import json
from pathlib import Path

from prototype.api.config import ROOT
from prototype.api.quant_mock import _scenarios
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
    modality: str | None = None
    key: str | None = None
    prep_skills: tuple[str, ...] = ()

    def public(self) -> dict:
        public = {"id": self.id, "kind": self.kind, "workspace": self.workspace,
                "title": self.title, "brief": self.brief, "word_limit": self.word_limit}
        if self.modality:
            public["modality"] = self.modality
        return public


def _load() -> dict[str, Task]:
    source = Path(__file__).with_name("catalog.json")
    tasks = {}
    for row in json.loads(source.read_text(encoding="utf-8")):
        reference = tuple(Criterion(key, tuple(values)) for key, values in row.pop("reference").items())
        prep_skills = tuple(row.pop("prep_skills", ()))
        task = Task(**row, reference=reference, prep_skills=prep_skills)
        tasks[task.id] = task
    for number, title in enumerate(_scenarios(), 1):
        task = Task(f"quant_market_{number:02d}", "market_making", "game", title,
                    "Quote a two-sided market, adapting the spread and midpoint as orders fill.", (), modality="M20")
        tasks[task.id] = task
    path = ROOT / "bank" / "out" / "proof_problems.jsonl"
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        row = json.loads(line)
        rubric = tuple(Criterion(step["step"], (step["step"],)) for step in row["rubric"])
        task = Task(row["id"], "proof_problem", "pad", f"Quant proof problem {number}",
                    row["question_text"], rubric, modality="M22", key=row["answer"])
        tasks[task.id] = task
    return tasks


TASKS = _load()
