"""Flask configuration classes."""

import os
import re

_POSTGRES_SCHEMES = re.compile(
    r"^(postgres|postgresql)(\+psycopg2?)?://", re.IGNORECASE
)


def _normalize_db_url(url: str) -> str:
    """Normalize a PostgreSQL database URL to use the psycopg3 driver.

    Rewrites any ``postgres://``, ``postgresql://``, or
    ``postgresql+psycopg2://`` scheme to ``postgresql+psycopg://`` so that
    SQLAlchemy always uses the psycopg3 driver.  Non-PostgreSQL URLs (e.g.
    SQLite) are returned unchanged.
    """
    return _POSTGRES_SCHEMES.sub("postgresql+psycopg://", url)


def _env_bool(var: str, default: bool) -> bool:
    """Return the boolean value of an environment variable.

    Treats the strings ``"true"``, ``"1"``, and ``"yes"`` (case-insensitive)
    as ``True``; everything else as ``False``.  Falls back to *default* when
    the variable is not set.
    """
    raw = os.environ.get(var)
    if raw is None:
        return default
    return raw.lower() in ("true", "1", "yes")


class BaseConfig:
    """Base configuration with common settings."""

    # Well-known insecure default; _validate_secret_key rejects it outside
    # development/testing so a production deployment cannot boot with it.
    INSECURE_DEFAULT_SECRET_KEY = (
        "change-me-in-production-this-default-is-not-secure-at-all-64ch"
    )

    SECRET_KEY = os.environ.get("SECRET_KEY", INSECURE_DEFAULT_SECRET_KEY)
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.environ.get("DATABASE_URL", "sqlite:///template.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }
    # AUTH_PROVIDER: "oauth" (generic OIDC/OAuth2 provider), or "local"
    # (development).
    AUTH_PROVIDER = os.environ.get("AUTH_PROVIDER", "oauth")
    OIDC_ISSUER = os.environ.get("OIDC_ISSUER", "")
    OAUTH_CLIENT_ID = os.environ.get("OAUTH_CLIENT_ID", "")
    OAUTH_AUDIENCE = os.environ.get("OAUTH_AUDIENCE", "")
    TEMPLATE_URL = os.environ.get("TEMPLATE_URL", "").rstrip("/")
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:5173")
    RATELIMIT_DEFAULT = "100 per minute"
    # Explicit so each app's config carries its own value: flask-limiter's
    # init_app does config.setdefault(RATELIMIT_ENABLED, self.enabled) against
    # the shared Limiter singleton, whose enabled flag is mutated by whichever
    # app initialized it first (e.g. the module-level dev app in tests).
    RATELIMIT_ENABLED = True
    METRICS_ENDPOINT_ENABLED = _env_bool("METRICS_ENDPOINT_ENABLED", default=True)
    TALISMAN_DISABLED = False
    DEBUG = False
    TESTING = False
    SERVER_TIMING_ENABLED = _env_bool("SERVER_TIMING_ENABLED", default=False)


class DevelopmentConfig(BaseConfig):
    """Development configuration."""

    DEBUG = True
    TESTING = False
    TALISMAN_DISABLED = True
    RATELIMIT_ENABLED = False
    # Default to local auth in development so no env var is needed
    AUTH_PROVIDER = "local"
    # Enable server timing in development by default for easy debugging.
    # Override with SERVER_TIMING_ENABLED=false to disable.
    SERVER_TIMING_ENABLED = _env_bool("SERVER_TIMING_ENABLED", default=True)


class TestingConfig(BaseConfig):
    """Testing configuration."""

    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    RATELIMIT_ENABLED = False
    TALISMAN_DISABLED = True
    AUTH_PROVIDER = "local"
    # Predictable issuer/audience for tests exercising the OAuth code path or
    # the CSP builder.
    OIDC_ISSUER = "https://idp.example.com/application/o/test"
    OAUTH_AUDIENCE = "test-audience"
    OAUTH_CLIENT_ID = "test-client-id"


class ProductionConfig(BaseConfig):
    """Production configuration."""

    DEBUG = False
    TESTING = False
    TALISMAN_DISABLED = False


config = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    # Fail closed: an unset FLASK_ENV must not silently give a production
    # deployment DEBUG=True, Talisman disabled and rate limiting off.
    # Local development always sets FLASK_ENV=development (see .env.example,
    # docker-compose.dev.yml and the Makefile).
    "default": ProductionConfig,
}
