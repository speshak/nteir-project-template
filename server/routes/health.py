"""Health check routes."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _package_version

from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__, url_prefix="/api")


def _app_version() -> str:
    """Return the installed distribution version, or "unknown"."""
    try:
        return _package_version("template")
    except PackageNotFoundError:
        return "unknown"


@health_bp.route("/health")
def health_check():
    """Return application health status."""
    return jsonify({"status": "ok", "version": _app_version()})
