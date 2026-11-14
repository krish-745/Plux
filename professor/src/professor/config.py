"""Settings come from environment variables only (PS section 5). `professor/.env` is read for local runs."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PACKAGE_ROOT = Path(__file__).resolve().parents[2]  # .../professor


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _flag(name: str, default: bool = False) -> bool:
    raw = _env(name)
    return default if raw == "" else raw.lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = _env(name)
    return int(raw) if raw else default


def _list(name: str) -> list[str]:
    return [x.strip() for x in _env(name).split(",") if x.strip()]


@dataclass(frozen=True)
class Settings:
    llm_model: str = ""
    llm_models: list[str] = field(default_factory=list)
    llm_fake: bool = False
    llm_timeout: int = 60
    llm_max_retries: int = 3
    llm_daily_cap: int = 500
    llm_reasoning_effort: str = ""  # low | medium | high | xhigh; empty = the model's default
    # Effort per call type, overriding the default: {"chat_understand": "low"} (LLM_EFFORT_BY_CALL).
    llm_effort_by_call: dict[str, str] = field(default_factory=dict)
    chat_mode: str = "agent"  # agent: Claude-style tool loop; code: the cheaper code-led flow (PROFESSOR_CHAT_MODE)
    llm_api_key: str = ""
    llm_api_base: str = ""
    openrouter_data_collection: str = ""
    data_dir: Path = PACKAGE_ROOT / ".data"
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:5190"])
    kg_dir: Path | None = None  # stream 4's built graph: <kg_dir>/<programme>/out/graph.json
    graph_source: str = "files"  # "postgres" reads the kg_* tables at database_url instead
    database_url: str = ""
    kg_reload_cmd: str = ""  # run by "reset everything" to reload the graph seed into Postgres
    kg_reload_cwd: Path | None = None  # where that command runs (default: the repo root)
    engine_dir: Path | None = None  # repo root that holds engine/ (stream 5); default: the repo root

    @property
    def models(self) -> list[str]:
        """The models callers may pick: LLM_MODELS, else LLM_MODEL alone. Never a hard-coded name."""
        seen: list[str] = []
        for m in [self.llm_model, *self.llm_models]:
            if m and m not in seen:
                seen.append(m)
        return seen


EFFORTS = {"none", "minimal", "low", "medium", "high", "xhigh"}


def _effort_map(raw: str) -> dict[str, str]:
    """"chat_understand=low, chat_plan=low" -> {"chat_understand": "low", "chat_plan": "low"}; bad entries are dropped."""
    out = {}
    for part in raw.split(","):
        name, _, effort = part.partition("=")
        name, effort = name.strip(), effort.strip().lower()
        if name and effort in EFFORTS:
            out[name] = effort
    return out


def load_settings(env_file: Path | None = None) -> Settings:
    # PROFESSOR_ENV_FILE points at a .env elsewhere (a worktree reads the main checkout's key without copying it).
    load_dotenv(env_file or os.environ.get("PROFESSOR_ENV_FILE") or PACKAGE_ROOT / ".env", override=False)
    data_dir = Path(_env("PROFESSOR_DATA_DIR") or ".data")
    if not data_dir.is_absolute():
        data_dir = PACKAGE_ROOT / data_dir
    kg_raw = _env("PROFESSOR_KG_DIR")
    kg_dir = Path(kg_raw) if kg_raw else PACKAGE_ROOT.parent / "kg"
    if not kg_dir.is_absolute():
        kg_dir = PACKAGE_ROOT / kg_dir
    return Settings(
        llm_model=_env("LLM_MODEL"),
        llm_models=_list("LLM_MODELS"),
        llm_fake=_flag("LLM_FAKE"),
        llm_timeout=_int("LLM_TIMEOUT", 60),
        llm_max_retries=_int("LLM_MAX_RETRIES", 3),
        llm_daily_cap=_int("LLM_DAILY_CAP", 500),
        llm_reasoning_effort=_env("LLM_REASONING_EFFORT").lower(),
        llm_effort_by_call=_effort_map(_env("LLM_EFFORT_BY_CALL")),
        chat_mode="code" if _env("PROFESSOR_CHAT_MODE").lower() == "code" else "agent",
        llm_api_key=_env("LLM_API_KEY"),
        llm_api_base=_env("LLM_API_BASE"),
        openrouter_data_collection=_env("OPENROUTER_DATA_COLLECTION"),
        data_dir=data_dir,
        cors_origins=_list("PROFESSOR_CORS_ORIGINS") or ["http://localhost:5190"],
        kg_dir=kg_dir,
        graph_source=(_env("PROFESSOR_GRAPH_SOURCE") or "files").lower(),
        database_url=_env("DATABASE_URL") or "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb",
        kg_reload_cmd=_env("PROFESSOR_KG_RELOAD_CMD"),
        kg_reload_cwd=Path(_env("PROFESSOR_KG_RELOAD_CWD")) if _env("PROFESSOR_KG_RELOAD_CWD") else PACKAGE_ROOT.parent,
        engine_dir=Path(_env("PROFESSOR_ENGINE_DIR")) if _env("PROFESSOR_ENGINE_DIR") else None,
    )


def has_provider_key() -> bool:
    """True when some provider key is set. Only the fact, never the value, leaves this process."""
    return any(_env(k) for k in ("OPENROUTER_API_KEY", "LLM_API_KEY"))
