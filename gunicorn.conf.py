"""Gunicorn configuration."""

import os

bind = f"0.0.0.0:{os.environ.get('PORT', 5000)}"
workers = int(os.environ.get("WEB_CONCURRENCY", 4))
timeout = 120
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info")
worker_class = "sync"

# The default control socket location is $HOME/.gunicorn/gunicorn.ctl, which
# fails on a read-only root filesystem (the container image is hardened and
# runs as a nonroot user). /tmp is mounted as a writable emptyDir volume by
# the helm chart for exactly this purpose.
control_socket = f"{os.environ.get('TMPDIR', '/tmp')}/gunicorn.ctl"

if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
    from prometheus_client import multiprocess  # noqa: F401
