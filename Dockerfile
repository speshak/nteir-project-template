# Stage 1: Build frontend (Docker Hardened Image, dev variant with shell/npm)
FROM dhi.io/node:26-debian13-dev@sha256:ccd41e196d97e7240b33b7c1cb99ffa239da64172c71170637927d558893725f AS frontend-builder

# Accept git version as build arg (optional - used for dev builds)
ARG GIT_VERSION

WORKDIR /app/client

# Install pnpm
RUN npm install -g pnpm@12.26.0

# Copy package files first for better caching
COPY client/package.json client/pnpm-lock.yaml ./

# Install dependencies
RUN pnpm install --frozen-lockfile

# Copy frontend source (excluding .env files to prevent dev config from being baked in)
# Build frontend without VITE_API_URL so it uses relative URLs
COPY client/ ./
RUN rm -f .env .env.local .env.*.local && \
    VITE_GIT_VERSION=${GIT_VERSION} pnpm build

# Stage 2: Build the Python virtual environment (dev variant has uv's dependencies
# plus a shell; the resulting venv is copied into the minimal runtime image)
FROM dhi.io/python:3.15-debian13-dev@sha256:40b5194d765b7b66a1cd67ba4e5cae5809fe93f79a0f20a7af30a0d3e6bf377c AS python-builder

# Install uv for Python package management
COPY --from=ghcr.io/astral-sh/uv:latest@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /uvx /bin/

WORKDIR /app

ENV UV_PROJECT_ENVIRONMENT=/app/.venv

# Copy dependency files first for better caching
COPY pyproject.toml uv.lock README.md ./

# Install Python dependencies
RUN uv sync --frozen --no-dev

# Stage 3: Production runtime (Docker Hardened Image: minimal, no shell or
# package manager, runs as nonroot user 65532 by default)
FROM dhi.io/python:3.15-debian13@sha256:cc989e300600ba9c13b0f218b7caf0df422fff887fbc050071f392abfed90dbb AS production

WORKDIR /app

# Copy the virtual environment and application code, owned by the nonroot user
COPY --from=python-builder --chown=65532:65532 /app/.venv /app/.venv/
COPY --chown=65532:65532 server/ ./server/
COPY --chown=65532:65532 migrations/ ./migrations/
COPY --chown=65532:65532 scripts/docker-entrypoint.py ./scripts/
COPY --chown=65532:65532 gunicorn.conf.py ./

# Copy built frontend from first stage
COPY --from=frontend-builder --chown=65532:65532 /app/client/dist ./client/dist/

# Run as the nonroot user baked into the hardened image
USER 65532:65532

# Set environment variables
ENV PATH="/app/.venv/bin:${PATH}"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV FLASK_APP=server
ENV FLASK_ENV=production

# Expose port
EXPOSE 5000

# Note: Prometheus metrics are served by the app at /metrics on port 5000
# (restrict that path at the gateway, or disable with METRICS_ENDPOINT_ENABLED=false).

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD ["python", "-c", \
        "import urllib.request; r = urllib.request.urlopen('http://localhost:5000/api/health'); exit(0 if r.status == 200 else 1)"]

# Use entrypoint script to load secrets from mounted volumes and run migrations
ENTRYPOINT ["/app/.venv/bin/python", "/app/scripts/docker-entrypoint.py"]

# Run the application using gunicorn for production
# Configuration is loaded from gunicorn.conf.py
# Workers, timeout, and other settings can be overridden via environment variables
CMD ["gunicorn", "--config", "gunicorn.conf.py", "server:app"]

LABEL org.opencontainers.image.description="Template - starter web application"
