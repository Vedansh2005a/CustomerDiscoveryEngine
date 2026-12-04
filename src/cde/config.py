"""Configuration. All secrets come from environment variables; nothing is hardcoded."""
from __future__ import annotations

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CDE_", extra="ignore", populate_by_name=True)

    # providers (pluggable)
    llm_provider: str = "none"          # none | anthropic | openai
    llm_model: str = ""
    research_provider: str = "local_corpus"  # local_corpus | tavily
    corpus_dir: str = "data/evidence"

    # credentials: read from the standard, un-prefixed variable names
    anthropic_api_key: str | None = Field(default=None, validation_alias=AliasChoices("ANTHROPIC_API_KEY", "CDE_ANTHROPIC_API_KEY"))
    openai_api_key: str | None = Field(default=None, validation_alias=AliasChoices("OPENAI_API_KEY", "CDE_OPENAI_API_KEY"))
    tavily_api_key: str | None = Field(default=None, validation_alias=AliasChoices("TAVILY_API_KEY", "CDE_TAVILY_API_KEY"))
    database_url: str = Field(default="sqlite:///data/cde.db", validation_alias=AliasChoices("DATABASE_URL", "CDE_DATABASE_URL"))

    # workflow control
    runs_dir: str = "runs"
    default_max_retries: int = 2        # retries after the first attempt
    max_retries: dict[str, int] = Field(default_factory=dict)  # per-stage override, e.g. {"research": 3}
    review_error_retries: int = 2       # re-runs of a reviewer that itself crashed
    max_bda_cycles: int = 3
    max_final_review_reworks: int = 1
    max_claims_per_topic: int = 6
    stale_days: int = 365

    # optional cost model (USD per 1M tokens) for estimates; 0 means "unknown"
    price_in_per_mtok: float = 0.0
    price_out_per_mtok: float = 0.0

    def retries_for(self, stage: str) -> int:
        return self.max_retries.get(stage, self.default_max_retries)
