"""Configuration loading for the lean MVP."""

from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseModel):
    """Structured configuration for the OpenAI SDK provider."""

    provider: str = "openai"
    model: str = "gpt-4o-mini"
    api_key_env_var: str = "FINANCIAL_LLM_API_KEY"
    base_url: str | None = "https://api.openai.com/v1"
    timeout_seconds: float = Field(default=30.0, gt=0)
    latency_target_seconds: float = Field(default=10.0, gt=0)
    max_retries: int = Field(default=2, ge=0)
    failure_threshold: int = Field(default=3, gt=0)
    cooldown_seconds: float = Field(default=3600.0, gt=0)
    prompt_version: str = "llm_answer_v2"
    max_evidence_chars: int = Field(default=12000, gt=0)
    max_excerpt_chars: int = Field(default=800, gt=0)
    max_answer_chars: int = Field(default=2400, gt=0)


class AgentConfig(BaseSettings):
    """Small configuration surface for the current fixture-first implementation."""

    answer_generator: str = Field(
        default="llm",
        validation_alias="FINANCIAL_ANSWER_GENERATOR",
    )
    news_provider: str = Field(default="fixture", validation_alias="FINANCIAL_NEWS_PROVIDER")
    news_fixture_path: Path | None = Field(
        default=None,
        validation_alias="FINANCIAL_NEWS_FIXTURE_PATH",
    )
    finnhub_api_key: str | None = Field(default=None, validation_alias="FINNHUB_API_KEY")
    marketaux_api_key: str | None = Field(default=None, validation_alias="MARKETAUX_API_KEY")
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
    llm_provider: str = Field(
        default="openai",
        validation_alias="FINANCIAL_LLM_PROVIDER",
    )
    llm_model: str = Field(
        default="gpt-4o-mini",
        validation_alias="FINANCIAL_LLM_MODEL",
    )
    llm_api_key_env_var: str = Field(
        default="FINANCIAL_LLM_API_KEY",
        validation_alias="FINANCIAL_LLM_API_KEY_ENV_VAR",
    )
    llm_base_url: str | None = Field(
        default="https://api.openai.com/v1",
        validation_alias="FINANCIAL_LLM_BASE_URL",
    )
    llm_timeout_seconds: float = Field(
        default=30.0,
        gt=0,
        validation_alias="FINANCIAL_LLM_TIMEOUT_SECONDS",
    )
    llm_latency_target_seconds: float = Field(
        default=10.0,
        gt=0,
        validation_alias="FINANCIAL_LLM_LATENCY_TARGET_SECONDS",
    )
    llm_max_retries: int = Field(
        default=2,
        ge=0,
        validation_alias="FINANCIAL_LLM_MAX_RETRIES",
    )
    llm_failure_threshold: int = Field(
        default=3,
        gt=0,
        validation_alias="FINANCIAL_LLM_FAILURE_THRESHOLD",
    )
    llm_cooldown_seconds: float = Field(
        default=3600.0,
        gt=0,
        validation_alias="FINANCIAL_LLM_COOLDOWN_SECONDS",
    )
    llm_prompt_version: str = Field(
        default="llm_answer_v2",
        validation_alias="FINANCIAL_LLM_PROMPT_VERSION",
    )
    llm_max_evidence_chars: int = Field(
        default=12000,
        gt=0,
        validation_alias="FINANCIAL_LLM_MAX_EVIDENCE_CHARS",
    )
    llm_max_excerpt_chars: int = Field(
        default=800,
        gt=0,
        validation_alias="FINANCIAL_LLM_MAX_EXCERPT_CHARS",
    )
    llm_max_answer_chars: int = Field(
        default=2400,
        gt=0,
        validation_alias="FINANCIAL_LLM_MAX_ANSWER_CHARS",
    )

    model_config = SettingsConfigDict(extra="ignore", populate_by_name=True)

    @property
    def llm_config(self) -> LLMConfig:
        return LLMConfig(
            provider=self.llm_provider,
            model=self.llm_model,
            api_key_env_var=self.llm_api_key_env_var,
            base_url=self.llm_base_url,
            timeout_seconds=self.llm_timeout_seconds,
            latency_target_seconds=self.llm_latency_target_seconds,
            max_retries=self.llm_max_retries,
            failure_threshold=self.llm_failure_threshold,
            cooldown_seconds=self.llm_cooldown_seconds,
            prompt_version=self.llm_prompt_version,
            max_evidence_chars=self.llm_max_evidence_chars,
            max_excerpt_chars=self.llm_max_excerpt_chars,
            max_answer_chars=self.llm_max_answer_chars,
        )
