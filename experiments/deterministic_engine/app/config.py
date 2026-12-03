"""Settings come only from environment variables (PS section 5)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# LiteLLM fetches a model-price map from the internet at import time unless told not to.
# The only allowed outbound call is the model provider, so pin it to the bundled copy.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")


def milestones_enabled() -> bool:
    return os.environ.get("FUNDA_MILESTONES") == "1"


@dataclass(frozen=True)
class Settings:
    database_url: str
    seed_dir: Path
    llm_model: str | None
    llm_api_key: str | None
    llm_api_base: str | None
    embedding_model: str | None
    solver_time_limit: float
    cache_dir: Path


def get_settings() -> Settings:
    env = os.environ.get
    return Settings(
        database_url=env("DATABASE_URL", f"sqlite:///{ROOT / 'funda.db'}"),
        seed_dir=Path(env("SEED_DIR", str(ROOT / "seed"))),
        llm_model=env("LLM_MODEL") or None,
        llm_api_key=env("LLM_API_KEY") or None,
        llm_api_base=env("LLM_API_BASE") or None,
        embedding_model=env("EMBEDDING_MODEL") or None,
        solver_time_limit=float(env("SOLVER_DETERMINISTIC_TIME", "10")),
        cache_dir=Path(env("CACHE_DIR", str(ROOT / "data" / "cache"))),
    )
