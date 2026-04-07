# Metrik Revistas

Sistema de ingestión y gestión de datos de revistas científicas con arquitectura hexagonal.

## Architecture

This project follows **Hexagonal Architecture** (Ports and Adapters), organizing code into four layers:

- **Domain** (`src/domain/`): Pure business entities and abstract port interfaces. No framework dependencies.
- **Application** (`src/application/`): Use cases and application services orchestrating domain logic.
- **Infrastructure** (`src/infrastructure/`): Concrete implementations — SQLAlchemy database, external API adapters (Scopus, WoS, SciELO, DOAJ), and logging.
- **Interfaces** (`src/interfaces/`): FastAPI HTTP layer (routers, DTOs) and ETL pipeline entry points.

## Folder Structure

```
src/
├── domain/          # Entities, ports (interfaces), value objects
├── application/     # Use cases, services
├── infrastructure/  # DB, external APIs, logging
└── interfaces/      # FastAPI app, routers, DTOs, ETL pipeline
tests/               # Unit and integration tests
```

## Setup & Run

```bash
pip install -r requirements.txt
uvicorn src.interfaces.api.app:app --host 0.0.0.0 --port 8000 --reload
# or
python main.py
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Root / version info |
| GET | `/health` | Health check |
| GET | `/journals/` | List journals (pagination: skip, limit) |
| POST | `/journals/` | Create a journal |
| GET | `/journals/{id}` | Get journal by ID |
| GET | `/journals/{id}/metrics` | Get metrics for a journal |
| POST | `/metrics/` | Register metrics for a journal |

Interactive docs available at `/docs` (Swagger UI) and `/redoc`.

## Running Tests

```bash
pytest tests/ -v
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./metrik_revistas.db` | Database connection string |

For PostgreSQL: `DATABASE_URL=postgresql://user:password@localhost:5432/metrik_revistas`

## Technology Stack

- **FastAPI** — HTTP framework
- **SQLAlchemy 2** — ORM
- **Pydantic v2** — Data validation / DTOs
- **SQLite** (dev) / **PostgreSQL** (prod)
- **pytest** — Testing
- **uvicorn** — ASGI server
