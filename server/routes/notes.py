"""Notes routes — a minimal CRUD example demonstrating the record pattern.

Every protected route uses ``require_auth`` (sets ``g.user_id``) and scopes
all queries to the authenticated user so a user can only access and modify
their own records.
"""

import logging
from typing import ClassVar

from flask import Blueprint, g, jsonify, request
from pydantic import BaseModel, ValidationError

from server.auth import require_auth
from server.extensions import db
from server.models.note import Note

logger = logging.getLogger(__name__)

notes_bp = Blueprint("notes", __name__, url_prefix="/api/notes")


class NoteCreate(BaseModel):
    """Request body for creating/updating a note."""

    title: str
    content: str = ""

    # Keep titles within the database column width (String(256)).
    title_max_length: ClassVar[int] = 256


def _validation_errors(exc: ValidationError) -> list:
    """JSON-serializable pydantic error list."""
    errors = exc.errors(include_url=False)
    for err in errors:
        ctx = err.get("ctx")
        if ctx:
            err["ctx"] = {key: str(value) for key, value in ctx.items()}
    return errors


@notes_bp.route("", methods=["GET"])
@require_auth
def list_notes():
    """List the authenticated user's notes."""
    notes = db.session.query(Note).filter_by(user_id=g.user_id).all()
    return jsonify([note.to_dict() for note in notes])


@notes_bp.route("", methods=["POST"])
@require_auth
def create_note():
    """Create a note owned by the authenticated user."""
    try:
        body = NoteCreate.model_validate(request.get_json() or {})
    except ValidationError as exc:
        return jsonify({"error": _validation_errors(exc)}), 422

    if len(body.title) > NoteCreate.title_max_length:
        return (
            jsonify(
                {
                    "error": f"Title must be at most {NoteCreate.title_max_length} characters"
                }
            ),
            422,
        )

    note = Note(user_id=g.user_id, title=body.title, content=body.content)
    db.session.add(note)
    db.session.commit()
    logger.info("User %s created note %s", g.user_id, note.id)
    return jsonify(note.to_dict()), 201


@notes_bp.route("/<note_id>", methods=["GET"])
@require_auth
def get_note(note_id: str):
    """Return a single note owned by the authenticated user."""
    note = db.session.query(Note).filter_by(id=note_id, user_id=g.user_id).first()
    if note is None:
        return jsonify({"error": "Note not found"}), 404
    return jsonify(note.to_dict())


@notes_bp.route("/<note_id>", methods=["PUT"])
@require_auth
def update_note(note_id: str):
    """Update a note owned by the authenticated user."""
    note = db.session.query(Note).filter_by(id=note_id, user_id=g.user_id).first()
    if note is None:
        return jsonify({"error": "Note not found"}), 404

    try:
        body = NoteCreate.model_validate(request.get_json() or {})
    except ValidationError as exc:
        return jsonify({"error": _validation_errors(exc)}), 422

    if len(body.title) > NoteCreate.title_max_length:
        return (
            jsonify(
                {
                    "error": f"Title must be at most {NoteCreate.title_max_length} characters"
                }
            ),
            422,
        )

    note.title = body.title
    note.content = body.content
    db.session.commit()
    return jsonify(note.to_dict())


@notes_bp.route("/<note_id>", methods=["DELETE"])
@require_auth
def delete_note(note_id: str):
    """Delete a note owned by the authenticated user."""
    note = db.session.query(Note).filter_by(id=note_id, user_id=g.user_id).first()
    if note is None:
        return jsonify({"error": "Note not found"}), 404

    db.session.delete(note)
    db.session.commit()
    return "", 204
