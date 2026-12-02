"""Application settings. Secrets are read from env, never logged."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://app_runtime@localhost/patchpilot"
    redis_url: str = "redis://localhost:6379/0"
    oidc_issuer: str = ""
    oidc_audience: str = ""
    kms_key_id: str = ""
    object_storage_endpoint: str = ""
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    primary_model: str = "gpt-6.2-sol"
    fallback_model: str = "claude-sonnet-5-5"
    max_cost_usd: float = 5.00

    def redacted(self) -> dict[str, str]:
        """Non-secret view for diagnostics."""
        return {
            "oidc_issuer": self.oidc_issuer,
            "primary_model": self.primary_model,
            "fallback_model": self.fallback_model,
            "max_cost_usd": str(self.max_cost_usd),
        }


def get_settings() -> Settings:
    return Settings()
