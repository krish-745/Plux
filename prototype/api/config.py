"""Settings for prototype 1. Everything comes from environment variables (PS section 5).

For a non-Docker run, prototype/.env is read once, without overriding anything already set.
LITELLM_LOCAL_MODEL_COST_MAP is pinned before litellm can be imported anywhere: the price-map
fetch would be an outbound call.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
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
        preset=env("P1_PRESET", "d019"),
        # the seed: all 63 synthetic profiles in git (PS section 4 asks for 50 to 100 or more); P1_STUDENTS narrows it
        students=tuple(s for s in env("P1_STUDENTS", "").split(",") if s),
        students_dir=Path(env("P1_STUDENTS_DIR", str(ROOT / "evals" / "students"))),
        onboarding_v=2 if env("P1_ONBOARDING_V", "1") == "2" else 1,  # stays 1 until v2 beats v1 on E1 (I-p11-onboarding-v2)
        kg_from_pg=env("P1_KG_FROM_PG", "1") not in ("", "0", "false", "False"),
    )


# ---- the model door (ported from 6.1-integration professor/config.py; PS section 5: env vars only) ----

EFFORTS = ("low", "medium", "high")


def _effort_map(raw: str) -> dict[str, str]:
    """'route=low,chat_summarize=low' -> {'route': 'low', ...}; unknown efforts are dropped."""
    out: dict[str, str] = {}
    for part in (raw or "").split(","):
        name, _, effort = part.partition("=")
        name, effort = name.strip(), effort.strip().lower()
        if name and effort in EFFORTS:
            out[name] = effort
    return out


def _model_map(raw: str) -> dict[str, str]:
    """'admin_digest=<slug>,route=<slug>' -> {'admin_digest': '<slug>', ...}. A slug may hold '/' and ':', never ','."""
    out: dict[str, str] = {}
    for part in (raw or "").split(","):
        name, _, model = part.partition("=")
        name, model = name.strip(), model.strip()
        if name and model:
            out[name] = model
    return out


def _int_map(raw: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for part in (raw or "").split(","):
        k, _, v = part.partition("=")
        try:
            out[k.strip().lower()] = int(v)
        except ValueError:
            continue
    return out


def _flag(name: str, default: str = "") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class DoorSettings:
    llm_model: str
    llm_models: tuple[str, ...]
    llm_api_key: str
    llm_api_base: str
    llm_fake: bool
    llm_cache: bool
    llm_timeout: float
    llm_max_tokens: int
    llm_max_retries: int
    llm_daily_cap: int
    llm_reasoning_effort: str
    llm_effort_by_call: dict
    llm_send_temperature: bool
    openrouter_data_collection: str
    # Reasoning tokens count against max_tokens and take time, so both grow with the effort.
    max_tokens_by_effort: dict
    timeout_by_effort: dict
    data_dir: Path
    # call type -> model slug (LLM_MODEL_BY_CALL); each must also be in the allowed list (V8 cost routing)
    llm_model_by_call: dict = field(default_factory=dict)

    @property
    def models(self) -> list[str]:
        """The models callers may pick: LLM_MODELS, else LLM_MODEL alone. Never a hard-coded name."""
        out: list[str] = []
        for m in [self.llm_model, *self.llm_models]:
            if m and m not in out:
                out.append(m)
        return out

    def max_tokens_for(self, effort: str | None) -> int:
        return max(self.llm_max_tokens, self.max_tokens_by_effort.get(effort or "", 0))

    def timeout_for(self, effort: str | None) -> float:
        return max(self.llm_timeout, float(self.timeout_by_effort.get(effort or "", 0)))


def get_door_settings() -> DoorSettings:
    env = os.environ.get
    p1 = get_p1_settings()
    effort = (env("LLM_REASONING_EFFORT") or "").strip().lower()
    return DoorSettings(
        llm_model=env("LLM_MODEL") or "",
        llm_models=tuple(m.strip() for m in (env("LLM_MODELS") or "").split(",") if m.strip()),
        llm_api_key=env("LLM_API_KEY") or "",
        llm_api_base=env("LLM_API_BASE") or "",
        llm_fake=_flag("LLM_FAKE"),
        llm_cache=_flag("LLM_CACHE", "1"),
        llm_timeout=p1.llm_timeout_s,
        llm_max_tokens=p1.llm_max_tokens,
        llm_max_retries=int(env("LLM_MAX_RETRIES", "2")),
        llm_daily_cap=int(env("LLM_DAILY_CAP", "500")),
        llm_reasoning_effort=effort if effort in EFFORTS else "",
        llm_effort_by_call=_effort_map(env("LLM_EFFORT_BY_CALL", "route=low,chat_summarize=low,memory_extract=low")),
        llm_model_by_call=_model_map(env("LLM_MODEL_BY_CALL", "")),
        llm_send_temperature=p1.llm_send_temperature,
        openrouter_data_collection=env("OPENROUTER_DATA_COLLECTION", "deny"),
        max_tokens_by_effort=_int_map(env("LLM_MAX_TOKENS_BY_EFFORT", "low=1200,medium=4000,high=8000")),
        timeout_by_effort=_int_map(env("LLM_TIMEOUT_BY_EFFORT", "low=20,medium=45,high=90")),
        data_dir=p1.data_dir,
    )


def chat_passage_tokens() -> int:
    """CHAT_PASSAGE_TOKENS (Part 6 L2): the budget for retrieved note passages in one chat prompt, so RAG never pushes
    out the summary or the recent turns. Proposed 2,000; E6 tunes it."""
    try:
        return max(100, int(os.environ.get("CHAT_PASSAGE_TOKENS", "2000")))
    except ValueError:
        return 2000
