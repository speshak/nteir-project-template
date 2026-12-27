"""Prometheus metrics endpoint."""

import logging

from flask import Blueprint, Response, current_app, jsonify
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from server.extensions import db
from server.models.note import Note
from server.models.user import User

metrics_bp = Blueprint("metrics", __name__)

logger = logging.getLogger(__name__)

users_count_gauge = Gauge(
    "template_users_count",
    "Current total number of users registered in the database.",
)
notes_count_gauge = Gauge(
    "template_notes_count",
    "Current total number of notes stored in the database.",
)


def _count_rows(model) -> int:
    """Return a table row count for the given SQLAlchemy model."""
    count = db.session.query(func.count(model.id)).scalar()
    return int(count or 0)


def _update_business_metrics() -> None:
    """Refresh business metrics from the current database state."""
    users_count_gauge.set(_count_rows(User))
    notes_count_gauge.set(_count_rows(Note))


@metrics_bp.route("/metrics", methods=["GET"])
def metrics() -> Response | tuple[Response, int]:
    """Expose Prometheus metrics.

    The endpoint is unauthenticated so Prometheus can scrape it without a
    token; it exposes only aggregate row counts.  Restrict it at the
    gateway, or disable it entirely with METRICS_ENDPOINT_ENABLED=false.
    """
    if not current_app.config.get("METRICS_ENDPOINT_ENABLED", True):
        return jsonify({"error": "Not found"}), 404

    try:
        _update_business_metrics()
    except SQLAlchemyError:
        logger.exception("Failed to refresh business metrics from database")

    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
