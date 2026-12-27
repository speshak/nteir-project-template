"""Local authentication routes (used when AUTH_PROVIDER=local)."""

import datetime
import logging

import bcrypt
import jwt
from flask import Blueprint, current_app, g, jsonify, request
from pydantic import BaseModel, EmailStr, ValidationError, field_validator

from server.auth import _normalize_issuer, require_auth
from server.extensions import db
from server.models.user import User

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

_TOKEN_EXPIRY_DAYS = 7


class RegisterRequest(BaseModel):
    """Request body for local registration."""

    email: EmailStr
    password: str
    display_name: str | None = None

    @field_validator("password")
    @classmethod
    def _cap_password_bytes(cls, v: str) -> str:
        # bcrypt only hashes the first 72 bytes and newer versions raise on
        # longer input — reject up front instead of a 500.
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return v


class LoginRequest(BaseModel):
    """Request body for local login."""

    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def _cap_password_bytes(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return v


def _issue_token(user: User) -> str:
    """Issue a signed HS256 JWT for the given user."""
    secret_key = current_app.config["SECRET_KEY"]
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "sub": user.id,
        "email": user.email,
        "name": user.display_name,
        "iat": now,
        "exp": now + datetime.timedelta(days=_TOKEN_EXPIRY_DAYS),
    }
    return jwt.encode(payload, secret_key, algorithm="HS256")


@auth_bp.route("/config", methods=["GET"])
def get_config():
    """Return the current authentication provider configuration.

    The frontend calls this on startup to determine which login flow to render.
    For remote providers ("oauth") the response includes an ``oauth`` block
    (issuer, client ID, audience) so the frontend does not need build-time
    env vars.
    """
    provider = current_app.config.get("AUTH_PROVIDER", "oauth")
    payload: dict = {"provider": "oauth" if provider != "local" else "local"}
    if provider != "local":
        payload["oauth"] = {
            "issuer": _normalize_issuer(current_app.config.get("OIDC_ISSUER", "")),
            "clientId": current_app.config.get("OAUTH_CLIENT_ID", ""),
            "audience": current_app.config.get("OAUTH_AUDIENCE", ""),
        }
    return jsonify(payload)


def _validation_errors(exc: ValidationError) -> list:
    """JSON-serializable pydantic error list.

    ``exc.errors()`` entries carry a ``ctx`` with live exception objects for
    some validators (e.g. custom ValueError checks), which Flask cannot
    serialize — stringify them.
    """
    errors = exc.errors(include_url=False)
    for err in errors:
        ctx = err.get("ctx")
        if ctx:
            err["ctx"] = {key: str(value) for key, value in ctx.items()}
    return errors


@auth_bp.route("/register", methods=["POST"])
def register():
    """Register a new local user account.

    Only available when AUTH_PROVIDER=local.
    """
    if current_app.config.get("AUTH_PROVIDER") != "local":
        return jsonify({"error": "Local registration is not enabled"}), 403

    try:
        body = RegisterRequest.model_validate(request.get_json() or {})
    except ValidationError as exc:
        return jsonify({"error": _validation_errors(exc)}), 422

    if len(body.password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 422

    existing = db.session.query(User).filter_by(email=body.email).first()
    if existing is not None:
        return jsonify({"error": "Email already registered"}), 409

    password_hash = bcrypt.hashpw(
        body.password.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")

    user = User(
        email=body.email,
        display_name=body.display_name or body.email.split("@")[0],
        password_hash=password_hash,
    )
    db.session.add(user)
    db.session.commit()
    db.session.refresh(user)

    logger.info("New user registered: id=%s, email=%s", user.id, user.email)
    token = _issue_token(user)
    return jsonify({"token": token, "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate a local user and return a JWT.

    Only available when AUTH_PROVIDER=local.
    """
    if current_app.config.get("AUTH_PROVIDER") != "local":
        return jsonify({"error": "Local login is not enabled"}), 403

    try:
        body = LoginRequest.model_validate(request.get_json() or {})
    except ValidationError as exc:
        return jsonify({"error": _validation_errors(exc)}), 422

    user = db.session.query(User).filter_by(email=body.email).first()
    if user is None or user.password_hash is None:
        logger.warning("Failed login attempt: invalid email or unregistered user")
        return jsonify({"error": "Invalid email or password"}), 401

    if not bcrypt.checkpw(
        body.password.encode("utf-8"), user.password_hash.encode("utf-8")
    ):
        logger.warning(
            "Failed login attempt for user id=%s: incorrect password", user.id
        )
        return jsonify({"error": "Invalid email or password"}), 401

    logger.info("User %s logged in", user.id)
    token = _issue_token(user)
    return jsonify({"token": token, "user": user.to_dict()})


@auth_bp.route("/me", methods=["GET"])
@require_auth
def get_me_local():
    """Return the currently authenticated user (local auth convenience endpoint)."""
    user = db.session.get(User, g.user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user.to_dict())
