"""Tests for the notes demo resource."""

from server.models.note import Note


def test_list_notes_empty(client, test_user):
    """A user with no notes gets an empty list."""
    response = client.get("/api/notes", headers={"X-Test-User-Id": test_user.id})
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_note(client, test_user, db_session):
    """POST /api/notes creates a note owned by the caller."""
    response = client.post(
        "/api/notes",
        json={"title": "Hello", "content": "World"},
        headers={"X-Test-User-Id": test_user.id},
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["title"] == "Hello"
    assert data["content"] == "World"
    assert data["user_id"] == test_user.id
    assert data["id"]


def test_create_note_requires_auth(client):
    """Missing auth header returns 401."""
    response = client.post("/api/notes", json={"title": "x", "content": ""})
    assert response.status_code == 401


def test_create_note_validation_error(client, test_user):
    """Missing title returns 422."""
    response = client.post(
        "/api/notes",
        json={"content": "no title"},
        headers={"X-Test-User-Id": test_user.id},
    )
    assert response.status_code == 422


def test_get_note(client, test_user, db_session):
    """GET a specific note by id."""
    note = Note(user_id=test_user.id, title="T", content="C")
    db_session.add(note)
    db_session.commit()

    response = client.get(
        f"/api/notes/{note.id}", headers={"X-Test-User-Id": test_user.id}
    )
    assert response.status_code == 200
    assert response.get_json()["title"] == "T"


def test_get_note_scoped_to_owner(client, test_user, db_session):
    """A note belonging to another user is not accessible (404)."""
    from server.models.user import User

    other = User(email="other@example.com", display_name="Other")
    db_session.add(other)
    db_session.commit()

    note = Note(user_id=other.id, title="Secret", content="")
    db_session.add(note)
    db_session.commit()

    response = client.get(
        f"/api/notes/{note.id}", headers={"X-Test-User-Id": test_user.id}
    )
    assert response.status_code == 404


def test_update_note(client, test_user, db_session):
    """PUT updates only the caller's note."""
    note = Note(user_id=test_user.id, title="Old", content="")
    db_session.add(note)
    db_session.commit()

    response = client.put(
        f"/api/notes/{note.id}",
        json={"title": "New", "content": "Updated"},
        headers={"X-Test-User-Id": test_user.id},
    )
    assert response.status_code == 200
    assert response.get_json()["title"] == "New"


def test_delete_note(client, test_user, db_session):
    """DELETE removes the note and returns 204."""
    note = Note(user_id=test_user.id, title="Bye", content="")
    db_session.add(note)
    db_session.commit()

    response = client.delete(
        f"/api/notes/{note.id}", headers={"X-Test-User-Id": test_user.id}
    )
    assert response.status_code == 204
    assert db_session.query(Note).filter_by(id=note.id).first() is None


def test_delete_missing_note_returns_404(client, test_user):
    """DELETE of an unknown id returns 404."""
    response = client.delete(
        "/api/notes/nope", headers={"X-Test-User-Id": test_user.id}
    )
    assert response.status_code == 404
