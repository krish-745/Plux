from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    kb_data_root: Path | None = None
    kb_work_dir: Path | None = None
    database_url: str = "postgresql://kb:kb@localhost:5432/kb"
    kb_chandra_max_pages: int = 0  # -1 = unlimited, 0 = none
    chandra_api_key: str = ""  # legacy; prefer KB_DATALAB_KEY_FILE so the key can be swapped mid-run
    kb_datalab_key_file: Path | None = None
    kb_ocr_route: str = "d002"  # "all" = every scanned page to Datalab (D007)
    kb_ocr_mode: str = "fast"  # Datalab mode for route=all (spike 2026-11-12: fast describes figures at 0.133c/page)
    kb_ocr_extras: str = ""
    kb_ocr_chunk: int = 25  # pages per request for route=all
    kb_ocr_out_dir: Path | None = None  # readable .md export; default <work>/md
    kb_ocr_depts: str = ""  # e.g. "CS,ME,HS"; empty = all departments
    kb_more_root: Path | None = None  # extra B.Tech material for `kb ocr more`; default <data root>/Moreeee Data
    kb_llm_daily_cap: int = 1000
    kb_llm_rpm: int = 10
    llm_model: str = ""
    llm_api_key: str = ""
    llm_api_base: str = ""
    embedding_model: str = ""


def get_settings() -> Settings:
    return Settings()
