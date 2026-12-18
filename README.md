# FieldSathi AI
**Speak. Capture. Verify. Report.** Team Synergyy • EY Techathon 7.0 • PS 2

Local prototype for collecting and reviewing field evidence. The single solar survey is synthetic, not an EY task pack. An active pack supplies the checklist. A voice note, image and work order can disagree. Even two matches cannot override the third source. Uploaded originals and past decisions remain available to assigned reviewers.

## Windows quick start
In PowerShell, from this repository, use uv, Python 3.12 and Node 24. The existing checkout has a configured .env and local models. On a fresh checkout:

```powershell
.\scripts\setup.ps1
.\scripts\models.ps1
```

Run these in separate terminals, both at the project root.

```powershell
.\scripts\start.ps1
.\scripts\start.ps1 web
```

Open http://127.0.0.1:3000 and http://127.0.0.1:8110/docs. For offline demonstrations use a production build (guide chapter 13). Account names are worker, supervisor and admin. Open the local .env privately in an editor for DEMO_PASSWORD. The random shared password is only for this development seed. Do not share .env or use real personal data. Changing it after seeding does not update account hashes.

## Compose alternative
Stop native services first. With Docker Desktop running and the same .env and var/models prepared:

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Separate PostgreSQL storage starts with its own seed. Docker Desktop verified on 18 December 2026. The Compose project is ey-project. Its local image tags are ey-project:backend (also used by migrate) and ey-project:frontend. Stop the stack before running the native test script to free port 8110. See [developer guide](MY_COMPLETE_PROJECT_GUIDE.md), [presentation steps](DEMO_SCRIPT.md), [test evidence](TEST_RESULTS.md) and [status](PROJECT_PROGRESS.md).

## Implementation
Next.js, TypeScript and IndexedDB → same-origin proxy → FastAPI, SQLAlchemy, SQLite or PostgreSQL. LangGraph checks evidence against declarative pack rules. RapidOCR and faster-whisper run locally on CPU. ReportLab exports an event-linked dossier. No paid APIs. No engineering evaluations or certifications.

Start with data/synthetic_samples and one fresh visit. Speech accuracy is limited, especially for Indian languages. Manual correction is essential. The prototype uses synchronous inference, local files and opt-in unencrypted offline storage. It is not hardened for public hosting.
