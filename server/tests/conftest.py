"""Test fixtures and configuration."""

import os

# Local test/dev tooling does not load .env (only the Flask CLI does), so the
# module-level `app = create_app()` executed on `import server` would fail
# closed without a real SECRET_KEY. Tests never use that app instance — they
# call create_app("testing") explicitly — so default the env here.
os.environ.setdefault("FLASK_ENV", "development")

import pytest

from server import create_app
from server.extensions import db as _db
from server.models.note import Note
from server.models.user import User


@pytest.fixture(scope="session")
def app():
    """Create Flask app for testing."""
    app = create_app("testing")
    return app


@pytest.fixture(scope="function")
def client(app, db_session):
    """Create Flask test client."""
    return app.test_client()


@pytest.fixture(scope="function")
def db_session(app):
    """Create database tables and yield session."""
    with app.app_context():
        _db.create_all()
        yield _db.session
        _db.session.remove()
        _db.drop_all()


@pytest.fixture(scope="function")
def test_user(db_session):
    """Create a user for tests."""
    user = User(email="test@example.com", display_name="Test User")
    db_session.add(user)
    db_session.commit()
    return user
