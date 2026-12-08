import os

from pydantic_settings import BaseSettings
from pydantic import ConfigDict, field_validator


def _is_production() -> bool:
    """Production is signalled explicitly via ENVIRONMENT=production, or implicitly
    by an APP_URL that is not localhost. Tests and local dev stay in 'development'."""
    if os.environ.get("ENVIRONMENT", "").lower() == "production":
        return True
    app_url = os.environ.get("APP_URL", "http://localhost:3000")
    return "localhost" not in app_url and "127.0.0.1" not in app_url


# Sentinel default values that must never be used in production.
_DEFAULT_JWT_SECRET = "dev-secret-change-in-production"
_DEFAULT_ENCRYPTION_KEY = "3LwTYLH33OucOG-GDtHK3-hcWwdQgVcEDvkLIa3v1PQ="


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env")

    environment: str = "development"

    database_url: str = "sqlite:///./createthrough.db"
    jwt_secret: str = _DEFAULT_JWT_SECRET
    # Shortened from 7 days. Long-lived access tokens with no revocation are a risk;
    # 60 minutes is a sane default until refresh-token rotation is added.
    jwt_expire_minutes: int = 60

    # Dedicated secret for signing OAuth `state` so it is not coupled to the JWT
    # signing key. Falls back to jwt_secret in dev for backward compatibility.
    oauth_state_secret: str = ""

    # Minimum accepted password length on signup. 12+ recommended for production.
    min_password_length: int = 8

    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_premium_price_id: str = ""
    stripe_team_price_id: str = ""

    resend_api_key: str = ""
    # Sender for transactional email. The domain must be verified in Resend.
    email_from: str = "CreateThrough <noreply@createthrough.com>"
    app_url: str = "http://localhost:3000"
    api_url: str = "http://localhost:8000"

    # Comma-separated list of allowed browser origins. Defaults to app_url.
    cors_origins: str = ""

    # Optional Sentry DSN for error monitoring in production.
    sentry_dsn: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""

    encryption_key: str = _DEFAULT_ENCRYPTION_KEY
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    # Meta retires Graph API versions on a rolling schedule — check the changelog
    # before app review and bump this rather than editing call sites.
    instagram_api_version: str = "v21.0"
    instagram_client_id: str = ""
    instagram_client_secret: str = ""
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    redis_url: str = "redis://localhost:6379/0"

    anthropic_api_key: str = ""

    @property
    def state_signing_secret(self) -> str:
        return self.oauth_state_secret or self.jwt_secret

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins:
            return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        # Dev convenience: allow the configured app plus common local ports.
        origins = [self.app_url]
        if not _is_production():
            origins += [
                "http://localhost:3000",
                "http://localhost:3001",
                "http://localhost:3002",
                "http://localhost:3003",
            ]
        return list(dict.fromkeys(origins))

    @field_validator("jwt_secret")
    @classmethod
    def jwt_secret_must_be_strong(cls, v: str) -> str:
        if _is_production() and (v == _DEFAULT_JWT_SECRET or len(v) < 32):
            raise ValueError(
                "JWT_SECRET must be a strong random value (min 32 chars) in production"
            )
        return v

    @field_validator("encryption_key")
    @classmethod
    def encryption_key_must_be_set_in_prod(cls, v: str) -> str:
        if _is_production() and (not v or v == _DEFAULT_ENCRYPTION_KEY):
            raise ValueError(
                "ENCRYPTION_KEY must be a unique per-environment Fernet key in production"
            )
        return v

    @field_validator("anthropic_api_key")
    @classmethod
    def anthropic_key_required_in_prod(cls, v: str) -> str:
        if _is_production() and not v:
            raise ValueError("ANTHROPIC_API_KEY must be set in production")
        return v

    @field_validator("stripe_webhook_secret")
    @classmethod
    def stripe_webhook_secret_required_in_prod(cls, v: str) -> str:
        if _is_production() and not v:
            raise ValueError("STRIPE_WEBHOOK_SECRET must be set in production")
        return v


settings = Settings()
