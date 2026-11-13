from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    kb_data_root: Path | None = None
    kb_work_dir: Path | None = None
    database_url: str = "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb"  # not localhost: on Windows it tries IPv6 first and stalls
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
