# Contacts REST API — GoIT HW-08

FastAPI + SQLAlchemy 2.0 (async) + PostgreSQL contacts management API.

## Quick start

### 1. Copy env file

```bash
cp .env.example .env
```

### 2. Start PostgreSQL

```bash
docker compose up -d
```

### 3. Install dependencies

```bash
pip install poetry
poetry install
```

Or without Poetry:

```bash
pip install fastapi "uvicorn[standard]" sqlalchemy asyncpg alembic "pydantic[email]" pydantic-settings python-dotenv
```

### 4. Apply migrations

```bash
alembic upgrade head
```

### 5. Run the server

```bash
uvicorn src.main:app --reload
```

API available at <http://localhost:8000>  
Swagger docs at <http://localhost:8000/docs>

## Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/contacts/` | List contacts (supports `first_name`, `last_name`, `email` query filters) |
| GET | `/api/contacts/birthdays` | Contacts with birthdays in the next 7 days |
| GET | `/api/contacts/{id}` | Get contact by id |
| POST | `/api/contacts/` | Create contact |
| PUT | `/api/contacts/{id}` | Update contact |
| DELETE | `/api/contacts/{id}` | Delete contact |

## Contact fields

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| first_name | string | yes | 1–50 chars |
| last_name | string | yes | 1–50 chars |
| email | string | yes | valid email, unique |
| phone | string | yes | 7–20 chars, digits/spaces/+/-/() |
| birthday | date | yes | YYYY-MM-DD |
| additional_data | string | no | free text |
