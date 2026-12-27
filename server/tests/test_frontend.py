"""Tests for frontend SPA routing."""

import os

import pytest


@pytest.fixture()
def dist_dir(app, tmp_path, monkeypatch):
    """Create a temporary dist directory simulating a built frontend.

    Sets app.root_path so that the serve_frontend route finds the temp
    ``client/dist`` directory at ``../client/dist`` relative to root_path.
    """
    server_dir = tmp_path / "server"
    dist = tmp_path / "client" / "dist"
    assets = dist / "assets"

    server_dir.mkdir()
    dist.mkdir(parents=True)
    assets.mkdir()

    (dist / "index.html").write_text("<html><body>SPA</body></html>")
    (assets / "app.js").write_text("console.log('app')")

    monkeypatch.setattr(app, "root_path", str(server_dir))
    return dist


def test_root_serves_index(client, dist_dir):
    """GET / should serve index.html."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"SPA" in response.data


def test_spa_route_serves_index(client, dist_dir):
    """GET /login should serve index.html (SPA client-side route)."""
    response = client.get("/login")
    assert response.status_code == 200
    assert b"SPA" in response.data


def test_nested_spa_route_serves_index(client, dist_dir):
    """GET /notes/123 should serve index.html (nested SPA route)."""
    response = client.get("/notes/123")
    assert response.status_code == 200
    assert b"SPA" in response.data


def test_static_asset_served_directly(client, dist_dir):
    """Static assets that exist in dist should be served directly."""
    response = client.get("/assets/app.js")
    assert response.status_code == 200
    assert b"console.log" in response.data


def test_hashed_asset_immutable_cache(client, dist_dir):
    """Assets in assets/ are fingerprinted, so they get immutable caching."""
    response = client.get("/assets/app.js")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == ("public, max-age=31536000, immutable")


def test_non_hashed_asset_short_cache(client, dist_dir):
    """Non-fingerprinted files get a short, non-indefinite cache."""
    (dist_dir / "icon.svg").write_text("<svg></svg>")

    response = client.get("/icon.svg")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "public, max-age=3600"


def test_index_html_no_cache(client, dist_dir):
    """index.html must be revalidated so deployments take effect."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-cache"

    response = client.get("/login")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-cache"


def test_frontend_not_built_returns_error(client, tmp_path, monkeypatch):
    """GET / when the frontend dist directory is absent should return 404."""
    server_dir = tmp_path / "empty_server"
    server_dir.mkdir()
    monkeypatch.setattr(client.application, "root_path", str(server_dir))

    response = client.get("/")
    assert response.status_code == 404
    data = response.get_json()
    assert "error" in data


def test_api_routes_not_intercepted_by_frontend(client, dist_dir):
    """API routes should be handled by their blueprints, not serve_frontend."""
    response = client.get("/api/health")
    # The health endpoint returns 200 regardless of dist_dir
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"


def test_no_conflicting_static_route(app):
    """The built-in Flask static route must not shadow the SPA catch-all.

    When static_folder=None is set on the Flask app, Flask does not register
    the /<path:filename> static endpoint, preventing it from intercepting SPA
    routes before serve_frontend can handle them.
    """
    endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
    assert "static" not in endpoints, (
        "Flask's built-in 'static' endpoint is registered and would intercept "
        "SPA routes before serve_frontend, causing 404s on page refresh."
    )


def test_dist_path_resolution(app, tmp_path, monkeypatch):
    """serve_frontend resolves client/dist relative to app.root_path."""
    server_dir = tmp_path / "myserver"
    dist = tmp_path / "client" / "dist"
    server_dir.mkdir()
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("<html><body>custom</body></html>")

    monkeypatch.setattr(app, "root_path", str(server_dir))

    expected_dist = os.path.join(str(server_dir), "../client/dist")
    assert os.path.exists(os.path.join(expected_dist, "index.html"))

    with app.test_client() as c:
        response = c.get("/")
        assert response.status_code == 200
        assert b"custom" in response.data
