"""
Configuration for Ortho Review UI.

GOVERNANCE:
- Stateless UI configuration
- No ML/AI settings
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # Ingestion service URL
    ingestion_service_url: str = (
        "https://orthoevidenceingestion-production.up.railway.app"
    )

    # Default reviewer for demo
    default_reviewer: str = "demo_reviewer"

    model_config = {
        "env_prefix": "REVIEW_UI_",
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


# Singleton settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get cached settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# Valid claim types (from ingestion service)
CLAIM_TYPES = [
    "intervention_effect",
    "diagnostic_accuracy",
    "prognostic_factor",
    "risk_factor",
    "epidemiology",
]
