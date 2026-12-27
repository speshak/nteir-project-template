"""Tests for local authentication routes."""

import jwt

from server.extensions import db
from server.models.user import User


def test_auth_config_local(app, client):
    """AUTH_PROVIDER=local reports provider "local" with no oauth block."""
    response = client.get("/api/auth/config")
    assert response.status_code == 200
    data = response.get_json()
    assert data["provider"] == "local"
    assert "oauth" not in data


def test_auth_config_oauth(app, client, monkeypatch):
    """AUTH_PROVIDER=oauth reports the OIDC configuration block."""
    monkeypatch.setitem(app.config, "AUTH_PROVIDER", "oauth")
    response = client.get("/api/auth/config")
    assert response.status_code == 200
    data = response.get_json()
    assert data["provider"] == "oauth"
    assert data["oauth"]["issuer"] == "https://idp.example.com/application/o/test"
    assert data["oauth"]["clientId"]


def test_register_and_login(client, db_session):
    """Register a new local account then log in with it."""
    response = client.post(
        "/api/auth/register",
        json={
            "email": "dev@example.com",
            "password": "supersecret",
            "display_name": "Dev",
        },
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["token"]
    assert data["user"]["email"] == "dev@example.com"

    login = client.post(
        "/api/auth/login", json={"email": "dev@example.com", "password": "supersecret"}
    )
    assert login.status_code == 200
    assert login.get_json()["token"]


def test_register_duplicate_email(client, db_session):
    """Registering an already-registered email returns 409."""
    payload = {"email": "dupe@example.com", "password": "supersecret"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409


def test_register_short_password(client):
    """Passwords under 8 characters are rejected."""
    response = client.post(
        "/api/auth/register", json={"email": "short@example.com", "password": "short"}
    )
    assert response.status_code == 422


def test_login_invalid_credentials(client, db_session):
    """Wrong password returns 401 with a generic error."""
    client.post(
        "/api/auth/register",
        json={"email": "auth@example.com", "password": "supersecret"},
    )
    response = client.post(
        "/api/auth/login", json={"email": "auth@example.com", "password": "wrongpass"}
    )
    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid email or password"


def test_me_endpoint(client, db_session):
    """/api/auth/me returns the authenticated user."""
    reg = client.post(
        "/api/auth/register",
        json={"email": "me@example.com", "password": "supersecret"},
    )
    token = reg.get_json()["token"]
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.get_json()["email"] == "me@example.com"


def test_local_token_rejected_after_user_deleted(app, client, db_session):
    """A token for a deleted user no longer authenticates."""
    reg = client.post(
        "/api/auth/register",
        json={"email": "ghost@example.com", "password": "supersecret"},
    )
    token = reg.get_json()["token"]
    user = db_session.query(User).filter_by(email="ghost@example.com").first()
    db_session.delete(user)
    db_session.commit()

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_expired_local_token_rejected(app, client, db_session, monkeypatch):
    """An expired HS256 token is rejected with 401."""
    user = User(email="expired@example.com", display_name="Expired")
    db_session.add(user)
    db_session.commit()

    # Build an already-expired token directly.
    import datetime

    payload = {
        "sub": user.id,
        "iat": datetime.datetime.now(datetime.timezone.utc)
        - datetime.timedelta(days=8),
        "exp": datetime.datetime.now(datetime.timezone.utc)
        - datetime.timedelta(days=1),
    }
    token = jwt.encode(payload, app.config["SECRET_KEY"], algorithm="HS256")
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
