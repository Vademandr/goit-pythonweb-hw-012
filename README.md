# Contacts REST API — GoIT Final Project (HW-12)

FastAPI + SQLAlchemy 2.0 (async) + PostgreSQL contacts management API with authentication, authorization, email verification, password reset, Redis caching, and rate limiting.

## Tech Stack

- **FastAPI** — async REST API framework
- **PostgreSQL** — main database (via SQLAlchemy 2.0 + asyncpg)
- **Redis** — caching for current user profile
- **Mailhog** — local SMTP server for email testing
- **Cloudinary** — avatar image storage
- **Docker Compose** — full containerized setup
- **Sphinx** — API documentation
- **pytest + pytest-cov** — testing with 92% coverage

## Quick Start (Docker — recommended)

### 1. Copy env file and configure secrets

```bash
cp .env.example .env
```

Edit `.env` and set at minimum `SECRET_KEY`, and optionally Cloudinary credentials.

### 2. Start all services

```bash
docker compose up -d
```

This starts: PostgreSQL, Redis, Mailhog, and the FastAPI application.

### 3. Apply database migrations

```bash
docker compose exec app alembic upgrade head
```

API available at <http://localhost:8000>  
Swagger docs at <http://localhost:8000/docs>  
Mailhog UI at <http://localhost:8025>

## Quick Start (local development)

```bash
pip install poetry
poetry install
docker compose up -d postgres redis mailhog
alembic upgrade head
uvicorn src.main:app --reload
```

## Authentication

JWT-based authentication with access + refresh tokens.

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/auth/register` | Register new user (sends verification email) |
| POST | `/api/auth/login` | Login → returns `access_token` + `refresh_token` |
| GET | `/api/auth/verify-email/{token}` | Confirm email address |
| POST | `/api/auth/refresh` | Get new access token using refresh token |
| POST | `/api/auth/request-password-reset` | Send password reset email |
| POST | `/api/auth/reset-password` | Set new password using reset token |

## Users

| Method | URL | Description | Access |
|--------|-----|-------------|--------|
| GET | `/api/users/me` | Current user profile (Redis-cached) | authenticated |
| PATCH | `/api/users/me/avatar` | Upload avatar to Cloudinary | admin only |

## Contacts

All contact endpoints require authentication. Users can only access their own contacts.

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/contacts/` | List contacts (filter by `first_name`, `last_name`, `email`) |
| GET | `/api/contacts/birthdays` | Contacts with birthdays in the next 7 days |
| GET | `/api/contacts/{id}` | Get contact by id |
| POST | `/api/contacts/` | Create contact |
| PUT | `/api/contacts/{id}` | Update contact |
| DELETE | `/api/contacts/{id}` | Delete contact |

## Roles

- **user** — default role, can manage own contacts and view own profile
- **admin** — can upload avatars; first registered user becomes admin automatically

## Contact fields

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| first_name | string | yes | 1–50 chars |
| last_name | string | yes | 1–50 chars |
| email | string | yes | valid email, unique per user |
| phone | string | yes | 7–20 chars, digits/spaces/+/-/() |
| birthday | date | yes | YYYY-MM-DD |
| additional_data | string | no | free text |

## Testing

Run tests with coverage report:

```bash
poetry run pytest tests/ --cov=src --cov-report=term-missing
```

Current coverage: **92%** (53 tests — unit + integration).

Coverage HTML report is generated in `htmlcov/index.html`.

## Documentation

Build Sphinx docs:

```bash
cd docs
poetry run make html
```

Output in `docs/_build/html/index.html`.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_URL` | `postgresql+asyncpg://postgres:postgres@localhost:5432/contacts` | Database URL |
| `REDIS_URL` | `redis://localhost:6379` | Redis URL |
| `SECRET_KEY` | `change-me-in-production` | JWT signing key |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token TTL |
| `MAIL_SERVER` | `localhost` | SMTP host |
| `MAIL_PORT` | `1025` | SMTP port |
| `APP_BASE_URL` | `http://localhost:8000` | Base URL for email links |
| `CLOUDINARY_NAME` | — | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | — | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | — | Cloudinary API secret |
