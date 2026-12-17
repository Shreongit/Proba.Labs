import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_settings_reject_placeholder_secret() -> None:
    with pytest.raises(ValidationError, match="non-placeholder SECRET_KEY"):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=False,
            SECRET_KEY="development-only-change-this-secret",
        )


def test_production_settings_reject_debug_mode() -> None:
    with pytest.raises(ValidationError, match="DEBUG=false"):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=True,
            SECRET_KEY="a-production-secret-that-is-at-least-32-bytes",
        )


def test_production_settings_reject_default_storage_credentials() -> None:
    with pytest.raises(ValidationError, match="non-default database and storage"):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=False,
            SECRET_KEY="a-production-secret-that-is-at-least-32-bytes",
            DATABASE_URL="postgresql+psycopg://postgres:secure@db.example/proba",
        )


def test_production_settings_accept_explicit_secure_configuration() -> None:
    settings = Settings(
        _env_file=None,
        APP_ENV="production",
        DEBUG=False,
        SECRET_KEY="a-production-secret-that-is-at-least-32-bytes",
        DATABASE_URL="postgresql+psycopg://proba:secure@db.example/proba",
        STORAGE_ACCESS_KEY="production-access",
        STORAGE_SECRET_KEY="production-secret",
        CORS_ORIGINS=["https://app.example.com"],
    )

    assert settings.is_production
