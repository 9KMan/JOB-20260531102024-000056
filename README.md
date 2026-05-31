# Simple AI Application

A FastAPI-based backend providing AI-powered features (OpenAI LLM integration) with email notification support (SendGrid), built on PostgreSQL with async SQLAlchemy 2.x.

## Features

- **REST API Backend** — FastAPI app with async handlers, OpenAPI docs at `/docs`
- **OpenAI Integration** — `/api/v1/ai/completions` proxy endpoint for LLM responses
- **SendGrid Email** — `/api/v1/notify/email` for transactional emails
- **PDF Generation** — `/api/v1/generate/pdf` via WeasyPrint (feature-flagged)
- **API Key Auth** — Encrypted key storage with rate limiting
- **Audit Logging** — Full request logging per authenticated API call

## Tech Stack

| Component | Choice |
|-----------|--------|
| Language | Python 3.11+ |
| Web Framework | FastAPI |
| Database | PostgreSQL 15+ (async via SQLAlchemy 2.x + asyncpg) |
| Task Queue | BullMQ (Redis) |
| AI Provider | OpenAI API (GPT-4o mini default) |
| Email | SendGrid Python SDK |
| PDF Generation | WeasyPrint |
| Auth | API Keys (Fernet encrypted) |
| Rate Limiting | SlowAPI |
| Migration | Alembic |

## Quick Start

### Docker Compose

```bash
# Set required environment variables
export MASTER_ENCRYPTION_KEY=<fernet-key>
export OPENAI_API_KEY=sk-...
export SENDGRID_API_KEY=SG.xxx

# Bring up services
docker-compose up --build
```

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/aiapp
export REDIS_URL=rediss://localhost:6379/0
export MASTER_ENCRYPTION_KEY=<fernet-key>
export OPENAI_API_KEY=sk-...
export SENDGRID_API_KEY=SG.xxx

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/keys` | List own API keys |
| POST | `/api/v1/keys` | Create new API key |
| DELETE | `/api/v1/keys/{key_id}` | Revoke an API key |
| POST | `/api/v1/ai/completions` | LLM completion |
| GET | `/api/v1/ai/models` | List available models |
| POST | `/api/v1/notify/email` | Send email |
| POST | `/api/v1/generate/pdf` | Generate PDF |
| GET | `/api/v1/jobs/{job_id}` | Get job status |
| GET | `/api/v1/jobs` | List user's jobs |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | postgresql+asyncpg://... | PostgreSQL connection |
| `REDIS_URL` | rediss://localhost:6379/0 | Redis connection |
| `OPENAI_API_KEY` | - | OpenAI API key |
| `MASTER_ENCRYPTION_KEY` | - | Fernet key for API key encryption |
| `SENDGRID_API_KEY` | - | SendGrid API key |
| `FEATURE_PDF_ENABLED` | false | Enable PDF generation |
| `LOG_LEVEL` | INFO | Logging level |

## Testing

```bash
pytest tests/ -v --cov=app
```