# Nexus Agentic Layer

Standalone orchestration service for the existing Loom/Nexus application.

## What it does

- Interprets user prompts with Gemini structured JSON planning when configured, with deterministic rule-based fallback.
- Uses Loom's actual persisted tool IDs: `tasks`, `notes`, `calendar`, and `inventory`.
- Validates tool/action names and payload allowlists before execution.
- Executes operations through Loom's existing authenticated APIs; Loom remains the source of truth for users, permissions, canvas ownership and data.
- Keeps bounded short-lived conversation context and requires explicit confirmation for destructive actions.
- Includes FastAPI endpoints, tests, CI and integration notes.

## Setup

Python 3.11+:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8010
```

Set `LOOM_API_BASE_URL=http://127.0.0.1:8000/api/v1`, `GEMINI_API_KEY` and exact `CORS_ORIGINS` in the service's server-side `.env`. A Gemini key is optional; without it, the deterministic fallback handles a limited set of common prompts.

API docs: http://127.0.0.1:8010/docs

## API

- `GET /health`
- `GET /v1/tools`
- `POST /v1/execute`
- `POST /v1/confirm`
- `GET /v1/sessions/{conversation_id}`
- `DELETE /v1/sessions/{conversation_id}`

Protected routes expect `Authorization: Bearer <existing Loom token>`. The token is opaque and forwarded to Loom; it is never sent to Gemini.

## Integration

Read [docs/LOOM_INTEGRATION.md](docs/LOOM_INTEGRATION.md) before wiring the existing Canvas prompt handler. The service does not require Loom schema changes or a second frontend tool registry.

## Tests

```bash
pytest -q
```

Session context is in-memory and intended for local/single-worker use. Use a shared store before multi-worker or durable production deployment. Add HTTPS, rate limiting and deployment-specific CORS before production.
