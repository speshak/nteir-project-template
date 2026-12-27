# Template

A starter repository for self-hosted web applications: **Python (Flask) backend**, **React (HeroUI v3) frontend**, and **PostgreSQL**, packaged as a single container image and deployed to a private GHCR registry.

Use this repo as the starting point for a new project (e.g. "Use this template" on GitHub, or `gh repo create <name> --template <owner>/template`), then rename the app-specific placeholders (see [Creating a new project from this template](#creating-a-new-project-from-this-template)).

## What's inside

| Area          | Tooling                                                                  |
| ------------- | ------------------------------------------------------------------------ |
| Backend       | Python 3.15, Flask, SQLAlchemy 2, Alembic, uv, ruff, ty, pytest           |
| Frontend      | React 19, HeroUI v3, Tailwind CSS 4, Vite, pnpm, ESLint, Prettier, Stylelint, Vitest |
| Database      | PostgreSQL (SQLite for local dev/tests by default)                        |
| Auth          | Local email/password (dev) or any generic OIDC/OAuth2 provider (prod)     |
| Packaging     | Docker Hardened Images (dhi.io), gunicorn, nonroot runtime                |
| CI/CD         | GitHub Actions: lint, test, migrate, SBOM, release-please, GHCR publish   |

## Repository layout

```
├── client/                 # React + HeroUI frontend (Vite, pnpm)
│   └── src/
│       ├── api/            # Typed API client + resource functions
│       ├── auth/           # OIDC + local auth providers
│       ├── components/     # Shared UI components
│       ├── hooks/          # Data-fetching hooks
│       └── pages/          # Route pages
├── server/                 # Flask backend
│   ├── models/             # SQLAlchemy models (BaseMixin = id + timestamps)
│   ├── routes/             # API blueprints (health, auth, notes, metrics)
│   └── tests/              # pytest suite
├── migrations/             # Alembic migrations
├── scripts/                # Container entrypoint + utility scripts
└── .github/workflows/      # CI/CD pipelines
```

## Quickstart (local development)

Prerequisites: [uv](https://docs.astral.sh/uv/), [pnpm](https://pnpm.io/), and Docker (only for the Postgres container).

```bash
# 1. Install dependencies
make install-dev          # Python deps (creates .venv via uv)
make frontend-install     # pnpm install

# 2. Start Postgres (optional — SQLite is the default if you skip this)
make dev-postgres         # postgres on localhost:15432, web on localhost:5000

# 3. …or run backend and frontend separately with hot reload
cp .env.example .env
make dev                  # Flask backend on :5000 (applies migrations)
make frontend-dev         # Vite dev server on :5173 (proxies /api to :5000)

# 4. Run the checks
make check                # ruff format + lint + ty
make test                 # pytest
make frontend-lint        # eslint
make frontend-test        # vitest
make build                # production frontend build into client/dist/
```

The demo app is a "notes" scratchpad: sign up (local auth in development), create/edit/delete notes at `/`. It exercises the full stack pattern — model → migration → blueprint → API client → page — that new features should follow.

## Creating a new project from this template

The template is intentionally generic ("template"). After creating a new repo from it:

1. **Rename the Python package name** — `pyproject.toml` (`project.name`, `[tool.ruff.lint.isort] known-first-party` stays `server`), `server/routes/health.py` (`_package_version("template")`), and the Prometheus gauge names in `server/routes/metrics.py` (`template_*`).
2. **Update `release-please-config.json`** — the `uv.lock` jsonpath references the package name (`name.value=='template'`).
3. **Update `docker-compose.dev.yml`** — container names (`template-postgres-dev`), database/user names, and `container_name`/environment values.
4. **Update `.env.example`** and the Makefile defaults (database name/credentials) to the new project.
5. **Update `cleanup-docker-images.yml`** if you hardcode a package name instead of relying on `github.event.repository.name`.
6. **Search for the string `template`** across the repo for anything else that leaks through (READMEs, `Dockerfile` labels, `client/index.html`, `manifest`).
7. **Secrets to configure in the new GitHub repo**: `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (Docker Hardened Images pulls), plus optionally a Codecov token. Codecov needs no token in CI (OIDC), but repository setup at codecov.io is required for coverage comments.

## CI/CD pipelines (`.github/workflows/`)

| Workflow                   | Trigger                              | What it does                                                                  |
| -------------------------- | ------------------------------------ | ----------------------------------------------------------------------------- |
| `python-linting.yml`       | push/PR to main                      | ruff format check, ruff lint, ty type check                                    |
| `test.yml`                 | push/PR to main                      | pytest (with coverage) + frontend lint/type-check/tests/build                  |
| `postgres-migrations.yml`  | changes to migrations/models         | Applies migrations to a fresh Postgres and validates the upgrade path from the last release tag |
| `docker.yml`               | releases, PRs touching Dockerfile    | Builds the multi-arch container, scans with Trivy, pushes to GHCR              |
| `release.yml`              | push to main                         | release-please versioning → triggers the Docker build on release               |
| `sbom.yml`                 | push to main                         | Trivy SBOM → GitHub Dependency Graph                                           |
| `cleanup-docker-images.yml`| weekly                               | Prunes old untagged/pre-release/SHA-tagged images from GHCR                    |
| `mergability.yml`          | PRs                                  | Blocks `fixup!`/`squash!` commits                                              |

## Conventions

- **Commits**: Conventional Commits (`feat:`, `fix:`, `chore:` …), enforced by pre-commit.
- **Records**: timestamp every model with `created_at`/`updated_at` (`server/models/base.py`), associate records with a `User`, and scope all queries to the owner.
- **Config**: environment variables only (see `.env.example`); production fails closed on a missing/short `SECRET_KEY`.
- **Docs**: project documentation lives in `docs/`.

## Deployment

CI publishes images to `ghcr.io/<owner>/<repo>`. The container runs migrations on boot (via `scripts/docker-entrypoint.py`) and serves both the API and the built SPA. Deploy the image to your Kubernetes cluster with the charts kept outside this repo; required environment variables are documented in `.env.example`.
