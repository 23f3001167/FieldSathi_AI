# FieldSathi AI

**Speak. Capture. Verify. Report.** Team Synergyy - EY Techathon 7.0 - PS 2

FieldSathi AI is a local, Docker-supported prototype for collecting, validating and reviewing field evidence. Workers can capture a voice note, photograph and work-order details offline. The EvidenceGraph compares those sources, flags contradictions and keeps original evidence and review decisions available to supervisors. The included solar survey is synthetic because no official EY task pack was supplied.

## Native rehearsal ? 20 December 2026

**Hold finale sign-off.** Review [test results](TEST_RESULTS.md), [runbook](GRAND_FINALE_RUNBOOK.md), [traceability](REQUIREMENTS_TRACEABILITY.md), [AI results](AI_EVALUATION_REPORT.md), [security](SECURITY_AUDIT.md) and [performance](PERFORMANCE_REPORT.md) first. These dated records supersede earlier prototype notes. Synthetic demos cannot establish real Indian-language performance. No organizer pack was supplied. Docker configuration passed but runtime was unavailable.

For a fresh demo copy with no real database configured, use Python 3.12, uv, Node 24 and PowerShell. Run .\scripts\setup.ps1 once, then .\scripts\models.ps1 if Tiny is absent. Prepare Chromium before testing. The existing checkout already has local models. On a prepared checkout run the following from the root. Tests use private temporary data. Keep ISOLATED_TEST_DB unset.

~~~powershell
.\scripts\doctor.ps1 -Native
.\scripts\test.ps1
~~~

Start the application from the root in separate PowerShell windows after the build. The standalone frontend and native backend were tested together on temporary data using ports 3188 and 8110.

~~~powershell
.\scripts\start.ps1
~~~

~~~powershell
Set-Location frontend
node start-local.mjs 3000
~~~

Open http://127.0.0.1:3000 and check http://127.0.0.1:8110/api/v1/health. See the runbook for account preparation and the pending Docker route. Do not run both stacks on the same ports.

## Docker and Make ? requires running engine

Requirements: Docker Desktop with the Linux engine running, GNU Make, and Git. From the repository root:

```powershell
make init
make up
```

`make init` creates a private `.env` and required local directories. `make up` builds both application images, runs PostgreSQL migrations and starts the complete `ey-project` Compose stack. Open:

- Frontend: http://127.0.0.1:3000
- API and Swagger: http://127.0.0.1:8110/docs
- API health: http://127.0.0.1:8110/api/v1/health

Demo account names are `worker`, `supervisor` and `admin`. The generated `DEMO_PASSWORD` is in `.env`; never commit or share that file. The Docker images are `ey-project:backend` and `ey-project:frontend`.

## Hosted deployment

`render.yaml` defines the hosted FastAPI backend and managed PostgreSQL database for Render. The backend Docker image runs Alembic migrations and seeds the synthetic demo account on startup. Set `DEMO_PASSWORD` as a private Render environment value during Blueprint creation; do not put it in Git.

Current deployed services:

- Frontend: https://field-sathi-ai.vercel.app
- Backend: https://fieldsathi-api-u9pe.onrender.com
- Backend health: https://fieldsathi-api-u9pe.onrender.com/api/v1/health

For Vercel, import the `frontend` directory as the project root and set `API_INTERNAL` to `https://fieldsathi-api-u9pe.onrender.com`. The frontend rewrite forwards `/api/v1/*` to that backend. The frontend opened successfully during the deployment check. Render was present as deployed, but its health endpoint timed out during the check, consistent with a sleeping free instance; wake it and retry the health URL if the first request is slow.

## Make command reference

| Command | Purpose |
| --- | --- |
| `make help` | List the main supported commands |
| `make init` | Create `.env`, `var` and `var/models` for Docker |
| `make config` | Validate Compose without starting containers |
| `make pull` | Pull the PostgreSQL base image |
| `make build` | Build backend and frontend images |
| `make up` | Build, migrate and start the full stack |
| `make down` | Stop containers and keep database volumes |
| `make restart` | Stop, rebuild and start the stack |
| `make ps` | Show service status |
| `make logs` | Follow the last 100 lines of all logs |
| `make shell` | Open a shell in the backend container |
| `make migrate` | Run Alembic migrations |
| `make seed` | Seed demo users and the demo assignment |
| `make test` | Run native and Docker backend checks |
| `make test-native` | Run Ruff, pytest, frontend checks and Playwright |
| `make test-docker` | Run backend tests in the built image |
| `make doctor` | Check local tools, migrations and Compose |
| `make native-backend` | Start FastAPI without Docker |
| `make native-frontend` | Start Next.js without Docker |
| `make archive` | Archive the current Git HEAD into `var/` |
| `make reset` | Stop containers and delete volumes; destructive |

On Windows, install GNU Make through Git for Windows, Chocolatey or WSL. Every Make target has a direct Docker or PowerShell equivalent, so the project can also be operated without Make.

## Docker architecture

Compose starts four services in dependency order:

1. `postgres` - PostgreSQL 16 data store with a health check.
2. `migrate` - applies Alembic migrations and optionally seeds demo data.
3. `backend` - FastAPI, SQLAlchemy, LangGraph, OCR, speech extraction and report generation on port 8110.
4. `frontend` - Next.js production server on port 3000, proxying API requests to the backend.

Named volumes preserve PostgreSQL data (`pg`) and uploaded originals (`originals`) across `make down` and container recreation. `make reset` removes these volumes and should only be used when a fresh database is required.

## Native development alternative

Docker is the supported default. For native development, use PowerShell and Python 3.12, uv and Node 24:

```powershell
.\scripts\setup.ps1
.\scripts\models.ps1
.\scripts\start.ps1       # backend, terminal 1
.\scripts\start.ps1 web   # frontend, terminal 2
```

Native setup uses SQLite by default. Do not run native and Docker services simultaneously because both use ports 8110 and 3000.

## Testing and quality checks

```powershell
make config
make test
```

The native suite covers Ruff, backend authentication and workflow tests, frontend lint/type/build checks and Playwright. Docker tests run the backend suite inside the built image. See [TEST_RESULTS.md](TEST_RESULTS.md) for recorded results and [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) for implementation status.

## Application capabilities

- Worker, supervisor and administrator role-based workflows.
- Organisation-level access control and assignment scoping.
- Declarative task packs with EvidenceGraph contradiction detection.
- Local OCR, speech-to-text, image quality and duplicate checks.
- Mandatory correction and supervisor clarification for uncertain evidence.
- Offline IndexedDB capture, full reload and duplicate-safe synchronization.
- PDF and JSON evidence dossiers with linked original files.
- Operational analytics and a local financial simulator.
- Docker Compose deployment with PostgreSQL and persistent volumes.

The prototype uses local CPU inference and no paid AI APIs. Speech accuracy is limited for Indian-language and mixed-language samples, so manual confirmation remains mandatory. It is not hardened for public hosting and does not provide engineering certification.

## Repository guide

- [DEMO_SCRIPT.md](DEMO_SCRIPT.md) - presentation walkthrough.
- [MY_COMPLETE_PROJECT_GUIDE.md](MY_COMPLETE_PROJECT_GUIDE.md) - architecture and implementation guide.
- [TEST_RESULTS.md](TEST_RESULTS.md) - test evidence and limitations.
- [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) - implemented, tested and planned work.
- [taskpacks/schema.json](taskpacks/schema.json) - task-pack contract.
- [data/synthetic_samples](data/synthetic_samples) - explicitly synthetic test evidence.

## Security and data notes

`.env`, databases, caches, model weights and generated runtime data are ignored by Git. Use synthetic data for demonstrations. Before any real deployment, replace demo authentication, use HTTPS, encrypt offline storage, configure secure cookies, add production secrets management and complete a security review.
