"""Flask application factory."""

import logging
import os

from flask import Flask


def _configure_logging() -> None:
    """Configure root logger level from the LOG_LEVEL environment variable.

    Accepts any standard Python logging level name (DEBUG, INFO, WARNING,
    ERROR, CRITICAL).  Defaults to INFO when the variable is unset or contains
    an unrecognised value.
    """
    raw = os.environ.get("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, raw, None)
    if not isinstance(level, int):
        logging.basicConfig()
        logging.getLogger(__name__).warning(
            "Unknown LOG_LEVEL %r — falling back to INFO", raw
        )
        level = logging.INFO
    logging.basicConfig(level=level)
    logging.getLogger(__name__).debug("Logging level set to %s", raw)


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application."""
    _configure_logging()

    if config_name is None:
        # Fail closed: an unset FLASK_ENV must not silently give a production
        # deployment DEBUG=True, Talisman disabled and rate limiting off
        # (mirrors the "default" entry in server.config).
        config_name = os.environ.get("FLASK_ENV", "production")

    # Disable Flask's built-in static file route (/<path:filename>) to prevent
    # it from intercepting SPA routes (e.g. /login) before our catch-all handler.
    # The serve_frontend route below handles both static asset serving and the
    # SPA index.html fallback.
    app = Flask(__name__, static_folder=None)

    from server.config import config
    from server.extensions import cors, db, limiter, migrate

    app_config = config.get(config_name, config["default"])
    app.config.from_object(app_config)

    # The AUTH_PROVIDER environment variable always takes precedence over the
    # config class default.  This is critical for production: even if the wrong
    # config class is selected (e.g. FLASK_ENV is unset so ProductionConfig is
    # used), an explicit AUTH_PROVIDER in the environment will be respected.
    # We skip the override in TESTING mode so that TestingConfig's hardcoded
    # "local" value is not accidentally replaced by a developer's shell env var.
    if not app.config.get("TESTING"):
        auth_provider_env = os.environ.get("AUTH_PROVIDER")
        if auth_provider_env:
            app.config["AUTH_PROVIDER"] = auth_provider_env

    _validate_secret_key(app)

    db.init_app(app)
    migrate.init_app(app, db)

    cors_origins = app.config.get("CORS_ORIGINS", "http://localhost:5173")
    if isinstance(cors_origins, str):
        cors_origins = cors_origins.split(",")
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": cors_origins}},
        supports_credentials=True,
    )

    limiter.init_app(app)

    # Trust X-Forwarded-Proto/X-Forwarded-For from the TLS-terminating gateway
    # (NGINX Gateway Fabric). This is needed for correct URL generation and
    # cookie security when the app runs behind a reverse proxy.
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    if not app.config.get("TALISMAN_DISABLED", False):
        from flask_talisman import Talisman

        # Content Security Policy tuned for the React SPA stack:
        #
        # style-src:
        #   - 'unsafe-inline' is required because HeroUI (and other CSS-in-JS
        #     libraries) inject <style> elements at runtime.
        #
        # script-src:
        #   - 'unsafe-inline' is required because Vite's production build injects
        #     a small inline bootstrap script (e.g. __vite__mapDeps) into
        #     index.html for dynamic-import chunk mapping.
        #
        # connect-src:
        #   - For remote OIDC providers the SPA SDK makes XHR calls to the
        #     provider (token exchange, JWKS, /userinfo) and renders a hidden
        #     iframe for silent authentication / renewal.  connect-src falls
        #     back to default-src 'self' without an explicit entry, so we add
        #     the provider origin when an issuer is configured.
        #   - Used for SVG icons from @iconify/react.
        issuer_raw = os.environ.get("OIDC_ISSUER") or app.config.get("OIDC_ISSUER", "")
        provider_origin = None
        if issuer_raw:
            from urllib.parse import urlparse

            from server.auth import _normalize_issuer

            parsed = urlparse(_normalize_issuer(issuer_raw))
            provider_origin = f"{parsed.scheme}://{parsed.netloc}"

        connect_src = [
            "'self'",
            # Used for SVG icons
            "https://api.iconify.design",
            "https://api.unisvg.com",
            "https://api.simplesvg.com",
        ]
        if provider_origin:
            connect_src.append(provider_origin)

        csp = {
            "default-src": "'self'",
            "style-src": ["'self'", "'unsafe-inline'"],
            "font-src": ["'self'"],
            "script-src": ["'self'", "'unsafe-inline'"],
            "img-src": ["'self'", "data:"],
            "object-src": "'none'",
            "connect-src": connect_src,
        }

        # force_https is intentionally False: the NGINX gateway enforces HTTPS
        # and already redirects HTTP → HTTPS. Enabling it here would cause
        # Kubernetes liveness/readiness probes (which use plain HTTP) to receive
        # 302 redirects, making the probes follow an HTTPS URL they can't
        # complete, causing probe failures and pod restart loops.
        Talisman(
            app,
            force_https=False,
            strict_transport_security=True,
            content_security_policy=csp,
        )

    from server.routes.auth_local import auth_bp
    from server.routes.health import health_bp
    from server.routes.metrics import metrics_bp
    from server.routes.notes import notes_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(notes_bp)
    app.register_blueprint(metrics_bp)

    from server.timing import init_server_timing

    init_server_timing(app)

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        from flask import jsonify, send_from_directory

        dist_dir = os.path.join(app.root_path, "../client/dist")
        if path and os.path.exists(os.path.join(dist_dir, path)):
            response = send_from_directory(dist_dir, path)
            if path.startswith("assets/"):
                # Vite writes fingerprinted (hashed) bundles to assets/, so the
                # URL changes whenever the content does - cache indefinitely.
                response.headers["Cache-Control"] = (
                    "public, max-age=31536000, immutable"
                )
            else:
                # Copied public files (icons, manifest, etc.) are not
                # fingerprinted, so only cache them for a short while.
                response.headers["Cache-Control"] = "public, max-age=3600"
            return response
        index_path = os.path.join(dist_dir, "index.html")
        if os.path.exists(index_path):
            # index.html references the fingerprinted assets, so it must be
            # revalidated on every load to pick up new deployments.
            response = send_from_directory(dist_dir, "index.html")
            response.headers["Cache-Control"] = "no-cache"
            return response
        return jsonify({"error": "Frontend not built"}), 404

    return app


def _validate_secret_key(app: Flask) -> None:
    """Raise unless SECRET_KEY is safe for the selected configuration.

    Two checks apply, each only outside development/testing:

    * the key must be at least 32 bytes (HS256 requirement), and
    * the well-known insecure default from ``server.config`` must not be
      used, so a production deployment that forgot ``SECRET_KEY`` cannot
      boot with forgeable local-auth tokens.
    """
    from server.config import BaseConfig

    key = app.config.get("SECRET_KEY", "")
    key_bytes = len(key.encode()) if isinstance(key, str) else len(key)
    is_dev_or_test = bool(app.config.get("TESTING") or app.config.get("DEBUG"))
    if isinstance(key, str) and key == BaseConfig.INSECURE_DEFAULT_SECRET_KEY:
        msg = (
            "SECRET_KEY is the documented insecure default — "
            "set a real key via the SECRET_KEY environment variable "
            "(openssl rand -hex 32)."
        )
        if is_dev_or_test:
            logging.getLogger(__name__).warning(msg)
            return
        raise ValueError(msg)
    if key_bytes < 32:
        msg = (
            f"SECRET_KEY is only {key_bytes} bytes — "
            "HS256 requires at least 32 bytes. "
            "Set a longer key via the SECRET_KEY environment variable."
        )
        if not app.config.get("TESTING"):
            raise ValueError(msg)
        logging.getLogger(__name__).warning(msg)


app = create_app()
