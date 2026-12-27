"""Server timing utilities for the Flask application.

When ``SERVER_TIMING_ENABLED`` is ``True`` in the application config, a
``Server-Timing`` header is appended to every HTTP response.  The header
breaks down the time spent on the server side into three metrics:

* ``total``   – wall-clock time from the start of ``before_request`` to the
                start of ``after_request``.
* ``db``      – cumulative time spent inside SQLAlchemy cursor-execute calls,
                together with the number of queries in the description.
* ``app``     – application overhead (total minus DB time).

The feature is opt-in and has zero overhead when disabled.
"""

import time

from flask import Flask, g


def init_server_timing(app: Flask) -> None:
    """Initialise server timing if ``SERVER_TIMING_ENABLED`` is configured.

    Registers ``before_request`` / ``after_request`` hooks and SQLAlchemy
    engine event listeners to capture request duration, database query time,
    and query count.  All per-request data is stored in Flask's ``g`` object.

    This function is idempotent: calling it a second time on the same app
    instance is a no-op.
    """
    if not app.config.get("SERVER_TIMING_ENABLED", False):
        return

    # Guard against double-initialisation (e.g. in tests that call
    # init_server_timing explicitly after create_app).
    if "server_timing" in app.extensions:
        return
    app.extensions["server_timing"] = True

    _ensure_query_listeners()

    @app.before_request
    def _start_timing() -> None:
        """Initialise per-request timing counters in Flask's g."""
        g.server_timing_start = time.perf_counter()
        g.server_timing_db_count = 0
        g.server_timing_db_time = 0.0

    @app.after_request
    def _add_timing_header(response):
        """Append a ``Server-Timing`` header to every response."""
        if not hasattr(g, "server_timing_start"):
            return response

        total_ms = (time.perf_counter() - g.server_timing_start) * 1000
        db_ms = g.server_timing_db_time * 1000
        db_count = g.server_timing_db_count
        app_ms = total_ms - db_ms

        query_label = "query" if db_count == 1 else "queries"
        metrics = [
            f'total;dur={total_ms:.2f};desc="Total"',
            f'db;dur={db_ms:.2f};desc="Database ({db_count} {query_label})"',
            f'app;dur={app_ms:.2f};desc="App overhead"',
        ]
        response.headers["Server-Timing"] = ", ".join(metrics)
        return response


# Module-level flag: the SQLAlchemy Engine-class listeners are installed at
# most once per process (re-registering would double-fire them).  They do not
# bleed across coexisting apps in tests because accumulation is guarded per
# request via ``g.server_timing_db_count`` — an app without timing enabled
# simply never sets that attribute, so its queries are skipped by the guard
# below.
_listeners_registered = False


def _ensure_query_listeners() -> None:
    """Register SQLAlchemy engine listeners for DB query timing.

    This function is idempotent: the listeners are installed at most once per
    process.  The listeners silently skip accumulation when called outside a
    Flask request context or when server timing is not active for the current
    request (i.e. ``g.server_timing_db_count`` is not set).
    """
    global _listeners_registered
    if _listeners_registered:
        return
    _listeners_registered = True

    from sqlalchemy import event
    from sqlalchemy.engine import Engine

    @event.listens_for(Engine, "before_cursor_execute")
    def _before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ) -> None:
        """Push query start time onto a per-connection stack."""
        conn.info.setdefault("query_start_times", []).append(time.perf_counter())

    @event.listens_for(Engine, "after_cursor_execute")
    def _after_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ) -> None:
        """Pop start time, compute elapsed, and accumulate in request g."""
        start_times: list = conn.info.get("query_start_times", [])
        if not start_times:
            return
        elapsed = time.perf_counter() - start_times.pop()
        try:
            g.server_timing_db_count += 1
            g.server_timing_db_time += elapsed
        except RuntimeError, AttributeError:
            # Either outside a Flask request context, or server timing is not
            # enabled for this request — silently skip accumulation.
            pass
