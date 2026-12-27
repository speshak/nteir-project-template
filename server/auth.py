"""Authentication middleware supporting generic OIDC/OAuth2 and local JWT providers.

Remote identity providers are resolved via OIDC discovery
(``{issuer}/.well-known/openid-configuration``) so any compliant provider —
Authentik, Auth0, Keycloak, and so on — works without provider-specific URL
construction.  Discovery documents and JWKS are cached with TTLs and the JWKS
is force-refreshed on unknown ``kid`` values (rate limited) to support
provider-side key rotation.
"""

import functools
import logging
import time
from typing import Any

import jwt
import requests
from flask import g, jsonify, request
from jwt.algorithms import RSAAlgorithm
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger(__name__)

_JWKS_CACHE_TTL = 300.0  # seconds between JWKS refreshes
_JWKS_REFRESH_MIN_INTERVAL = 30.0  # rate limit for forced JWKS re-fetches
_DISCOVERY_TTL = 3600.0  # seconds between OIDC discovery document refreshes

# Provider family label stored on newly created users.  Generic OIDC
# providers share this label; identities remain issuer-scoped because the
# subject is stored prefixed with the issuer (see ``_identity_key``).
_OAUTH_PROVIDER_NAME = "oauth"

# Separator joining the issuer and the raw subject inside ``oauth_sub``.
# Issuer URLs never carry a fragment ("#"), so the composite key is
# unambiguous.
_ISSUER_SUBJECT_SEPARATOR = "#"

# issuer -> (metadata, monotonically cached at)
_oidc_discovery_cache: dict[str, tuple[dict[str, Any], float]] = {}
# jwks URI -> (jwks, monotonically cached at)
_jwks_cache: dict[str, tuple[dict[str, Any], float]] = {}
# jwks URI -> last forced re-fetch time (rate limiting kid-miss refreshes)
_jwks_last_refresh: dict[str, float] = {}


def _normalize_issuer(value: str) -> str:
    """Normalize a configured issuer or host name to a bare issuer URL.

    Accepts either a full URL (``https://idp.example.com/application``) or
    a bare host (``idp.example.com``) and returns an issuer URL without a
    trailing slash.
    """
    value = value.strip().rstrip("/")
    if not value:
        return ""
    if "://" in value:
        return value
    return f"https://{value}"


def _expected_issuers(issuer: str) -> list[str]:
    """Accepted values for the token ``iss`` claim for a configured issuer."""
    return [issuer, f"{issuer}/"]


def _identity_key(issuer: str, subject: str) -> tuple[str, str]:
    """Map a token identity to its ``(oauth_provider, oauth_sub)`` pair.

    OIDC subjects are unique only within an issuer, so the stored subject
    is prefixed with the configured issuer.  That keeps a token with a
    reused subject issued by a *different* provider from resolving to the
    previous provider's user record.
    """
    return _OAUTH_PROVIDER_NAME, f"{issuer}{_ISSUER_SUBJECT_SEPARATOR}{subject}"


def _get_oidc_metadata(issuer: str) -> dict:
    """Fetch and cache the provider's OIDC discovery document."""
    now = time.monotonic()
    cached = _oidc_discovery_cache.get(issuer)
    if cached and now - cached[1] < _DISCOVERY_TTL:
        return cached[0]
    url = f"{issuer}/.well-known/openid-configuration"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    metadata = response.json()
    _oidc_discovery_cache[issuer] = (metadata, now)
    return metadata


def _get_jwks_url(issuer: str) -> str:
    """Resolve the JWKS URI via OIDC discovery, falling back to the standard path."""
    try:
        metadata = _get_oidc_metadata(issuer)
        jwks_uri = metadata.get("jwks_uri")
        if jwks_uri:
            return jwks_uri
        logger.warning(
            "OIDC discovery document for %s has no jwks_uri; using default path",
            issuer,
        )
    except Exception as e:
        logger.warning(
            "OIDC discovery failed for %s: %s; using default JWKS path", issuer, e
        )
    return f"{issuer}/.well-known/jwks.json"


def _get_jwks(issuer: str, force_refresh: bool = False) -> dict:
    """Fetch and cache JWKS for *issuer*.

    Cached entries expire after ``_JWKS_CACHE_TTL`` seconds.  *force_refresh*
    bypasses the TTL (used on unknown ``kid``) but is itself rate limited to
    ``_JWKS_REFRESH_MIN_INTERVAL`` seconds to avoid hammering the provider
    when a token carries a ``kid`` that never appears in the JWKS.
    """
    uri = _get_jwks_url(issuer)
    now = time.monotonic()
    cached = _jwks_cache.get(uri)
    if not force_refresh and cached and now - cached[1] < _JWKS_CACHE_TTL:
        return cached[0]
    if force_refresh:
        last = _jwks_last_refresh.get(uri, 0.0)
        if last and now - last < _JWKS_REFRESH_MIN_INTERVAL:
            if cached:
                return cached[0]
        _jwks_last_refresh[uri] = now
    response = requests.get(uri, timeout=10)
    response.raise_for_status()
    jwks = response.json()
    _jwks_cache[uri] = (jwks, now)
    return jwks


def _find_jwk(jwks: dict, kid: str) -> dict | None:
    """Extract the JWK entry matching *kid* from a JWKS document."""
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return key
    return None


def _get_public_key(issuer: str, kid: str):
    """Get the RSA public key for *kid*, handling provider key rotation.

    A ``kid`` missing from the cached JWKS triggers one rate-limited forced
    re-fetch of the keys before failing.
    """
    jwk = _find_jwk(_get_jwks(issuer), kid)
    if jwk is None:
        jwk = _find_jwk(_get_jwks(issuer, force_refresh=True), kid)
    if jwk is None:
        raise ValueError(f"Unable to find key with kid={kid}")
    return RSAAlgorithm.from_jwk(jwk)


def _fetch_userinfo(token: str, issuer: str) -> dict:
    """Fetch the user profile from the provider's userinfo endpoint.

    Uses the access token as a bearer credential.  The token must have been
    issued with at least the ``openid profile`` scopes.
    """
    url: str | None = None
    try:
        url = _get_oidc_metadata(issuer).get("userinfo_endpoint")
    except Exception as e:
        logger.warning("OIDC discovery failed for %s: %s", issuer, e)
    if not url:
        url = f"{issuer}/userinfo"
    response = requests.get(
        url, headers={"Authorization": f"Bearer {token}"}, timeout=10
    )
    response.raise_for_status()
    return response.json()


def _authenticate_oidc(
    token: str, issuer: str, audience: str
) -> tuple[str, str | None]:
    """Validate an RS256 token issued by *issuer* and return the subject and display name.

    Returns a tuple of (subject, display_name) where display_name is taken
    from the ``name`` claim, falling back to ``nickname``, or ``None`` if
    neither is present.

    Audience validation always applies: the caller must pass the resolved
    audience (``require_auth`` defaults an omitted ``OAUTH_AUDIENCE`` to
    ``OAUTH_CLIENT_ID``).  Passing ``audience=None`` does *not* skip
    validation in PyJWT — it only accepts tokens that carry no ``aud`` claim
    at all.  Providers differ in whether the claim's ``iss`` carries a
    trailing slash, so both spellings are accepted.
    """
    unverified_header = jwt.get_unverified_header(token)
    kid = unverified_header.get("kid")
    if not isinstance(kid, str):
        raise ValueError("JWT header missing 'kid' claim")
    public_key = _get_public_key(issuer, kid)
    payload = jwt.decode(
        token,
        public_key,
        algorithms=["RS256"],
        audience=audience or None,
        issuer=_expected_issuers(issuer),
    )
    display_name: str | None = payload.get("name") or payload.get("nickname")
    return payload["sub"], display_name


def _authenticate_local(token: str, secret_key: str) -> str:
    """Validate a locally-issued HS256 JWT and return the user ID."""
    payload = jwt.decode(token, secret_key, algorithms=["HS256"])
    return payload["sub"]


def require_auth(f):
    """Decorator to require and validate a JWT token.

    Sets g.user_id to the database User UUID regardless of provider.
    Supports AUTH_PROVIDER=oauth (remote OIDC/OAuth2 provider) and
    AUTH_PROVIDER=local (development).
    """

    @functools.wraps(f)
    def decorated(*args, **kwargs):
        from flask import current_app

        # In testing mode, allow bypassing JWT validation via special header.
        # The header value must be the database User UUID.
        if current_app.config.get("TESTING"):
            test_user_id = request.headers.get("X-Test-User-Id")
            if test_user_id:
                g.user_id = test_user_id
                return f(*args, **kwargs)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401

        token = auth_header[len("Bearer ") :]
        provider = current_app.config.get("AUTH_PROVIDER", "oauth")

        try:
            if provider == "local":
                secret_key = current_app.config["SECRET_KEY"]
                user_id = _authenticate_local(token, secret_key)
                # A deleted local user must not keep working on a token that
                # was issued before the deletion (there is no revocation
                # list, so existence is checked on every request).
                from server.extensions import db
                from server.models.user import User

                if db.session.get(User, user_id) is None:
                    return jsonify({"error": "Invalid token"}), 401
                g.user_id = user_id
            else:
                # Remote OIDC provider ("oauth"): validate the JWT then
                # resolve it to a DB user ID.
                issuer = _normalize_issuer(current_app.config.get("OIDC_ISSUER", ""))
                audience = current_app.config.get("OAUTH_AUDIENCE", "")
                if not audience:
                    # An omitted audience must NOT become audience=None:
                    # PyJWT still validates then and rejects tokens that
                    # carry an `aud` claim, which would break protected
                    # requests.  Authentik issues tokens whose `aud` is the
                    # client id, so default the audience to OAUTH_CLIENT_ID.
                    audience = current_app.config.get("OAUTH_CLIENT_ID", "")
                if not issuer or not audience:
                    return jsonify({"error": "Auth not configured"}), 500
                subject, display_name = _authenticate_oidc(token, issuer, audience)
                g.user_id = _get_or_create_user(
                    subject, display_name, token=token, issuer=issuer
                )

        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token has expired"}), 401
        except jwt.InvalidTokenError as e:
            logger.warning("Invalid JWT token: %s", e)
            return jsonify({"error": "Invalid token"}), 401
        except Exception as e:
            logger.error("Auth error: %s", e)
            return jsonify({"error": "Authentication failed"}), 401

        return f(*args, **kwargs)

    return decorated


def _get_or_create_user(
    subject: str,
    display_name: str | None = None,
    token: str | None = None,
    issuer: str | None = None,
) -> str:
    """Look up or create a User record for the given provider subject claim.

    The lookup and creation are scoped to the identity key derived from
    *issuer* (see :func:`_identity_key`): a subject is unique only within
    its issuer, so provider identities never collide across issuers.

    If *display_name* is provided it is stored on the user record and kept
    up-to-date on every login so that name changes at the provider are
    reflected in the database.

    When *display_name* is ``None`` (e.g. because the token does not carry
    profile claims), *token* and *issuer* can be supplied so that the
    provider's ``/userinfo`` endpoint is called to retrieve the display name.
    This fallback is only triggered when necessary — i.e. when the user is new
    or when ``display_name`` is currently ``None`` in the database — to avoid
    an extra HTTP round-trip on every authenticated request.

    Returns the database User UUID.
    """
    if not issuer:
        raise ValueError("_get_or_create_user requires the token issuer")

    from server.extensions import db
    from server.models.user import User

    oauth_provider, oauth_sub = _identity_key(issuer, subject)
    user = (
        db.session.query(User)
        .filter_by(oauth_provider=oauth_provider, oauth_sub=oauth_sub)
        .first()
    )

    # If the token didn't carry profile claims and we still need a display name
    # (new user, or existing user whose display_name is NULL), fall back to the
    # provider's /userinfo endpoint.
    needs_display_name = display_name is None and (
        user is None or user.display_name is None
    )
    if needs_display_name and token and issuer:
        try:
            userinfo = _fetch_userinfo(token, issuer)
            display_name = userinfo.get("name") or userinfo.get("nickname")
        except Exception as e:
            logger.warning("Failed to fetch userinfo from provider: %s", e)

    if user is None:
        user = User(
            oauth_provider=oauth_provider,
            oauth_sub=oauth_sub,
            display_name=display_name,
        )
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            # Two concurrent first logins raced the unique
            # (oauth_provider, oauth_sub) constraint — keep the winner's row.
            db.session.rollback()
            user = (
                db.session.query(User)
                .filter_by(oauth_provider=oauth_provider, oauth_sub=oauth_sub)
                .first()
            )
            if user is None:
                raise
    elif display_name is not None and user.display_name != display_name:
        user.display_name = display_name
        db.session.commit()
    return user.id
