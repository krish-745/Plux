from __future__ import annotations

import json
import re
from pathlib import Path

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.llm.client import FakeLLM
from app.models import Course, CourseSkill
from app.tagging import run_tagging

VOCAB = ["graph", "sql", "query", "cloud", "container", "test", "design", "user", "metric", "probability"]


def bow(text: str) -> list[float]:
    words = re.findall(r"[a-z]+", text.lower())
    return [float(sum(w.startswith(v) for w in words)) + 0.01 for v in VOCAB]


def picker(system: str, user: str) -> str:
    cands = re.findall(r"^(S-[A-Z-]+):", user, re.M)
    return json.dumps({"picks": [{"skill_id": cands[0], "confidence": 0.9}]})


def auto_rows(engine: Engine) -> list[tuple[str, str, float]]:
    with Session(engine) as s:
        rows = s.scalars(select(CourseSkill).where(CourseSkill.tag_source == "auto").order_by(
            CourseSkill.course_code, CourseSkill.skill_id))
        return [(r.course_code, r.skill_id, r.confidence) for r in rows]


def add_untagged_course(engine: Engine) -> None:
    with Session(engine) as s:
        s.add(Course(code="CS399", title="Graph databases", credits=3, weekly_hours=4,
                     description="Graph queries and SQL comparison"))
        s.commit()


def test_tagging_is_idempotent_and_cached(engine: Engine, tmp_path: Path) -> None:
    add_untagged_course(engine)
    cache = tmp_path / "tags.json"
    llm = FakeLLM(json_reply=picker, embedder=bow)
    run_tagging(engine, llm, cache_path=cache)
    first = auto_rows(engine)
    calls = len(llm.calls)
    run_tagging(engine, llm, cache_path=cache)
    assert auto_rows(engine) == first
    assert len(llm.calls) == calls  # second run served entirely from cache
    assert any(code == "CS399" for code, _, _ in first)


def test_manual_and_rejected_tags_win(engine: Engine, tmp_path: Path) -> None:
    add_untagged_course(engine)
    llm = FakeLLM(json_reply=picker, embedder=bow)
    run_tagging(engine, llm, cache_path=tmp_path / "t.json")
    picked = [r for r in auto_rows(engine) if r[0] == "CS399"][0][1]
    with Session(engine) as s:
        row = s.get(CourseSkill, ("CS399", picked))
        row.tag_source, row.confidence = "rejected", 0.0
        s.commit()
    run_tagging(engine, llm, cache_path=tmp_path / "t.json")
    with Session(engine) as s:
        assert s.get(CourseSkill, ("CS399", picked)).tag_source == "rejected"


def test_keyword_fallback_without_models(engine: Engine, tmp_path: Path) -> None:
    add_untagged_course(engine)
    stats = run_tagging(engine, None, use_llm=False, cache_path=tmp_path / "k.json")
    assert stats["items"] > 0
    with Session(engine) as s:
        seeded = s.get(CourseSkill, ("CS201", "S-GRAPH"))
        assert seeded.tag_source == "seed"  # seed rows are never touched
