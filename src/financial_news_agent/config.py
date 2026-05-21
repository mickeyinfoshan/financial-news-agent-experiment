"""Configuration loading for the lean MVP."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentConfig(BaseSettings):
    """Small configuration surface for the current fixture-first implementation."""

    answer_generator: str = Field(
        default="template",
        validation_alias="FINANCIAL_ANSWER_GENERATOR",
    )
    news_provider: str = Field(default="fixture", validation_alias="FINANCIAL_NEWS_PROVIDER")
    news_fixture_path: Path | None = Field(
        default=None,
        validation_alias="FINANCIAL_NEWS_FIXTURE_PATH",
    )
    finnhub_api_key: str | None = Field(default=None, validation_alias="FINNHUB_API_KEY")
    market_data_provider: str = Field(
        default="none",
        validation_alias="FINANCIAL_MARKET_DATA_PROVIDER",
    )
    market_data_fixture_path: Path | None = Field(
        default=None,
        validation_alias="FINANCIAL_MARKET_DATA_FIXTURE_PATH",
    )
    request_timeout_seconds: float = Field(
        default=10.0,
        gt=0,
        validation_alias="FINANCIAL_NEWS_REQUEST_TIMEOUT_SECONDS",
    )

    model_config = SettingsConfigDict(extra="ignore", populate_by_name=True)
