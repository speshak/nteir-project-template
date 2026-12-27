---
applyTo: "server/**"
---

## Context

- **Language**: Python 3.15+
- **Framework / Libraries**: Flask, SQLAlchemy
- **Dependency Management**: uv
- **Database**: Postgres. The project uses [Alembic](https://alembic.sqlalchemy.org/) for database migrations

### Guidelines

- Backend is a Flask app with SQLAlchemy ORM.
- Backend code is under the `server` directory.
- Use Flask for the web framework.
- Use Pythonic patterns (PEP8, PEP257).
- Prefer named functions and class-based structures over inline lambdas.
- Use type hints where applicable (`typing` module).
- Follow ruff formatting (line-length: 88) and linting standards.
- Store tests in a `server/tests/` directory.

## 🧶 Patterns

### ✅ Patterns to Follow

- Use custom exceptions and centralized error handling.
- Use environment variables via `dotenv` or `os.environ` (see `.env.example`).
- Use logging via the `logging` module.
- Write modular, reusable code organized by concerns (e.g. blueprint, model, service).
- Document functions and classes with docstrings.
- **Record pattern**: every model extends `BaseMixin` (UUID id, created_at, updated_at) and carries a `user_id` foreign key; every protected route uses `require_auth` and scopes queries to `g.user_id`.
- **Database patterns**: Use SQLAlchemy ORM models; never expose raw SQL in application logic. Generate migrations with `flask db migrate` and review them by hand.
- **Testing patterns**: Write pytest tests for new functionality; place in `server/tests/`.

### 🚫 Patterns to Avoid

- Don't use wildcard imports (`from module import *`).
- Avoid global state unless encapsulated in a singleton or config manager.
- Don't hardcode secrets or config values — use environment variables.
