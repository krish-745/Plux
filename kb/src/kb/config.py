from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    kb_data_root: Path | None = None
    kb_work_dir: Path | None = None
    database_url: str = "postgresql://kb:kb@localhost:5432/kb"
    kb_chandra_max_pages: int = 0
    chandra_api_key: str = ""
    kb_llm_daily_cap: int = 1000
    kb_llm_rpm: int = 10
    llm_model: str = ""
    llm_api_key: str = ""
    llm_api_base: str = ""
    embedding_model: str = ""


def get_settings() -> Settings:
    return Settings()
