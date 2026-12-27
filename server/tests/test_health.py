"""Tests for health check endpoint."""

from server.models.note import Note


def test_health_check(client):
    """Test GET /api/health returns 200 with expected body."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    # Version comes from the installed distribution metadata, not a constant.
    assert isinstance(data["version"], str) and data["version"] != ""


def test_metrics_endpoint_disabled(client, monkeypatch, app):
    """METRICS_ENDPOINT_ENABLED=false turns /metrics into a 404."""
    monkeypatch.setitem(app.config, "METRICS_ENDPOINT_ENABLED", False)
    response = client.get("/metrics")
    assert response.status_code == 404


def test_metrics_endpoint_exposes_prometheus_metrics(client):
    """Test GET /metrics returns Prometheus-formatted operational metrics."""
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.mimetype == "text/plain"
    body = response.get_data(as_text=True)
    assert "python_info" in body
    assert "template_notes_count" in body
    assert "template_users_count" in body


def test_metrics_endpoint_reports_business_counts(client, db_session, test_user):
    """Test /metrics includes current note and user totals."""
    note = Note(user_id=test_user.id, title="Test Note", content="Hello")
    db_session.add(note)
    db_session.commit()

    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "template_notes_count 1.0" in body
