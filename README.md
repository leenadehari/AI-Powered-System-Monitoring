# AI-Powered System Monitoring and Intelligent Diagnostics Platform

An industry-style monitoring application that collects real host metrics with `psutil`, persists history in PostgreSQL, caches live state in Redis, detects anomalies, manages alerts, streams updates over WebSockets, and provides optional LangChain-powered diagnostics.

## Key features

- Real CPU, memory, disk, network, process, uptime, and temperature collection
- PostgreSQL historical metrics, anomaly records, alerts, and diagnostic history
- Redis latest-metric cache with configurable expiry
- Threshold, rolling z-score, and Isolation Forest detection
- Alert acknowledgement and resolution lifecycle
- WebSocket live broadcasts
- React/Vite/Tailwind dashboard with Recharts and Lucide
- OpenAI-compatible and Gemini AI providers
- Sanitized diagnostic context and unavailable-provider handling
- Docker Compose deployment

## Architecture

```mermaid
flowchart LR
  Collector[psutil collector] --> Pipeline[Validation and transformation]
  Pipeline --> Anomaly[Anomaly engine]
  Anomaly --> DB[(PostgreSQL)]
  Pipeline --> Redis[(Redis)]
  Pipeline --> WS[/WebSocket /ws/metrics/]
  DB --> API[FastAPI REST API]
  Redis --> API
  API --> UI[React dashboard]
  API --> LLM[LangChain LLM provider]
```

## Data flow

```mermaid
sequenceDiagram
  participant C as Collection loop
  participant A as Anomaly engine
  participant P as PostgreSQL
  participant R as Redis
  participant W as WebSocket
  C->>C: Collect psutil metrics
  C->>A: Evaluate thresholds and statistics
  A->>P: Persist anomalies and alerts
  C->>P: Persist metric history
  C->>R: Cache latest metric
  C->>W: Broadcast latest metric
```

## Backend architecture

The backend is organized around FastAPI routers, SQLAlchemy entities, Pydantic schemas, a psutil collector, an anomaly engine, and application services. `app.main` creates database tables at startup and runs a cancellable asynchronous collection task. Collection is delegated to a thread to keep the API event loop responsive.

## Database schema

- `system_metrics`: timestamped CPU, memory, disk, network, uptime, temperature, and process snapshots
- `anomalies`: metric, observed/baseline values, severity, method, timestamp, and explanation
- `alerts`: anomaly reference, lifecycle status, acknowledgement/resolution timestamps
- `diagnostic_history`: user question, response JSON, provider status, and creation timestamp

Indexed timestamps support efficient historical queries. SQLAlchemy `create_all()` initializes the database; PostgreSQL migrations can be added through Alembic as the schema evolves.

## Anomaly methodology

- **Threshold detection:** CPU >=85%, memory >=90%, and disk >=90% generate Medium/High/Critical results.
- **Rolling statistics:** z-scores >=3 identify a metric as a statistical outlier once enough samples exist.
- **Isolation Forest:** detects multivariate CPU/memory anomalies when at least 20 samples are available.
- Repeated active alerts for the same metric are suppressed until resolved.

## AI diagnostics

The diagnostic service combines the latest metric snapshot, recent trend averages, top processes, recent user-supplied logs, and anomaly context. Context is sanitized before it reaches LangChain. The backend supports OpenAI-compatible APIs and Gemini. Missing credentials return an explicit unavailable-provider response rather than fabricated model output. It has no shell or process-control tools.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/system/overview` | Overall health and latest summary |
| GET | `/api/v1/system/{cpu,memory,disk,network,processes}` | System metric groups |
| GET | `/api/v1/metrics/latest` | Latest stored metric |
| GET | `/api/v1/metrics/history?hours=1&limit=500` | Historical samples |
| GET | `/api/v1/metrics/summary?hours=1` | Utilization statistics |
| GET | `/api/v1/anomalies` | Filter anomaly history |
| GET | `/api/v1/anomalies/summary` | Severity totals |
| GET | `/api/v1/alerts`, `/active` | Alert history and active alerts |
| PATCH | `/api/v1/alerts/{id}/acknowledge` | Acknowledge an alert |
| PATCH | `/api/v1/alerts/{id}/resolve` | Resolve an alert |
| POST | `/api/v1/ai/diagnose`, `/chat` | Generate diagnosis |
| GET | `/api/v1/ai/diagnostics/history` | Diagnostic history |
| GET/PATCH | `/api/v1/config` | Public configuration |
| WS | `/ws/metrics` | Live JSON metric stream |

FastAPI Swagger is available at `http://localhost:8000/docs`.

## Environment variables

Copy `.env.example` to `.env`. Never commit credentials.

| Variable | Default | Purpose |
|---|---|---|
| `POSTGRES_DB/USER/PASSWORD` | monitor/monitor/change | PostgreSQL credentials |
| `COLLECTION_INTERVAL_SECONDS` | 2 | Collection frequency |
| `REDIS_CACHE_TTL` | 30 | Latest cache lifetime |
| `CORS_ORIGINS` | local origins | Allowed frontend origins |
| `LLM_PROVIDER` | blank | `openai`, `openai-compatible`, or `gemini` |
| `LLM_API_KEY` | blank | Provider credential |
| `LLM_MODEL` | provider default | Model name |
| `LLM_BASE_URL` | blank | OpenAI-compatible endpoint |
| `LLM_TIMEOUT_SECONDS` | 30 | AI request timeout |

## Local installation

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend defaults to SQLite outside Docker. For PostgreSQL/Redis locally, set `DATABASE_URL` and `REDIS_URL`.

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open `http://localhost:3000`. Backend is at `http://localhost:8000`, and PostgreSQL/Redis use internal Compose networking.

## Testing

```powershell
cd backend
pytest
cd ../frontend
npm run build
```

Tests mock hardware-dependent psutil calls and external providers.

## Docker host monitoring

The Linux backend container reports container-visible resources unless the host process namespace is explicitly exposed. Docker Desktop on Windows cannot provide an exact host metric through the Linux VM. For Linux deployments, run psutil on the host or add host process namespace/proc configuration appropriate to the deployment; do not present container values as host readings. The Compose file mounts `/proc` and `/sys` read-only and declares `pid: host` is not enabled by default because it may require elevated privileges.

## Project structure

```text
backend/app/{api,collectors,core,database,models,schemas,services,anomaly_detection,ai,websocket}
backend/tests
frontend/src/{components,pages,layouts,hooks,services,context,utils}
```

## Screenshots

Add dashboard, live monitoring, alerts, and AI assistant screenshots here.

## Known limitations

- CPU temperature depends on hardware/OS support.
- Docker Desktop exposes Linux VM metrics, not necessarily Windows host metrics.
- Isolation Forest requires sufficient multivariate history.
- Public config endpoints intentionally omit credentials.
- Schema initialization uses `create_all`; production upgrades should use migrations.

## Future enhancements

- User authentication and role-based access
- Alembic migrations
- Alert notification channels
- Long-term metric downsampling
- Multiple-host agent registration
- Structured LLM JSON responses
