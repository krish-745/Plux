"""Settings for prototype 1. Everything comes from environment variables (PS section 5).

For a non-Docker run, prototype/.env is read once, without overriding anything already set.
LITELLM_LOCAL_MODEL_COST_MAP is pinned before litellm can be imported anywhere: the price-map
fetch would be an outbound call.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the repo root
PROTO = ROOT / "prototype"

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


_load_dotenv(PROTO / ".env")


@dataclass(frozen=True)
class P1Settings:
    database_url: str
    data_dir: Path
    llm_model: str | None
    llm_timeout_s: float
    llm_max_tokens: int
    llm_reasoning_effort: str | None
    llm_send_temperature: bool
    preset: str
    students: tuple[str, ...]  # empty: every profile in students_dir
    students_dir: Path
    onboarding_v: int  # 1: claims set the prior, questions by rising difficulty; 2: grades set the prior, mid-chain questions
    kg_from_pg: bool  # the planner reads the graph from Postgres (pg_graph.py); off falls back to stream 4 files on disk


def get_p1_settings() -> P1Settings:
    env = os.environ.get
    return P1Settings(
        database_url=env("DATABASE_URL", "postgresql://funda:funda@127.0.0.1:5433/funda"),
        data_dir=Path(env("P1_DATA_DIR", str(PROTO / "data"))),
        llm_model=env("LLM_MODEL") or None,
        llm_timeout_s=float(env("LLM_TIMEOUT_S", "20")),
        llm_max_tokens=int(env("LLM_MAX_TOKENS", "700")),
        llm_reasoning_effort=env("LLM_REASONING_EFFORT") or None,
        llm_send_temperature=env("LLM_SEND_TEMPERATURE", "") not in ("", "0", "false", "False"),
        preset=env("P1_PRESET", "d017"),
        # the seed: all 63 synthetic profiles in git (PS section 4 asks for 50 to 100 or more); P1_STUDENTS narrows it
        students=tuple(s for s in env("P1_STUDENTS", "").split(",") if s),
        students_dir=Path(env("P1_STUDENTS_DIR", str(ROOT / "evals" / "students"))),
        onboarding_v=2 if env("P1_ONBOARDING_V", "1") == "2" else 1,  # stays 1 until v2 beats v1 on E1 (I-p11-onboarding-v2)
        kg_from_pg=env("P1_KG_FROM_PG", "1") not in ("", "0", "false", "False"),
    )
