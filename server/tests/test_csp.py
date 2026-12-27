"""Tests for Content Security Policy headers."""

import pytest

from server import create_app


@pytest.fixture()
def prod_app(monkeypatch):
    """Create a production-like Flask app with Talisman enabled."""
    # Set a real SECRET_KEY before creation so the fail-closed production
    # validation (insecure default / too-short key) does not fire.
    monkeypatch.setattr("server.config.ProductionConfig.SECRET_KEY", "a" * 64)
    app = create_app("production")
    return app


@pytest.fixture()
def prod_client(prod_app):
    """Test client for the production-like app."""
    return prod_app.test_client()


def _parse_csp(response) -> dict[str, str]:
    """Parse the Content-Security-Policy header into a directive → value dict."""
    raw = response.headers.get("Content-Security-Policy", "")
    directives: dict[str, str] = {}
    for part in raw.split(";"):
        part = part.strip()
        if not part:
            continue
        tokens = part.split(None, 1)
        name = tokens[0]
        value = tokens[1] if len(tokens) > 1 else ""
        directives[name] = value
    return directives


def test_csp_header_present(prod_client):
    """The Content-Security-Policy header must be present in production."""
    response = prod_client.get("/api/health")
    assert "Content-Security-Policy" in response.headers


def test_csp_allows_inline_styles_for_heroui(prod_client):
    """style-src must allow 'unsafe-inline' because HeroUI injects <style> elements."""
    response = prod_client.get("/api/health")
    directives = _parse_csp(response)
    tokens = directives.get("style-src", "").split()
    assert "'unsafe-inline'" in tokens


def test_csp_allows_iconify_sources(prod_client):
    """connect-src must allow the iconify APIs used by @iconify/react."""
    response = prod_client.get("/api/health")
    directives = _parse_csp(response)
    tokens = directives.get("connect-src", "").split()
    assert "https://api.iconify.design" in tokens


def test_csp_includes_oidc_provider_origin_when_configured(monkeypatch):
    """connect-src gains the configured OIDC provider origin (silent renew iframe)."""
    monkeypatch.setattr("server.config.ProductionConfig.SECRET_KEY", "a" * 64)
    monkeypatch.setenv("OIDC_ISSUER", "https://idp.example.com/application/o/test")
    app = create_app("production")
    client = app.test_client()
    response = client.get("/api/health")
    directives = _parse_csp(response)
    tokens = directives.get("connect-src", "").split()
    assert "https://idp.example.com" in tokens
