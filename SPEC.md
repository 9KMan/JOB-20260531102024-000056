# SPEC.md — Simple AI Application (JOB-20260531102024-000056)

## 1. Project Overview

**Project Name:** Simple AI Application  
**Type:** Backend REST API Service  
**Core Functionality:** A FastAPI-based backend that provides AI-powered features (OpenAI LLM integration) with email notification support (SendGrid), built on a PostgreSQL database with middleware/proxy layer, security hardening, and optional PDF generation.  
**Target Users:** Client's end-users consuming the AI API; client manages API keys and configuration.

---

## 2. Technology Stack

| Component | Choice |
|-----------|--------|
| Language | Python 3.11+ |
| Web Framework | FastAPI |
| Database | PostgreSQL 15+ (async via SQLAlchemy 2.x + asyncpg) |
| Task Queue | BullMQ (Redis) for async AI job processing |
| AI Provider | OpenAI API (GPT-4o mini default, configurable model) |
| Email | SendGrid Python SDK |
| PDF Generation | WeasyPrint (optional feature flag) |
| Auth | API Keys (pre-shared, stored encrypted) |
| Rate Limiting | SlowAPI (in-memory or Redis backend) |
| Secret Storage | Python-dotenv + AWS Secrets Manager pattern (env vars for MVP) |
| Container | Docker + Docker Compose |
| Migration | Alembic |
| Testing | pytest + pytest-asyncio + httpx TestClient |

---

## 3. Functionality Specification

### 3.1 Core Features

- **REST API Backend** — FastAPI app with async handlers, OpenAPI docs at `/docs`
- **PostgreSQL Database** — 5 core tables: users, api_keys, rate_limits, jobs, audit_log
- **OpenAI Integration** — `/api/v1/ai/completions` proxy endpoint: accepts prompt, returns LLM response. Model, temperature, max_tokens configurable per request.
- **SendGrid Email** — `/api/v1/notify/email` endpoint: send transactional emails via SendGrid. Supports templated emails.
- **PDF Generation (optional)** — `/api/v1/generate/pdf` endpoint: takes HTML, returns PDF via WeasyPrint. Guarded by feature flag `FEATURE_PDF_ENABLED`.
- **Middleware / Proxy Layer** — Custom `Middleware` class that intercepts all requests for logging, request ID injection, and metrics. Proxy endpoints pass through to upstream services.
- **Encrypted Key Storage** — API keys stored in `api_keys` table using Fernet symmetric encryption (AES-128). Master key from environment variable `MASTER_ENCRYPTION_KEY`.
- **Rate Limiting** — Per-API-key rate limits stored in `rate_limits` table. Default: 60 req/min per key. Configurable per key. SlowAPI enforcement with in-memory store.

### 3.2 Database Schema

```
users
  id          UUID PRIMARY KEY
  email       VARCHAR(255) UNIQUE NOT NULL
  name        VARCHAR(255) NOT NULL
  created_at  TIMESTAMPTZ DEFAULT now()
  updated_at  TIMESTAMPTZ DEFAULT now()

api_keys
  id          UUID PRIMARY KEY
  user_id     UUID REFERENCES users(id)
  key_hash    VARCHAR(64) NOT NULL  (SHA-256 of actual key)
  key_prefix  VARCHAR(8) NOT NULL   (first 8 chars for identification)
  encrypted_value  TEXT NOT NULL    (Fernet-encrypted full key)
  label       VARCHAR(255)
  is_active   BOOLEAN DEFAULT TRUE
  rate_limit  INTEGER DEFAULT 60   (requests per minute)
  created_at  TIMESTAMPTZ DEFAULT now()
  last_used_at TIMESTAMPTZ

rate_limits
  id          UUID PRIMARY KEY
  api_key_id  UUID REFERENCES api_keys(id)
  endpoint    VARCHAR(255) NOT NULL
  window_min  INTEGER DEFAULT 60
  count       INTEGER DEFAULT 0
  updated_at  TIMESTAMPTZ DEFAULT now()

jobs
  id          UUID PRIMARY KEY
  user_id     UUID REFERENCES users(id)
  type        VARCHAR(50) NOT NULL  (ai_completion, email, pdf)
  status      VARCHAR(20) NOT NULL  (pending, processing, done, failed)
  input_data  JSONB NOT NULL
  output_data  JSONB
  error_msg   TEXT
  created_at  TIMESTAMPTZ DEFAULT now()
  started_at  TIMESTAMPTZ
  completed_at TIMESTAMPTZ

audit_log
  id          UUID PRIMARY KEY
  api_key_id  UUID REFERENCES api_keys(id)
  method      VARCHAR(10) NOT NULL
  path        VARCHAR(255) NOT NULL
  status_code INTEGER
  duration_ms INTEGER
  ip_address  INET
  request_id  UUID
  created_at  TIMESTAMPTZ DEFAULT now()
```

### 3.3 API Endpoints

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/health` | Health check, no auth | None |
| GET | `/api/v1/keys` | List own API keys | API Key |
| POST | `/api/v1/keys` | Create new API key | API Key |
| DELETE | `/api/v1/keys/{key_id}` | Revoke an API key | API Key |
| POST | `/api/v1/ai/completions` | LLM completion proxy | API Key |
| GET | `/api/v1/ai/models` | List available models | API Key |
| POST | `/api/v1/notify/email` | Send email via SendGrid | API Key |
| POST | `/api/v1/generate/pdf` | Generate PDF from HTML | API Key |
| GET | `/api/v1/jobs/{job_id}` | Get job status/result | API Key |
| GET | `/api/v1/jobs` | List user's jobs | API Key |

### 3.4 Request/Response Shapes

**POST `/api/v1/ai/completions`**
```json
// Request
{ "model": "gpt-4o-mini", "prompt": "Hello", "temperature": 0.7, "max_tokens": 500 }
// Response
{ "job_id": "uuid", "status": "done", "result": { "response": "...", "usage": {...} } }
```

**POST `/api/v1/notify/email`**
```json
// Request
{ "to": "user@example.com", "subject": "Hello", "template_id": "d-xxx", "dynamic_data": {} }
// Response
{ "job_id": "uuid", "status": "done", "message_id": "sg-xxx" }
```

### 3.5 Middleware Layer

- **Request ID Middleware** — Generates UUID per request, injects into `X-Request-ID` response header and `request.state.request_id`
- **Logging Middleware** — Logs method, path, status code, duration_ms, IP. Async, non-blocking
- **Metrics Middleware** — Counts requests by endpoint+method+status in shared dict
- **Security Headers Middleware** — Adds `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security` headers

### 3.6 Configuration (Environment Variables)

```
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/aiapp
REDIS_URL=rediss://localhost:6379/0
OPENAI_API_KEY=sk-...
MASTER_ENCRYPTION_KEY=<Fernet key, base64>
SENDGRID_API_KEY=SG.xxx
FEATURE_PDF_ENABLED=false
RATE_LIMIT_STORAGE_URI=memory://
LOG_LEVEL=INFO
ENV=development
```

---

## 4. Project Structure

```
/home/deploy/squad/build-worker/JOB-20260531102024-000056/
├── SPEC.md
├── README.md
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/001_initial_schema.py
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app factory
│   ├── config.py                 # Settings from env
│   ├── database.py              # async engine, session
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── api_key.py
│   │   ├── job.py
│   │   ├── rate_limit.py
│   │   └── audit_log.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── ai.py
│   │   ├── email.py
│   │   ├── job.py
│   │   └── common.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── health.py
│   │   ├── ai.py
│   │   ├── email.py
│   │   ├── pdf.py
│   │   ├── keys.py
│   │   └── jobs.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── openai_service.py
│   │   ├── sendgrid_service.py
│   │   ├── pdf_service.py
│   │   ├── encryption_service.py
│   │   └── job_queue.py
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── request_id.py
│   │   ├── logging.py
│   │   ├── metrics.py
│   │   └── security_headers.py
│   └── core/
│       ├── __init__.py
│       ├── security.py          # API key hashing, Fernet helpers
│       └── rate_limiter.py
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_ai.py
    ├── test_email.py
    ├── test_keys.py
    └── test_middleware.py
```

---

## 5. Acceptance Criteria

- FastAPI app starts and passes `GET /health` with 200 OK
- All 5 database tables created via Alembic migration
- API key creation returns key_prefix + stores encrypted value in DB
- `/api/v1/ai/completions` proxies to OpenAI, returns job_id, supports async queue
- `/api/v1/notify/email` sends via SendGrid SDK, returns message_id
- `/api/v1/generate/pdf` returns PDF when `FEATURE_PDF_ENABLED=true`, 403 when false
- Rate limiting returns 429 after per-key limit exceeded within window
- All endpoints require valid API key (401 on missing/invalid)
- Audit log entry created for every authenticated request
- Middleware adds X-Request-ID, logs request, applies security headers
- Docker Compose brings up app + PostgreSQL + Redis
- pytest passes with >80% coverage on core paths
- No hardcoded secrets; all from environment variables
