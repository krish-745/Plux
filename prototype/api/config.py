"""Settings for prototype 1. Everything comes from environment variables (PS section 5).

For a non-Docker run, prototype/.env is read once, without overriding anything already set.
LITELLM_LOCAL_MODEL_COST_MAP is pinned before litellm can be imported anywhere: the price-map
fetch would be an outbound call.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the repo root
PROTO = ROOT / "prototype"

# Settings also load in entry points that do not import the retrieval module.
sys.path.insert(0, str(ROOT / "kb" / "src"))
from kb import vectors as kb_vectors  # noqa: E402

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
    extra_profiles: Path
    onboarding_v: int  # 1: claims set the prior, questions by rising difficulty; 2: grades set the prior, mid-chain questions
    kg_from_pg: bool  # the planner reads the graph from Postgres (pg_graph.py); off falls back to stream 4 files on disk


# The three students the demo walks through, in order: the Board follows them, the student list puts them first, and
# GET /api/demo/students publishes them for the frontend and admin. One place to change them: FUNDA_DEMO_STUDENTS
# (comma-separated ids) overrides the default. N01: Mechanical, software goal; C011: Economics, quant;
# S037: CSE, founder.
DEMO_STUDENTS_DEFAULT = ("N01", "C011", "S037")
DEMO_STUDENTS: tuple[str, ...] = tuple(
    s.strip() for s in os.environ.get("FUNDA_DEMO_STUDENTS", "").split(",") if s.strip()) or DEMO_STUDENTS_DEFAULT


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
        preset=env("P1_PRESET", "confident"),  # Proof-3 (3 Dec); P1_PRESET=d017 switches back
        # the seed: every visible profile in git (evals/students + cohort150, 132 on 6 Dec) (PS section 4 asks for 50 to 100 or more); P1_STUDENTS narrows it
        students=tuple(s for s in env("P1_STUDENTS", "").split(",") if s),
        students_dir=Path(env("P1_STUDENTS_DIR", str(ROOT / "evals" / "students"))),
        extra_profiles=Path(env("P1_EXTRA_PROFILES", str(ROOT / "seed_data" / "student_profiles.json"))),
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


def todos_mode() -> str:
    """The release catalogue is opt-in. Demo data needs a separate, fake-mode opt-in."""
    if _flag("P1_TODOS"):
        return "release"
    if os.environ.get("P1_TODOS") == "demo" and _flag("LLM_FAKE"):
        return "demo"
    return "off"


def external_grounding_enabled() -> bool:
    """External text is excluded from grounding unless explicitly enabled (T220)."""
    return _flag("P1_EXTERNAL_GROUNDING")


@dataclass(frozen=True)
class ChallengeSettings:
    daily_challenge: bool
    stop_line: bool
    ghost_run: bool
    confidence_bet: bool
    confidence_engine: bool
    stop_half: bool


def get_challenge_settings() -> ChallengeSettings:
    return ChallengeSettings(
        daily_challenge=_flag("P1_DAILY_CHALLENGE"),
        stop_line=_flag("P1_STOP_LINE"),
        ghost_run=_flag("P1_GHOST_RUN"),
        confidence_bet=_flag("P1_CONFIDENCE_BET"),
        confidence_engine=_flag("P1_CONFIDENCE_ENGINE"),
        stop_half=_flag("P1_STOP_HALF", "1"),
    )


def studio_enabled() -> bool:
    return _flag("FUNDA_STUDIO")


def sharing_enabled() -> bool:
    """T178: sharing routes are absent unless explicitly enabled."""
    return _flag("FUNDA_SHARING", "0")


def note_uploads_enabled() -> bool:
    """Student Notebook uploads are an opt-in experiment, off unless explicitly enabled."""
    return _flag("FUNDA_NOTE_UPLOADS")


def board_runtime_enabled() -> bool:
    return _flag("FUNDA_BOARD_RUNTIME")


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
        llm_effort_by_call=_effort_map(env("LLM_EFFORT_BY_CALL", "turn=low,side_question=low,reply=low,explain=low,hint=low,route=low,guard=low,rerank=low,onboard_fill=low,memory_extract=low,chat_summarize=low,admin_digest=low,course_draft=low,course_map=low,transcript_read=low,preflight=low")),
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


# ---- the conversation layer (Part 2 §2.5, §2.6, §2.8): every number here is a setting, tuned by evals ----

def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class ChatSettings:
    context_target: int     # CHAT_CONTEXT_TARGET: tokens one conversation call may use, before the model's own limit
    context_window: int     # LLM_CONTEXT_WINDOW: the window when LiteLLM's map doesn't know the model; 0 = unset
    recent_tokens: int      # CHAT_RECENT_TOKENS: recent turns kept word for word
    recent_min_turns: int   # CHAT_RECENT_MIN_TURNS: never fewer than this many
    passage_tokens: int     # CHAT_PASSAGE_TOKENS: retrieved passages or intent facts
    fold_tokens: int        # CHAT_FOLD_TOKENS: compaction runs once this much has left the window unsummarised
    cache_markers: str      # LLM_CACHE_MARKERS: auto | off
    tokenizer: str          # LLM_TOKENIZER: estimate | litellm
    student_daily_cap: int  # LLM_STUDENT_DAILY_CAP: real calls per student per day; 0 = off


def get_chat_settings() -> ChatSettings:
    env = os.environ.get
    return ChatSettings(
        context_target=max(1000, _int_env("CHAT_CONTEXT_TARGET", 50000)),  # 04i §2 (30 Nov): 50K ceiling
        context_window=max(0, _int_env("LLM_CONTEXT_WINDOW", 0)),
        recent_tokens=max(200, _int_env("CHAT_RECENT_TOKENS", 35000)),  # 04i §2: ~35K word for word
        recent_min_turns=max(1, _int_env("CHAT_RECENT_MIN_TURNS", 4)),
        passage_tokens=chat_passage_tokens(),
        fold_tokens=max(200, _int_env("CHAT_FOLD_TOKENS", 10000)),  # 04i §2: fold in ~10K chunks
        cache_markers=(env("LLM_CACHE_MARKERS") or "auto").strip().lower(),
        tokenizer=(env("LLM_TOKENIZER") or "estimate").strip().lower(),
        student_daily_cap=max(0, _int_env("LLM_STUDENT_DAILY_CAP", 0)),
    )


def warn_retired() -> list[str]:
    """Settings this layer retired. Logged once at start (part 1 §1.5)."""
    out = []
    if os.environ.get("CHAT_SUMMARY_TRIGGER"):
        out.append("CHAT_SUMMARY_TRIGGER is set but ignored: compaction now runs on CHAT_FOLD_TOKENS outside the "
                   "recent window (Part 2 §2.6)")
    return out


# ---- memory version 2 retrieval (memory-architecture-v2 §10). Off unless both switches are set. ----

@dataclass(frozen=True)
class MemorySettings:
    embedding_model: str      # EMBEDDING_MODEL: empty means no vectors anywhere (the PS default)
    embedding_dim: int        # EMBEDDING_DIMENSIONS (stream 4's setting), else the older EMBEDDING_DIM
    retrieval: str            # MEMORY_RETRIEVAL: fts | hybrid (hybrid only after the switch-on rule passes)
    embed_timeout_ms: int     # EMBED_TIMEOUT_MS: the waiting-path timeout for the message embedding
    sim_floor: float          # MEMORY_SIM_FLOOR: per model; large@768 measured 0.35 (2 Dec, evals.memory_switch --door)
    dup_cos: float            # MEMORY_DUP_COS: per model; large@768 measured 0.65 (same run). Set in compose
    memory_wait_ms: int       # MEMORY_WAIT_MS: how long memory waits for the message vector before word match (v2 §9)
    embed_daily_cap: int      # LLM_EMBED_DAILY_CAP: 0 = off


def get_memory_settings() -> MemorySettings:
    env = os.environ.get

    def f(name: str, default: float) -> float:
        try:
            return float(env(name, default))
        except ValueError:
            return default

    return MemorySettings(
        embedding_model=(env("EMBEDDING_MODEL") or "").strip(),
        # the size stream 4 settled (EMBEDDING_DIMENSIONS, 768 per E10), so memory's key matches kg_vectors.model
        embedding_dim=max(64, _int_env("EMBEDDING_DIMENSIONS", _int_env("EMBEDDING_DIM", 768))),
        retrieval=(env("MEMORY_RETRIEVAL") or "fts").strip().lower(),
        embed_timeout_ms=kb_vectors.embed_timeout_ms(),  # DECISIONS F3: shared KB and memory embedding budget
        sim_floor=f("MEMORY_SIM_FLOOR", 0.30),
        dup_cos=f("MEMORY_DUP_COS", 0.88),
        memory_wait_ms=max(0, _int_env("MEMORY_WAIT_MS", 150)),
        embed_daily_cap=max(0, _int_env("LLM_EMBED_DAILY_CAP", 5000)),
    )
