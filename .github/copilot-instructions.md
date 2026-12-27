# GitHub Copilot Instructions

## 🧠 Context

- **Project Type**: Generic starter template for self-hosted web applications (Python backend + React/HeroUI frontend + PostgreSQL). Customize this section per project.

## 🔧 General Guidelines

- Use meaningful naming; avoid cryptic variables.
- Emphasize simplicity, readability, and DRY principles.
- This application handles sensitive user data; **prioritize security and privacy**.
- All records should be timestamped with created_at and updated_at fields.
- All records should be associated with a User to track ownership.
- A user should only be able to access and modify their own records.
- Store documentation files in a `docs/` directory.
- Use Conventional Commits for commit messages (e.g., `feat: add new feature`).

### Production Environment

- The production environment uses Gunicorn as the WSGI server.
- CI/CD builds a Docker container for releases.
- The container is deployed to a Kubernetes cluster using Helm charts that aren't part of this repo.
- Use environment variables for all configuration (e.g., database URLs, secret keys).
- PostgreSQL is the production database.
