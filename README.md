# IncidentIQ

**AI-powered incident investigation and response coordination**

IncidentIQ is an AI-assisted incident investigation prototype. It correlates logs, metrics, and deployment events; generates explainable root-cause hypotheses; retrieves troubleshooting guidance from runbooks; and records proposed remediation workflows for human review.


> **Project status:** Engineering prototype for local development and demonstrations. The current API and dashboard do not implement user authentication or role-based authorization. Do not expose this application to the public internet, connect it to production infrastructure, or use sensitive operational data.

## Capabilities

- **Incident operations:** create and track incidents, logs, metrics, deployments, and investigations through FastAPI.
- **Multi-agent investigation:** LangGraph workflow for log, metric, deployment, evidence-quality, hypothesis, and confidence-analysis steps.
- **LLM-assisted analysis:** local Ollama model (`qwen2.5:3b` by default), with deterministic fallback behavior where implemented.
- **Evidence explainability:** structured observations, supporting and contradicting evidence, limitations, and confidence adjustments.
- **Runbook retrieval:** ingest Markdown/plain-text runbooks, split them into chunks, and retrieve relevant passages using BM25 lexical ranking.
- **Grounded answer generation:** optionally use Ollama to generate an answer from retrieved runbook passages.
- **Remediation governance prototype:** record proposed actions and workflow state. The service does not execute production actions or independently verify approver identity.
- **MCP tools:** local stdio server for investigation, recommendations, runbook search, and recording pending remediation proposals.
- **Evaluation:** process-level checks for evidence-source coverage, traceability, contradiction awareness, and confidence review flags. These are not ground-truth accuracy metrics.
- **Dashboard:** lightweight browser dashboard served by FastAPI at `/dashboard/`.
- <img width="1440" height="779" alt="Screenshot 2026-12-18 at 4 10 29 PM" src="https://github.com/user-attachments/assets/5963198c-0611-4d1a-9505-e8d5a856a686" />


## Architecture

```text
Browser dashboard ──────────────┐
REST API (FastAPI) ─────────────┼── PostgreSQL
MCP stdio server ──────────────┘       │
                                      ├── incidents / logs / metrics / deployments
LangGraph investigation ──────────────┤
  ├── source analysis                 ├── investigations
  ├── evidence quality                ├── runbooks / chunks
  ├── hypothesis evaluation           └── remediation records
  └── confidence review

Runbook retrieval: BM25
Optional answer generation: local Ollama
```

See `docs/` for architecture notes and sample runbooks.

## Technology

- Python 3.11+
- FastAPI
- PostgreSQL 16
- SQLAlchemy and Alembic
- LangGraph
- Ollama (`qwen2.5:3b` by default)
- BM25 lexical retrieval
- Model Context Protocol (MCP)
- Docker Compose

## Run locally with Docker Compose

### Prerequisites

- Docker Desktop or Docker Engine with Docker Compose v2
- Ollama installed on the host if you want LLM-assisted features

### 1. Configure local environment

```bash
cp .env.example .env
```

Generate a URL-safe password:

```bash
openssl rand -hex 32
```

Set the generated value as `POSTGRES_PASSWORD` in `.env`. Set the same value in the local `DATABASE_URL` password if you plan to run the API directly on your host. The Compose configuration builds the API's database URL from the `POSTGRES_*` variables.

Do not commit `.env`.

### 2. Start the stack

```bash
docker compose config
docker compose up --build
```

The stack:
1. Starts PostgreSQL, bound to localhost.
2. Waits for PostgreSQL health checks.
3. Runs Alembic migrations in a one-shot container.
4. Starts the API, bound to localhost.

Open:

- Dashboard: <http://localhost:8000/dashboard/>
- API docs: <http://localhost:8000/docs>
- Health: <http://localhost:8000/api/v1/health>

The API container reaches host Ollama at `http://host.docker.internal:11434`. Pull the model on the host if needed:

```bash
ollama pull qwen2.5:3b
```

### 3. Stop the stack

```bash
docker compose down
```

This preserves the PostgreSQL volume. **Do not use `docker compose down -v` unless you intentionally want to delete the database volume and its data.**

### Existing local database volumes

If you already have a PostgreSQL volume, changing `POSTGRES_PASSWORD` in `.env` does not change the password stored inside that existing database. Back up the database and rotate the role password inside PostgreSQL before switching the application to the new password. Do not delete the volume as a password-reset workaround.

## Run without Docker

1. Create and activate a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy and edit environment settings:

```bash
cp .env.example .env
```

Set `DATABASE_URL` to a PostgreSQL instance reachable from your host. Start PostgreSQL and apply migrations:

```bash
alembic upgrade head
```

4. Start Ollama and pull the model if using local LLM features:

```bash
ollama pull qwen2.5:3b
```

5. Start the API:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Demo workflow

Create a synthetic incident:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/scenarios/ \
  -H 'Content-Type: application/json' \
  -d '{"scenario":"PAYMENT_FAILURE_AFTER_DEPLOYMENT"}'
```

Use the returned `incident_id` to run an investigation:

```bash
curl http://127.0.0.1:8000/api/v1/investigations/incident/<INCIDENT_ID>/multi-agent-analysis
```

<img width="1126" height="603" alt="Screenshot 2026-12-18 at 4 12 06 PM" src="https://github.com/user-attachments/assets/38e58ada-e1db-4b46-ac59-489e561d53d6" />

Generate advisory remediation guidance:

```bash
curl http://127.0.0.1:8000/api/v1/investigations/incident/<INCIDENT_ID>/remediation
```

<img width="1101" height="646" alt="Screenshot 2026-12-18 at 4 12 21 PM" src="https://github.com/user-attachments/assets/c854353b-f16f-487b-9ddb-d019a1581bb4" />

Seed the included sample runbook:

```bash
python scripts/seed_runbooks.py
```

Search runbooks:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/runbooks/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"payment database connection timeout","service_name":"payment-service","top_k":5}'
```

<img width="542" height="376" alt="Screenshot 2026-12-18 at 4 12 52 PM" src="https://github.com/user-attachments/assets/174eeda4-0aad-4683-b8a9-616a33700eb6" />

These examples are for a local synthetic-data environment only.

## Main API areas

| Area | Purpose |
|---|---|
| Health | Service health check |
| Incidents | Create, list, retrieve, and update incidents |
| Logs | Log ingestion and retrieval |
| Metrics | Metric ingestion and analysis |
| Deployments | Deployment event ingestion and retrieval |
| Investigations | Multi-agent analysis and evidence evaluation |
| Runbooks | Ingest and search troubleshooting documents |
| Remediation records | Record proposed actions and workflow outcomes |

Interactive endpoint details are available in Swagger at `/docs`.

## MCP server

After configuring the environment and applying database migrations:

```bash
python -m app.mcp_server
```

The local stdio server exposes tools for incident investigation, remediation recommendations, runbook search, and creating pending remediation records. These tools do not approve or execute production changes.

Example client configuration (replace the working directory with your local project path and use the environment variables from your local `.env` file):

```json
{
  "mcpServers": {
    "incidentiq": {
      "command": "python",
      "args": ["-m", "app.mcp_server"],
      "cwd": "/absolute/path/to/Incident-IQ-OpsPilot-AI"
    }
  }
}
```

Do not put passwords or API keys directly in shared MCP configuration files.

## Tests

Run the test suite in the project virtual environment:

```bash
python -m pytest -v
```

The test suite uses a disposable SQLite database by default where configured. Use only a dedicated disposable test database for integration tests; never point tests at a database containing important data.

GitHub Actions runs the Python test suite on pushes and pull requests to `main`.

## Security limitations

- The current API and dashboard do not implement user authentication or role-based authorization. Keep the service bound to localhost or an otherwise trusted isolated development environment.
- Do not expose the API, dashboard, PostgreSQL, or Ollama to the public internet.
- The remediation workflow records state but does not execute production actions. Its current approver field is not proof of identity.
- Runbook retrieval uses BM25 lexical ranking, not embedding/vector search.
- LLM output and confidence values are advisory and must be independently reviewed.
- Investigation evaluation checks process properties, not whether a proposed root cause is factually correct.
- Scenario telemetry is synthetic and intended for demonstrations and tests.
- Treat logs, runbooks, retrieved passages, model output, and MCP arguments as untrusted input.

See [SECURITY.md](SECURITY.md) for the security reporting policy.

## Repository structure

```text
app/          FastAPI application, services, agents, workflows, MCP server
docs/         Architecture notes and sample runbooks
frontend/     Static dashboard assets
migrations/   Alembic migration history
scripts/      Utility and seed scripts
tests/        Automated tests
```

## License

No license is currently declared. Unless a license is added, users should assume that standard copyright restrictions apply and should not assume permission to reuse, modify, or redistribute the code.
