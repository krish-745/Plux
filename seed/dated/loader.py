"""Offline source for dated planner and to-do candidates (T194)."""

from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, ValidationError, model_validator

DATA_DIR = Path(__file__).resolve().parent
NOT_PUBLISHED = "not published"
RowId = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
GoalId = Annotated[str, StringConstraints(pattern=r"^goal_[a-z0-9]+(?:_[a-z0-9]+)*$")]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class DatedRow(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    id: RowId
    kind: Literal[
        "exam", "scholarship", "fellowship", "open_source", "hackathon", "internship",
        "research", "platform", "project",
    ]
    title: Label
    # Existing callers can still read rows that predate catalog goal links.
    goal_ids: Annotated[tuple[GoalId, ...], Field(min_length=1)] = ()
    date_kind: Literal["event", "application_window", "application_deadline"]
    status: Literal["published", "not_published"]
    valid_from: date | None
    valid_to: date | None
    published_by: Label
    source_url: HttpUrl
    eligibility: Label
    eligibility_url: HttpUrl | None = None
    last_checked: date
    refresh_days: Annotated[int, Field(ge=1, le=90)]
    verified_by: Label | None
    demo: bool

    @model_validator(mode="after")
    def check_date_range(self) -> "DatedRow":
        if self.status == "not_published":
            if self.valid_from is not None or self.valid_to is not None:
                raise ValueError("unpublished rows must omit both dates")
            return self
        if self.valid_from is None or self.valid_to is None:
            raise ValueError("published rows require both date bounds")
        if self.valid_from > self.valid_to:
            raise ValueError("valid_from must be on or before valid_to")
        if self.date_kind == "application_deadline" and self.valid_from != self.valid_to:
            raise ValueError("an application deadline is a single date")
        return self

    def is_releasable(self, *, as_of: date) -> bool:
        return (
            self.verified_by is not None
            and not self.demo
            and self.status == "published"
            and self.valid_to is not None
            and as_of <= self.valid_to
            and 0 <= (as_of - self.last_checked).days <= self.refresh_days
        )


def load_review_rows(directory: Path = DATA_DIR) -> tuple[DatedRow, ...]:
    """Read the checked-in catalog for human review, including withheld rows."""
    files = sorted(directory.glob("*.jsonl"))
    if not files:
        raise FileNotFoundError(f"no dated seed files in {directory}")

    rows: dict[str, DatedRow] = {}
    for path in files:
        with path.open(encoding="utf-8") as source:
            for line_number, line in enumerate(source, start=1):
                if not line.strip():
                    continue
                try:
                    row = DatedRow.model_validate_json(line)
                except ValidationError as exc:
                    raise ValueError(f"{path}:{line_number}: {exc}") from exc
                if row.id in rows:
                    raise ValueError(f"{path}:{line_number}: duplicate dated row ID {row.id}")
                rows[row.id] = row
    return tuple(rows.values())


def load_release_rows(*, as_of: date, directory: Path = DATA_DIR) -> tuple[DatedRow, ...]:
    """Return fresh, human-verified dates. Callers still apply student eligibility."""
    return tuple(row for row in load_review_rows(directory) if row.is_releasable(as_of=as_of))


def schedule_for(
    row_id: str, *, as_of: date, directory: Path = DATA_DIR
) -> DatedRow | Literal["not published"]:
    """Look up one released date or return the student-facing fallback."""
    return next(
        (row for row in load_release_rows(as_of=as_of, directory=directory) if row.id == row_id),
        NOT_PUBLISHED,
    )
