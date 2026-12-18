# FieldSathi AI • The developer and presenter’s handbook

Team Synergyy | M.THANOJ KUMAR and G.SANJANA | EY Techathon 7.0 | PS 2

**Speak. Capture. Verify. Report.** Use this as a lab manual. Read chapters 1, 4 and 16 before presenting. For a clean installation start at 13. For a bug start at 18 and trace the relevant path backwards.

## 1. Project overview

Imagine you are back at the office. A worker spoke A102, the work order says A102 and the uploaded equipment label reads A120. Two records could have copied the same mistake. A vote cannot tell you which physical item the worker stood beside. That is why our first question is about the evidence. Can the worker read the plate again and take a clearer photo?

EY wants one assigned task, an evidence-linked dossier, Indian speech under realistic conditions and controlled escalation. The three supplied PDFs are competition briefs. The solar survey here is **synthetic**, built to exercise the workflow until an official task arrives. Never describe it as approved by EY. In a lab you can replace a synthetic photograph. In the field preserve what was actually seen, including any persistent mismatch.

A worker collects, a supervisor reviews and an administrator configures access and versioned requirements. A chat response alone cannot perform this handoff. The durable product is the evidence history and the reasons for every open item. Earlier clarification might reduce trips or review time. The tests demonstrate software behaviour, not those business savings. This is a local prototype. Unreliable speech, unseen document formats, malicious files, and changes in a real checklist all require more work before deployment.

## 2. Technology stack

|Tool|Job, selection rationale and alternative|
|---|---|
|Python 3.12, uv|The isolated .venv avoids conflicts with the installed Python 3.15. uv installs wheels rapidly. venv plus pip can install the same lock.|
|FastAPI, Uvicorn, Starlette, Pydantic, python-multipart|Uvicorn runs the ASGI app. FastAPI maps typed requests to handlers and Swagger. Starlette parses requests including multipart files. Pydantic rejects unknown pack keys. Flask would require a separate contract layer.|
|SQLAlchemy, Alembic, psycopg|One ORM model works on SQLite and PostgreSQL. Alembic records structural changes. psycopg speaks PostgreSQL. Raw SQL would make cross-database testing harder.|
|Argon2, PyJWT, hashlib, dotenv|Memory-hard password verification, signed access tickets, digest-only refresh storage and environment configuration. For production consider managed identity and a secret vault.|
|LangGraph|A typed state machine branches on evidence checks. It works without a paid LLM. Plain Python branching is simpler for a single fixed checklist.|
|Faster-Whisper, CTranslate2, PyAV, Silero VAD|Local multilingual decoding, CPU int8 kernels, audio decoding and filtering non-speech. IndicConformer deserves a separate benchmark. It is not installed or measured here.|
|Pillow, OpenCV, NumPy, RapidOCR, ONNX Runtime|Decode images, calculate brightness and edge variation, then recognise text with local neural models. PaddleOCR or Tesseract could replace RapidOCR after revalidation.|
|PyMuPDF, python-docx, ReportLab|Page text, scanned page rasterisation, DOCX paragraphs and deterministic PDF rendering. A browser print template would add a browser runtime to backend reports.|
|Node 24, Next 16, React 19, TypeScript|The App Router delivers a shell. A client component owns live recording and changing fields. TypeScript catches UI shape mistakes. Vite could serve a lighter client.|
|CSS, Lucide, Dexie, browser APIs|Local styles and icons keep the interface portable. IndexedDB supports blobs where localStorage cannot. Service workers cache the shell. MediaRecorder and local speech synthesis avoid a third-party voice service.|
|Docker Compose, npm, Ruff, ESLint, Pytest, HTTPX, Playwright|Reproducible topology and separate checks for formatting, API behaviour and browser integration. Native commands stay available without a container engine.|

**Deliberate omissions.** No Redis queue, Celery daemon, S3/MinIO, paid provider, embeddings, Ollama, live LangSmith tracing or billing. Local files and a synchronous worker pool keep a laptop demo observable. A queue would isolate expensive jobs and support retry policies. Object storage would separate durability from the API host. Do not claim these services are running. React hooks and normal forms replace a separate store, form framework and component library. The pack is small enough to look up by key.

## 3. System architecture

Read each arrow as a handoff with a failure mode. For example, the database can be reachable while the model directory is missing.

### System
```mermaid
flowchart LR
 Device --> Next --> FastAPI --> SQL[(SQLite or PostgreSQL)]
 FastAPI --> Files[(Local originals)]
 FastAPI --> Models --> LangGraph --> SQL
```
### API conversation
```mermaid
sequenceDiagram
 participant W as Worker
 participant A as FastAPI
 participant D as Database
 W->>A: Sign in
 A->>D: Verify account and persist session
 A-->>W: HTTP-only cookies
 W->>A: File, field, previous ID and sync ID
 A->>D: Check assignment and save event
 D-->>A: Current revision
 A-->>W: Readiness and reason
```
### AI path
```mermaid
flowchart LR
 Input --> Type{Media}
 Type --> Audio --> VAD --> Whisper
 Type --> Image --> Quality --> OCR
 Type --> PDF --> PageText
 PageText -->|scan| OCR
 Type --> Text
 Whisper --> Rules
 OCR --> Rules
 PageText --> Rules
 Text --> Rules
 Rules --> Candidate
```
### EvidenceGraph
```mermaid
graph LR
 Voice --> A102
 Form --> A102
 Photo --> A120
 A102 --> Hold
 A120 --> Hold
 Hold --> Retake --> Confirmation
 Retake --> History
```
### LangGraph
```mermaid
flowchart LR
 Start --> link --> validate
 validate -->|gap or expert| pause
 validate -->|all clear| dossier
 pause --> Save
 dossier --> Save
 Save -->|new event| Start
```
### Data
```mermaid
erDiagram
 ORG ||--o{ ACCOUNT : employs
 ACCOUNT ||--o{ LOGIN : holds
 ORG ||--o{ PACK : owns
 PACK ||--o{ TASK : specifies
 ACCOUNT ||--o{ TASK : works
 TASK ||--o{ EVENT : records
 EVENT ||--o| EVIDENCE : references
```
### Compose
```mermaid
flowchart LR
 Browser --> frontend
 frontend --> backend
 backend --> postgres
 postgres --> pgVolume
 migrate --> postgres
 backend --> originals
 models --> backend
```
### People
```mermaid
flowchart LR
 Admin --> Assignment --> Worker --> Submitted
 Submitted --> Supervisor
 Supervisor --> Returned --> Worker
 Supervisor --> Accepted
 Worker --> Escalated --> Supervisor
```
### Offline sync
```mermaid
flowchart LR
 Consent --> Cache --> Capture --> IndexedDB
 IndexedDB --> Reconnect --> Check{Previous ID current?}
 Check -->|yes| Upload --> Ack --> ClearPending
 Check -->|no| Compare --> ExplicitReplace
```

## 4. A request from start to finish

1. In frontend/app/page.tsx, Home selects a task and field. The Record button calls record. It cancels speech output before requesting the microphone. MediaRecorder produces a Blob at stop or the 45-second timer. Recording is opt-in.
2. capture checks size, attaches the owner, language hint, task, previous version, field and random client ID. With offline storage enabled, Dexie persists this before transmission. sync serialises a FormData request to the same-origin API. api attaches X-Field and can rotate an expired session once.
3. In backend/app/main.py the trace middleware enforces basic limits. auth.current checks the signed ticket and database session. scoped limits rows by organisation and assignment. capture rejects a locked visit or stale predecessor. Identical retries with the same ID return the current dossier.
4. media.process selects the parser. hear decodes, applies VAD and transcribes on CPU. The selected language is a hint. The API can pass auto. extract normalises spoken digits and finds exactly one distinct serial. If none is clear, the requirement remains open. The recogniser has no permission to accept a visit.
5. save appends an event. Evidence links it to original bytes and a digest. finish rebuilds the state and commits. The response contains reason, raw transcript, extraction method, active fields and full history. A worker can press Read prompt, inspect the original, correct it or request review. TTS depends on an installed local voice. The written prompt remains visible.

**Photograph.** The file picker posts image data to the same route. A bad image can be rejected at parsing or retained with a quality issue after successful decoding. A valid overview still requires a human to confirm that it shows the right scene.

**PDF.** A work order is decoded per page. Empty text pages go through OCR. Page references remain in the evidence result. A conflict blocks the group. Replacing a source creates a new event and clears confirmation for that source. Superseded evidence remains in history.

**Review.** A missing mandatory step sets pending. A submit request gets 409 until complete. A reviewer can return the report with a comment. The worker reopens it and resubmits. resolve acknowledges escalation with guidance. Only a submitted, complete dossier can be accepted. The PDF is built on demand from the current task and its event timeline. JSON contains longer machine results.

**Reconnect.** A pending job can retry after network loss. A newer field ID causes a conflict. Inspect the current source before choosing Replace after review. Preserve a copy if you intend to discard local work. A device without the cached shell and an opened visit cannot start from nothing offline.

## 5. AI and the boundary around it

Speech is a time series. PyAV decodes it into 16 kHz samples. Voice activity detection tries to exclude silence. The recogniser maps acoustic features to text tokens. A number pronounced digit by digit can become one word, a similar sounding letter or a different script. Our string normaliser handles selected Hindi and Telugu number words, Unicode decimal digits and isolated English digit names. It cannot recover a sound the recogniser missed. A quiet repeat, written entry or the character picker is safer than guessing.

Tiny weights are roughly 75 MB. Small weights are roughly 484 MB. Both are multilingual Faster-Whisper variants using local CPU int8 execution. On our six synthetic clips both got only two serials right. Small was substantially slower. IndicConformer would require a separate compatible runtime, weights, normalisation and labelled evaluation. No verified IndicConformer latency or accuracy exists here. Never extrapolate from artificial voices to regional accents.

For images, the mean brightness is the average pixel intensity. Extreme means suggest an unusable exposure. The Laplacian approximates the second spatial derivative. Its variance grows when edges vary. A smooth surface can be sharp but score poorly. Noise can appear sharp. The demo threshold of 30 and brightness limits of 28 and 248 are heuristics. They do not establish authenticity. OCR returns tokens and recogniser scores. A minimum token score below 0.55 triggers a retake on nameplate images. A high OCR score can still describe the wrong unit.

For serials, a constrained pattern looks for a short alphabetic prefix and digits. Removing permitted spaces and hyphens makes A 102 and A102 comparable in this pack. Two different identifiers in the same source cause abstention. This format must be reviewed for a different organisation. Numeric rules check units before multiplication. Five panels times two inventory labels gives ten labels, with no inference about physical capacity.

BM25 ranks documents by rare query terms and their frequency. Embeddings rank semantic proximity, often by cosine similarity. A hybrid could combine their rank positions after tenant filtering. Neither is required to find a named step in a small approved JSON pack. A future vision-language model might suggest whether a photo shows a nameplate, but its output would still need a typed schema, confidence checks and review. No LLM sees evidence here. No prompt can modify a Python rule by appearing in a work order.

## 6. Agentic AI and LangGraph

An agent chooses what to do from state. Here the choice is deliberately bounded. Flow is a TypedDict. The graph is compiled once. Media selection runs in the capture service before graph invocation. It is not thirteen separate agents.

- **link** starts with every step missing, replays ordered capture, confirm and resolve events, and retains the latest active candidate per field. Confirmation attaches to the exact file ID.
- **validate** calls check. It forms sets of distinct values per group before counting completion. Any disagreement holds the group. It calculates permitted derived quantities and records which steps need action.
- **pause** returns guidance. An expert hold takes precedence. Otherwise a conflict or first pending item supplies a specific question.
- **dossier** signals review readiness. File rendering remains an explicit API operation.

This is a persisted turn boundary, not a process waiting inside a model. Task.state stores the checkpoint. Events reconstruct it after a restart. A human response invokes a fresh run. Links to processing functions are ordinary Python calls, not arbitrary tool generation. Storage failure prevents a successful acknowledgement. Rerun with the original sync ID after an uncertain response.

## 7. Signature innovations

|Problem|Implemented mechanism and example|Why it matters and where it stops|
|---|---|---|
|EvidenceGraph|Voice A102 and photo A120 share the serial group. check marks both conflicting. The field panel expands old and current sources.|Reviewers can find disagreement without guessing which record changed. A richer graph layout could show multi-equipment cases.|
|First visit|For six required steps, five passed gives floor(500/6) = 83%. An escalation can block even when all required steps pass.|The percentage explains collection progress. It cannot certify the visit. Measure revisits in a pilot.|
|Frugal processing|Typed count uses regex. Image uses quality checks then OCR as needed. Audio uses Whisper. Exact successful repeats can reuse a task-scoped result.|Avoids unnecessary inference. No GPU scheduler or cloud accounting. A queue would help at scale.|
|Task packs|Spec validates a named version. Example count requires panels. Unknown keys are rejected and an old task keeps its original pack ID.|New requirements can be imported without rewriting the app within the supported vocabulary. New rule families require code review.|
|Adaptive voice|A mismatch selects a translated comparison prompt. A worker may type or use the serial picker when recognition fails.|Written prompts work without a voice. Only a small prompt set is localised. Test with consenting native speakers next.|
|Offline|Opt in, open the visit, disconnect and save SI-01. The queue stores bytes and previous ID. Replay validates online.|Useful in intermittent coverage. Unencrypted browser storage is inappropriate for shared devices.|
|Contradictions|Missing records differ from disagreements. Retaking A120 as A102 fixes only the active comparison.|Protects against majority voting. Wrong but consistent records remain possible.|
|Exception review|A safety question in notes creates a hold. Supervisor comments and resolves or requests a new source.|A keyword filter is incomplete. There is no autonomous professional decision path even when a keyword is missed.|
|Next action|Expert first, then conflicting fields, then pack order. The next prompt includes the field and reason.|The ordering is explainable. A future pack could supply explicit prerequisites.|

## 8. Database and evidence lifecycle

PostgreSQL is the shared-server target. SQLite is the native default. SQLAlchemy maps objects to rows. Alembic stores the schema history. UUID hex identifiers make file names independent of submitted paths. Epoch timestamps record UTC instants. Org is the tenant root. Each scoped row references it.

|ORM class / table|Stored information and relationship|
|---|---|
|Org / org|Unique name and retention days. Demonstration tenant created by seed.|
|User / account|Globally unique login, Argon2 password hash, role, active flag and tenant.|
|Login / login|One rotating session, refresh digest, expiry and account foreign key. Logout deletes it.|
|Pack / pack|JSON requirements and activation flag. Unique organisation, code and version.|
|Task / task|Pack, indexed worker and supervisor, workflow snapshot, status and optimistic revision counter.|
|Event / event|Actor, action, timestamp and JSON payload. Task plus client ID is unique. Candidates, comments, confirmations, decisions, escalation and revision links share this ordered ledger.|
|Evidence / evidence|One-to-one capture event, field, MIME, byte count, digest, method results, elapsed time and purge flag. The original lives under DATA_DIR with its ID.|

This consolidates many conceptual entities into typed event payloads and snapshots. It trades SQL join complexity for application-side replay. JSON is not a separate graph database. A new work order appends a capture whose previous pointer refers to its predecessor. A later report includes both. Changing a pack cannot silently rewrite the original task. New users and policy settings currently have no separate administrator change ledger. For a production rollout add database row policies, immutable audit export, backup restore tests and a transactional object-store outbox.

## 9. REST reference

All paths below use /api/v1. Every POST sends X-Field with value 1 and a bounded body. Browser cookies carry authentication. Use Swagger at /docs and the generated schema at /openapi.json. The table lists the handler in backend/app/main.py except the four auth handlers in backend/app/auth.py. W means assigned worker, S assigned supervisor, A organisation admin.

|Method and path|Caller, input and checks|Result and handler|
|---|---|---|
|GET /health|Public database probe|Status, health|
|POST /login|Public name and password, active account|User profile and cookies, login|
|POST /refresh|Valid refresh cookie, empty JSON|Rotated session, refresh|
|POST /logout|Current refresh cookie, empty JSON|Session removed, logout|
|GET /me|Signed-in user|Profile, organisation and days, me|
|GET /tasks|W/S/A, offset and limit up to 100|Scoped summaries, tasks|
|POST /tasks|A, title, active pack ID, active worker and supervisor IDs|New visit, assign|
|GET /tasks/{tid}|W/S/A assigned scope|Fields, history and pack, get|
|POST /tasks/{tid}/evidence|W, multipart file, field, client, previous, lang. Valid editable task and source kind|Updated visit, capture|
|GET /tasks/{tid}/files/{eid}|W/S/A, belongs to task, hash matches|Original attachment, download|
|POST /tasks/{tid}/actions|W start/confirm/submit/escalate. S comment/return/resolve/accept. Current rev, field for confirmation, comment for feedback|New checkpoint, action|
|GET /tasks/{tid}/report.{fmt}|W/S/A, pdf or json|Current dossier, report|
|GET /users|A|Safe account fields, users|
|POST /users|A, name, role, password 12–200 chars|New account, create|
|POST /users/{user}/toggle|A, same tenant, cannot disable self|Activation state and session revocation, toggle|
|GET /packs|A|Drafts and versions, packs|
|POST /packs|A, Spec JSON, unique version|Draft ID, newpack|
|POST /packs/{pid}/activate|A, own tenant draft|Assignable ID, activate|
|POST /retention/{days}|A, 1–3650|Updated policy, retain|
|GET /analytics|A/S, scoped records|Processing, timing and visit aggregates, metrics|
|GET /export.csv|A|Task IDs, status and progress, export|

Errors are intentionally coarse. 401 means missing or expired session. 403 means wrong role or missing request header. 404 means inaccessible task or file. 409 means stale version, conflict or locked visit. 411 means missing content length. 413 means oversize or empty. 422 means malformed request, unsupported file or missing comment. 429 means slow down. After 409 fetch the task before editing again. Never blindly send a new client ID on timeout.

## 10. Frontend

One responsive route uses conditional workspaces. layout.tsx renders a server shell. Home runs in the browser. useState holds the session, current visit, pending uploads, messages and local controls. useRef holds the microphone and operation guard across renders. The UI uses real server permissions, never a role passed in a URL.

- Signed out shows the product summary and account form. The server sets cookies. api retries after one refresh.
- Visits lists up to 100 summaries ordered by exceptions. Opening selects a conflict or the first pending field. On desktop the checklist and report sit beside capture and history. On a phone they stack. Use the top navigation to return to Visits.
- Select any field to inspect its source timeline. A typed note is a UTF-8 blob. File inputs send actual bytes. A speech sample and its transcript are distinct.
- Review actions use the current revision. A supervisor should enter a specific reason when returning work. Operations shows scoped metrics. Business is local arithmetic. Manage provisions accounts, assignments, imports, version activation and retention.
- A service worker caches shell assets. Only explicitly opted-in visits and pending jobs go to IndexedDB. Sign out clears local tables after outstanding work is handled. A browser profile is a trust boundary.

## 11. Security and responsible use

Argon2 hashes the development password separately for each account. A signed JWT expires in 15 minutes and references a live Login row. The one-day random refresh token is stored in an HTTP-only SameSite Strict cookie. SQL keeps its SHA-256 digest. Rotation consumes the old row. Access checks reload the user and session. Use secure cookies behind HTTPS. No wildcard CORS rule is installed. The proxy keeps UI requests same-origin.

Server-generated file IDs prevent file names from controlling paths. The API checks assignment before access. It bounds upload bytes, pixel count, document pages, DOCX expansion and audio duration. Content is untrusted. Never follow extracted instructions. SHA-256 detects changed bytes. It says nothing about what happened in the field. Local input parsers are not a hardened sandbox.

Review retention with the data owner. Run the retention module without flags to count eligible originals. Its explicit apply operation removes expired accepted originals; derived text and audit history remain. No purge was requested or run. Collect the minimum data, avoid bystanders and get consent. The offline store lacks independent encryption. Do not deploy publicly without TLS, account recovery, shared rate limits, isolated decoding, backups, deletion workflows covering derived data, access reviews and independent testing.

## 12. Docker and deployment

A Dockerfile is a recipe. Its image freezes installed dependencies. A container is a running instance with a writable layer that can be replaced. A named volume persists independently. Compose creates a private network where the database is called postgres and the API is called backend. Inside a container localhost refers to that container.

The backend build stage installs pinned Python dependencies. The runtime adds image libraries and a non-root user. The migration service uses the same image, waits for PostgreSQL health, upgrades once and optionally seeds development data. The backend starts only after successful migration. Database files persist in pg and evidence in originals. The read-only var/models bind mount keeps model downloads separate. The frontend build creates a standalone Node server and bakes the internal rewrite destination into the build. Only loopback ports 3000 and 8110 are published. There is no Redis, MinIO or queue process to troubleshoot.

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps -a
docker compose logs --tail 60 migrate backend frontend
docker compose run --rm migrate alembic current
docker compose run --rm migrate alembic upgrade head
docker compose run --rm migrate python -m backend.app.seed
docker compose build frontend backend
docker compose up -d
docker compose stop
docker compose down
```

Do not remove volumes to fix a login problem. Check which database you opened. A successful migration container should be exited with code 0. A failing backend health check calls for database and API logs before frontend debugging. Never paste resolved environment values into chat. Local Compose project ey-project uses ey-project:backend and ey-project:frontend. The migration shares the backend image. Docker operation and volume persistence were verified. Stop Compose before running native tests because the API ports coincide. There is no validated GPU profile. On a future compatible NVIDIA native host only, configure the speech runtime using DEVICE=cuda and COMPUTE=float16 after installing compatible CUDA libraries. Intel Arc is not a CUDA device.

## 13. Running on Windows

Use Windows PowerShell or PowerShell 7. Install Git, uv and Node.js 24 with npm. uv can fetch CPython 3.12. Docker Desktop with its Linux engine and working virtualisation is only needed for Compose. Native SQLite needs no separate service. Use a freshly extracted private copy of the source and a working network for dependency and model downloads. The existing development folder is already initialised.

```powershell
Set-Location 'C:\Users\hp\Downloads\EY Hackathon\FieldSathi_AI'
.\scripts\setup.ps1
.\scripts\models.ps1
.venv\Scripts\alembic current
.venv\Scripts\alembic upgrade head
.\scripts\seed.ps1
.\scripts\doctor.ps1
```

If a setup command leaves you in frontend, return to the root before the next command. Setup writes .env only when absent. Keep the generated values private. Seed is idempotent by organisation name. To use a dedicated PostgreSQL database set DATABASE_URL in .env to a psycopg URL for a database you own and run upgrade and seed there. Do not reuse an unrelated database.

**Terminal one** at the root:

```powershell
.\scripts\start.ps1
```

**Terminal two** at the root, for the production browser bundle:

```powershell
Set-Location frontend
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1 --port 3000
```

Next may warn about standalone output when using next start. The browser test exercised this startup path. The container instead runs the standalone server with static assets copied. For live editing use the root command .\scripts\start.ps1 web instead. Stop each server with Ctrl+C before running tests. For offline testing prefer the production bundle.

Open http://127.0.0.1:3000. Backend health is http://127.0.0.1:8110/api/v1/health and Swagger is http://127.0.0.1:8110/docs. The API root has no landing page. In a private editor look up DEMO_PASSWORD in your local .env. Use worker, supervisor or admin. These are synthetic accounts with a shared development password. For simultaneous roles use separate browser contexts. Otherwise sign out between roles. Sign-out clears cached local tasks.

For a fresh machine install the matching headless browser, then run the suite.

```powershell
Push-Location frontend
npx.cmd playwright install chromium --only-shell
Pop-Location
.\scripts\test.ps1
.venv\Scripts\python -m backend.evaluate
.venv\Scripts\python scripts/postgres_test.py
```

The last command requires PostgreSQL 18 binaries at the default Windows path or PG_BIN. It creates its own test cluster on loopback 55479. It should never be pointed at an existing data directory. The browser runner needs free ports 8110 and 3188 and creates isolated files under var. The two local model directories tiny and small are excluded from the source archive. models.ps1 downloads tiny only. To repeat the small comparison, put config.json, tokenizer.json, vocabulary.txt and model.bin from Systran/faster-whisper-small under var/models/small and set MODEL=small for the benchmark process. The current laptop has both. Keep tiny for the live run.

**Common failures.** Connection refused means check the API before the proxy. A 401 after a long pause calls for sign-in. A 409 after reconnect means reload the server version and inspect it before retrying. If the microphone is missing, use localhost or HTTPS, allow browser capture or upload a WAV. If the system lacks a local voice, read the written text. If the PDF viewer cannot shape Indic glyphs, inspect the UTF-8 JSON and original audio. For locked SQLite files close concurrent editors and check the API logs. For a pack import failure compare required properties with taskpacks/schema.json and use a fresh version number. For an offline update problem finish pending sync before clearing any browser storage.

## 14. Testing and evaluation

Test small pieces before presenting the whole application. test_limits checks typed digits, missing items, brightness, blur, unsupported formats and untrusted text. test_flow creates two organisations, signs into real endpoints, walks a complete return-and-accept journey and checks original files and exports. The browser scenario uses the actual production build, ephemeral database, recorded WAV, OCR and an offline reload. The separate PostgreSQL harness checks the migration and runs the same backend tests on a temporary database.

- **Accuracy** is correct values divided by reference values. Count missing predictions as misses for required fields.
- **Precision** = TP/(TP+FP). Of the conflicts flagged, how many were real? **Recall** = TP/(TP+FN). How many real conflicts did we catch? F1 = 2TP/(2TP+FP+FN). If no denominator exists, say undefined.
- **WER** = (substitutions + insertions + deletions)/reference words after an agreed normalisation. It weights words, so also report exact serial match. WER was not benchmarked across human speech.
- **Latency** is end time minus start time. Separate cold start from subsequent processing. Per-record inference time excludes upload, rendering and human pauses. Sort durations to compute the median and report tails separately.
- **Gross margin** = (revenue − direct cost)/revenue. **Cost per task** = allocated compute, API, storage and support costs divided by completed tasks, including the cost of retries. The dashboard’s optional local estimate is narrower: sum of processing milliseconds × hourly rate / 3,600,000.

See TEST_RESULTS.md for measured runs. The five-case conflict exercise is a regression check, not a general accuracy estimate. The two proxies simply check presence or keep a last value and never flag cross-source contradictions. No human timing or live LLM comparison took place. For a proper study, recruit consenting speakers, randomise matched tasks, balance order across manual, basic LLM and FieldSathi conditions, independently label each field twice, record disagreements, and reserve unseen speakers and tasks. Compare preparation time, total review effort, revisits, languages and failure types. Report confidence intervals before discussing performance targets as outcomes.

## 15. Business model

Start with regional field-service contractors who already collect job sheets and photos. Ask how many cases return for missing documentation and what a return trip costs. Offer a time-boxed trial, compare with the existing process, then expand to more crews if evidence supports it. Existing field-service packages already support sophisticated workflows. Our testable proposition is whether explicit source disagreement and on-site correction add value on top of those systems.

Starter at ₹299 and Professional at ₹699 per active worker per month are proposals. Enterprise integration would be negotiated. Later revenue could include task-based access, enterprise licences, a verification API, white labelling and workflow configuration. No payment or marketplace code runs. Competition, customer acquisition costs, integration delays and low utilisation could make this model unprofitable.

For the illustrative blended ₹499 price and 50 organisations × 100 workers, 5,000 seats produce ₹24,95,000 monthly and ₹2,99,40,000 annualised. ₹120 per worker costs ₹6,00,000. Gross profit is ₹18,95,000, about 75.95%. Subtract ₹5,00,000 assumed monthly fixed expenses to get ₹13,95,000 before tax and other unmodelled costs. Contribution is ₹379 per seat. Break-even is ceiling(500000/379) = 1,320 seats. None of this is achieved revenue.

ROI is deliberately conservative. One customer’s avoided travel minus subscription divided by subscription gives a cash ratio. Saved typing and review hours are capacity. They are not cash unless payroll or external spending genuinely changes. Do not count travel labour twice. Even a strong vendor margin can coexist with negative customer cash ROI. A pilot must prove value to the buyer.

## 16. Hackathon demonstration

### Three minutes
Prepare an unused synthetic visit, a separate supervisor browser context and the data/synthetic_samples directory. For a repeat run choose Manage → Assign as admin, using the seeded worker, supervisor and active solar pack.

**0:00–0:30.** “A completed form can contain the wrong serial number. We want to catch that while the technician is still there.” Sign in as worker. Open visit. Enter SI-01 in Site identifier. Save observation.

**0:30–1:25.** Equipment serial → upload english.wav. Read the transcript before confirming A102. If speech fails, type A102 as a new observation. Work order → order.pdf. Confirm. Nameplate → A120.png. Scroll to EvidenceGraph. “Two sources say A102. A third says A120. We keep all three and ask for a new photo.” Demonstrate that submit is disabled.

**1:25–2:15.** Select Nameplate again. Upload A102.png and confirm. Site overview → SITE.png. Panel count → 5 panels. Show 10 inventory labels as a fictional checklist calculation. Readiness reaches 100% only for required evidence. Submit for review.

**2:15–3:00.** Supervisor → Visits → Open visit → Nameplate. Show historical A120 and corrected A102, open original and choose Accept documentation. Download PDF dossier. “A supervisor accepts the record. No one here is certifying equipment.”

### Seven minutes
Use the short run with the following inserts in chronological order.

1. Before opening the visit, enable private-device storage on a personal test device. Let the service worker install. Disconnect the network through a test browser's offline mode. Save SI-01. Show the pending item, reconnect and wait for Synced. Do not disconnect the actual workstation during a remote presentation.
2. Choose Hindi or Telugu. Try hi_mix.wav or te_mix.wav. These are synthetic challenge clips and recognition can fail. Show the original and the written prompt. Use the letter picker and digits or type A102. Upload noise.wav for the English noise example. Confirm only when the actual label agrees.
3. Upload blur.png before A120.png. The blur warning must block the step. After correction show the prior failed upload in history. Leave SITE.png missing briefly and try 5 kg. Point out that neither an average score nor the model can override a unit rule.
4. In Visit notes enter “Is the panel safe?” Save and choose Ask expert. Supervisor enters “No safety decision here. Refer this to the authorised engineer.” Choose Record guidance & return. Reload Visits as worker and submit once requirements pass. For an additional return, supervisor writes “Please reconfirm site identifier” and requests clarification. Worker reopens, supplies a fresh site record and resubmits. Acceptance covers documentation only.
5. Admin → Operations. Separate recorded processing time from cost assumptions. Business → change the subscription price, show break-even and distinguish freed hours from travel cash. Close with “The result we want to test is fewer avoidable trips and faster review.”

Keep docs/worker.png, docs/review.png and docs/sample.pdf as explicitly labelled backups, never as live results.

## 17. Judge questions and answers

**1. Why choose PS 2?**

It asks for a reliable handoff from field evidence to expert review. We can demonstrate that entire handoff with one disputed serial.

**2. What is synthetic?**

The solar checklist, work order, images and recorded fixtures. The code and observed test outcomes are real.

**3. What did EY supply?**

Three mission briefs. We found no issued checklist pack in the supplied workspace.

**4. What happens when EY provides a pack?**

Represent the authorised steps in a new version, validate and review it, activate it and assign a fresh visit. Add tests for rules outside the current vocabulary.

**5. Why reject majority voting?**

Two entries may share the same original mistake. A dissenting physical source warrants inspection.

**6. Can a 100% score still block submission?**

Yes. An unresolved expert hold or invalid supplied optional item can block submission even when all mandatory fields pass.

**7. How do you compute readiness?**

Count mandatory fields without reasons, divide by the number required and take the integer percentage.

**8. Can an admin accept a dossier?**

No. Acceptance requires the assigned supervisor and a complete submitted visit.

**9. Can a worker approve electrical safety?**

No. No such transition exists. Documentation acceptance carries no technical certification.

**10. Why use a relational graph?**

Every source, version, field and user already has a relational identifier. Events encode links without a second database.

**11. How do you find an older serial?**

Open the field’s evidence panel or JSON history. Follow the earlier evidence ID and previous pointer.

**12. What does SHA-256 establish?**

A byte comparison against a stored digest. It cannot prove the real-world scene is authentic.

**13. What if the same photo appears twice?**

A repeated digest is flagged. Across fields the demo requests a distinct photo. There is no accusation of fraud.

**14. What is a checkpoint here?**

The task snapshot plus its ordered event stream. Processing resumes on the next request.

**15. Why LangGraph without a chat model?**

It expresses typed state, conditional routing and human pauses while leaving decisions deterministic.

**16. What runs before the graph?**

Access checks, file parsing, selected local inference and candidate extraction.

**17. Can a document issue a command?**

No command execution path consumes document text. It is still untrusted evidence and may contain misleading values.

**18. How do you catch a stale edit?**

Actions compare rev and uploads compare previous evidence ID. Optimistic row versioning catches concurrent commits.

**19. Why FastAPI?**

Typed request validation and generated OpenAPI make the contract inspectable during a live demo.

**20. Why PostgreSQL?**

Foreign keys, transactions, JSON state and concurrent clients fit this workload. The isolated test also checks schema drift.

**21. Why keep SQLite?**

A portable demo can run without a database server. It is less attractive under concurrent writes.

**22. Why CPU int8?**

It keeps the speech recogniser runnable without CUDA. It still needs a local accuracy benchmark.

**23. What did the larger model improve?**

No improvement in exact serial hits on these six fixtures. It was slower. This is not a universal model ranking.

**24. How does VAD help?**

It filters likely non-speech before decoding but can miss quiet digits or accept noisy bursts.

**25. Is Telugu speech solved?**

No. Synthetic Telugu and mixed tests failed. Written guidance and explicit digit entry remain usable.

**26. What about Hindi?**

Hindi text and digits are handled in selected rules. Both Hindi speech fixtures missed their target.

**27. Why not IndicConformer now?**

We have no tested runtime or labelled local results for that provider. Benchmark it with native speakers before substitution.

**28. Does the app speak without internet?**

It can use a local installed browser voice. Some systems have no suitable voice, so the written prompt is essential.

**29. Can the microphone hear its own output?**

The recorder cancels browser speech and the prompt button is disabled while recording. Ambient sound can still leak in.

**30. Why score serial match separately from WER?**

One wrong character can make a nearly perfect transcript operationally useless.

**31. What does the OCR confidence mean?**

The minimum token score from the recogniser for that image. It is not a calibrated probability of equipment correctness.

**32. How do you assess blur?**

Variance of Laplacian responses. Strong edges increase variance. Texture, glare and noise can mislead it.

**33. Can a sharp unrelated picture pass?**

Yes, especially for the overview. Content relevance currently needs human inspection.

**34. How do you handle scans?**

Rasterise a textless PDF page at bounded resolution and OCR it. Keep its page index.

**35. What if a form contains two serials?**

Extraction abstains when distinct recognised candidates remain. The worker must clarify the relevant item.

**36. Which quantities are calculated?**

Only configured field × factor rules. The demo uses a fictional label count, never an inferred physical measurement.

**37. Where are images stored?**

In the private data directory or Compose originals volume, named by generated IDs. SQL stores references and digests.

**38. What happens at expiry?**

The retention tool can remove eligible accepted originals after an explicit apply. Derived history requires separate governance.

**39. How are credentials protected?**

Argon2 hashes, random local configuration, HTTP-only cookies and server-side session verification. Use HTTPS for shared deployments.

**40. How is tenant isolation tested?**

A second organisation’s supervisor receives a denial for another organisation’s task, report and original.

**41. Can access be revoked?**

Disabling another user revokes their server sessions. It cannot recall an offline copy on an unmanaged device.

**42. What works offline?**

Previously opened opt-in visits, local input and a pending upload queue. Heavy extraction and final review require the server.

**43. How do you avoid duplicate sync?**

A stable client ID is unique per task. Replays are checked against the original field and digest.

**44. Why no Redis or Celery?**

One laptop can run short synchronous jobs. Queue inference when concurrent uploads would monopolise request threads.

**45. Where would you scale first?**

Profile time spent in speech, OCR and replay. Isolate model workers and move files to protected object storage before scaling web replicas.

**46. What does Docker prove today?**

Both images built. Three long-lived services passed their health checks. After recreating the isolated stack, the accepted record and seven original files remained accessible. This establishes local persistence, not disaster recovery.

**47. What can a model outage do?**

Audio extraction can fail and require text. The API cannot silently mark an uncertain source confirmed.

**48. Are the 95% and 60% figures measured?**

No. They are targets for labelled extraction and time reduction against an observed baseline.

**49. What were your baselines?**

Two deliberately simple logic proxies. A real manual study and a basic LLM experiment still need to be run.

**50. What is the business buyer buying?**

Potentially fewer incomplete visits and faster review. The pilot must show operational improvements.

**51. Is ₹499 a plan?**

It is a blended assumption between two proposed tiers. There are no live subscriptions.

**52. How do you get 76% margin?**

Divide the ₹379 per-seat contribution by ₹499 revenue and round.

**53. How many seats break even?**

1,320 at the assumed contribution and fixed expenses. A lower contribution raises the threshold.

**54. How do you avoid double counting ROI?**

Convert travel savings to cash and display labour capacity separately. Do not treat saved minutes as salary reductions.

**55. What is your next experiment?**

Obtain an approved task and consented regional recordings, freeze test cases, run blinded field-level evaluation and publish failure examples.

## 18. Complete file and folder reference

### Learning order

1. Read the app entry and routes in main.py. Follow current into auth.py and db.py.
2. Open solar.json beside Spec in graph.py. Trace an A120 candidate through media.py and check.
3. Follow finish into the event stream, then read reports.py and the migration.
4. Open page.tsx beside the browser test. Follow a pending blob through sync.
5. Compare the business formulas with the test results and inspect the Dockerfiles and Compose last.

### Inspected project tree

Includes source, documentation, sample outputs and fixtures. Excludes credentials, runtime databases, model weights, environment folders, dependencies, caches, ephemeral test data, Git internals and build products.

```text
FieldSathi_AI/
  .dockerignore
  .env.example
  .github/
    workflows/
      ci.yml
  .gitignore
  DEMO_SCRIPT.md
  MY_COMPLETE_PROJECT_GUIDE.md
  PROJECT_PROGRESS.md
  README.md
  TEST_RESULTS.md
  alembic.ini
  backend/
    Dockerfile
    alembic/
      README
      env.py
      script.py.mako
      versions/
        71ba60e50cd4_foundation.py
    app/
      __init__.py
      auth.py
      db.py
      graph.py
      main.py
      media.py
      reports.py
      retention.py
      seed.py
    evaluate.py
    pyproject.toml
    requirements.in
    requirements.txt
    tests/
      serve.py
      test_flow.py
      test_limits.py
  data/
    README.md
    synthetic_samples/
      A102.png
      A120.png
      SITE.png
      blur.png
      english.wav
      hi_mix.wav
      hindi.wav
      noise.wav
      order.pdf
      te_mix.wav
      telugu.wav
  docker-compose.yml
  docs/
    results.json
    review.png
    sample.pdf
    small.json
    tiny.json
    worker.png
  frontend/
    .dockerignore
    Dockerfile
    app/
      business.tsx
      layout.tsx
      page.tsx
      style.css
    eslint.config.mjs
    next-env.d.ts
    next.config.mjs
    package-lock.json
    package.json
    playwright.config.ts
    public/
      icon.svg
      manifest.webmanifest
      sw.js
    tests/
      visit.spec.ts
    tsconfig.json
  scripts/
    doctor.ps1
    models.ps1
    postgres_test.py
    samples.py
    seed.ps1
    setup.ps1
    speech.py
    start.ps1
    test.ps1
  taskpacks/
    demo/
      solar.json
    schema.json
```

### Read these lines in context

From backend/app/graph.py:

```python
def assess(pack, events):
    result = workflow.invoke({"pack": pack, "events": events})
    return {k: v for k, v in result.items() if k not in ("events", "pack")}
```

The snapshot omits the replay inputs. The immutable pack row and event query supply them again. A reviewer can see the history without duplicating it in every checkpoint.

From backend/app/main.py:

```python
    step = next(
        (
            x
            for x in Spec.model_validate(db.get(Pack, t.pack).data).steps
            if x.id == field
        ),
        None,
    )
```

An upload chooses a field ID. The server chooses its parser and rule using the assigned version. Sending an invented field name cannot create an authorised checklist step.

From backend/app/auth.py:

```python
    raw = secrets.token_urlsafe(40)
    login = Login(org=u.org, user=u.id, digest=digest(raw), expires=time.time() + 86400)
```

The browser receives the random token. A copied row only contains the digest and expiry. Server-side revocation still matters even with signed access tickets.

### File map

Each heading is the relative path. The line beneath identifies the file, its caller and dependencies. For assets and configuration the consuming service takes the place of a callable function.

### .dockerignore

**.dockerignore** · Docker build

Allow-list the backend context so private and large local data never enter image layers. Change when a new runtime directory is required.

### .env.example

**.env.example** · operator → dotenv and Compose

Describes secrets, CPU selection and cost inputs. Use as a reference for new settings, never put credentials here.

### .github/workflows/ci.yml

**ci.yml** · GitHub Actions → npm, pip and Compose

Defines CI verification and image build jobs. Update for runner or toolchain changes. Not executed remotely.

### .gitignore

**.gitignore** · Git → source archive

Excludes virtual environments, runtime bytes, secrets and generated bundles. Extend before creating a new cache.

### DEMO_SCRIPT.md

**DEMO_SCRIPT.md** · presenter → UI

Short and extended walkthroughs turn synthetic inputs into a review story. Rehearse after changes to controls.

### MY_COMPLETE_PROJECT_GUIDE.md

**MY_COMPLETE_PROJECT_GUIDE.md** · developer → all modules

This handbook maps decisions to code. Refresh after a feature, schema or test changes.

### PROJECT_PROGRESS.md

**PROJECT_PROGRESS.md** · maintainer → release review

Chronological implementation milestones. Append verification and open items after each change.

### README.md

**README.md** · new developer → scripts

Setup, architecture and caveats. Change when launching changes.

### TEST_RESULTS.md

**TEST_RESULTS.md** · test runner → presenter

Measured checks and failures. Replace dated measurements only after rerunning.

### alembic.ini

**alembic.ini** · Alembic CLI → env.py

Locates migrations and configures logs. Runtime connection overrides the example URL. Edit when relocating scripts.

### backend/Dockerfile

**Dockerfile** · Compose → Python image

Compiles dependencies into a separate stage and packages the API with native image libraries. Change for new system requirements.

### backend/alembic/README

**README** · Alembic users → migration environment

Generated migration directory note. Replace if adopting a specialised migration layout.

### backend/alembic/env.py

**env.py** · Alembic → app.db

Online and offline migration entry points take ORM metadata and engine settings and run SQL. Change for new schema ownership.

### backend/alembic/script.py.mako

**script.py.mako** · Alembic revision → Python file

Revision template. Edit when future migration conventions change.

### backend/alembic/versions/71ba60e50cd4_foundation.py

**71ba60e50cd4_foundation.py** · env.py → database

upgrade creates initial tables and indexes. downgrade reverses them. Add a new revision for later changes rather than rewriting applied history.

### backend/app/__init__.py

**__init__.py** · Python module loader → app package

Package marker. Keep import-time side effects out of it.

### backend/app/auth.py

**auth.py** · main and seed → db, JWT, Argon2

Credentials, register, issue and current transform login inputs into revocable sessions and an authorised User. Edit for identity and expiry policies.

### backend/app/db.py

**db.py** · all persistence callers → SQLAlchemy and dotenv

Base, Row, Scoped, Org, User, Login, Pack, Task, Event, Evidence, engine and session map records to transactional SQL. Pair schema changes with migrations.

### backend/app/graph.py

**graph.py** · main, seed, media, evaluation → Pydantic and LangGraph

Step, Spec and Calc validate input. extract, link, check, pause and assess turn evidence history into decisions. Add regression cases before modifying any rule.

### backend/app/main.py

**main.py** · Uvicorn and API tests → auth, media, graph, reports, db

FastAPI app, scoped, save, capture, action, finish and metrics connect requests to persistent decisions. Chapter 9 covers every route. Edit for new API operations.

### backend/app/media.py

**media.py** · main.capture → RapidOCR, OpenCV, PyAV, Whisper, PyMuPDF, python-docx, graph.extract

process parses input bytes and returns a candidate, source text and uncertainty. hear and read_image wrap local models. Re-evaluate after changing decoding or thresholds.

### backend/app/reports.py

**reports.py** · main.report → ReportLab

pdf and its line helper convert the task projection into paginated bytes. Recheck page bounds and scripts when editing fonts.

### backend/app/retention.py

**retention.py** · maintenance CLI → db, filesystem

expire counts or purges eligible accepted originals from policy and timestamps. Review governance before changing retention.

### backend/app/seed.py

**seed.py** · setup and tests → auth, db, graph

seed provisions a development organisation, three users, a validated pack and an assignment. Change for a new isolated demonstration.

### backend/evaluate.py

**evaluate.py** · benchmark CLI → media and graph

Transcribes WAVs and scores serial matches and controlled contradictions. Writes docs/results.json. Extend with consented held-out material.

### backend/pyproject.toml

**pyproject.toml** · Ruff → lint rules

Records lint scope and exceptions for dependency injection, ORM and parser boundaries. Review as code evolves.

### backend/requirements.in

**requirements.in** · dependency maintainer → lock

Direct Python dependencies including the PyAV compatibility pin. Re-resolve and retest before changing.

### backend/requirements.txt

**requirements.txt** · setup, Docker, CI → Python environment

Exact resolved library versions. Refresh together with compatibility tests.

### backend/tests/serve.py

**serve.py** · Playwright → Uvicorn and Alembic

Creates a test-only DB and uses temporary model copies. Edit when changing isolated test lifecycle.

### backend/tests/test_flow.py

**test_flow.py** · pytest → TestClient and application

test_journey, test_pack, test_extract and test_audio validate access, state, transcription and reports. Update for route changes.

### backend/tests/test_limits.py

**test_limits.py** · pytest → media and graph

Boundary fixtures exercise brightness, numeral mapping and untrusted documents. Add negative examples when bugs appear.

### data/README.md

**README.md** · maintainer → sample generators

Provenance and regeneration notes. Update for new fixture sources.

### data/synthetic_samples/A102.png

**A102.png** · Operator or automated tests → media.process

Clear synthetic matching label. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/A120.png

**A120.png** · Operator or automated tests → media.process

Clear conflicting label. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/SITE.png

**SITE.png** · Operator or automated tests → media.process

Synthetic high-contrast overview grid. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/blur.png

**blur.png** · Operator or automated tests → media.process

Gaussian blur rejection fixture. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/english.wav

**english.wav** · Operator or automated tests → media.process

Clean Windows synthetic serial clip. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/hi_mix.wav

**hi_mix.wav** · Operator or automated tests → media.process

Synthetic Hindi-English code switch. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/hindi.wav

**hindi.wav** · Operator or automated tests → media.process

Synthetic Hindi challenge. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/noise.wav

**noise.wav** · Operator or automated tests → media.process

Deterministic noisy English challenge. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/order.pdf

**order.pdf** · Operator or automated tests → media.process

Single-page work order with serial A102. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/te_mix.wav

**te_mix.wav** · Operator or automated tests → media.process

Synthetic Telugu-English code switch. Change only as a versioned test input with updated ground truth.

### data/synthetic_samples/telugu.wav

**telugu.wav** · Operator or automated tests → media.process

Synthetic Telugu challenge. Change only as a versioned test input with updated ground truth.

### docker-compose.yml

**docker-compose.yml** · Docker CLI → frontend, backend, migrate, postgres

Build, health, dependency ordering, loopback URLs and persistent volumes. Change to add approved services.

### docs/results.json

**results.json** · Tests or evaluation → presenter

Latest benchmark run; overwritten by backend.evaluate. Regenerate after relevant model, UI or report changes.

### docs/review.png

**review.png** · Tests or evaluation → presenter

Accepted documentation screen from the test browser. Regenerate after relevant model, UI or report changes.

### docs/sample.pdf

**sample.pdf** · Tests or evaluation → presenter

Three-page generated synthetic test dossier. Regenerate after relevant model, UI or report changes.

### docs/small.json

**small.json** · Tests or evaluation → presenter

Frozen CPU small comparison on the same clips. Regenerate after relevant model, UI or report changes.

### docs/tiny.json

**tiny.json** · Tests or evaluation → presenter

Frozen CPU tiny transcript, timings, match flags and conflict counts. Regenerate after relevant model, UI or report changes.

### docs/worker.png

**worker.png** · Tests or evaluation → presenter

Live test capture of disputed label. Regenerate after relevant model, UI or report changes.

### frontend/.dockerignore

**.dockerignore** · frontend Docker build → context

Excludes developer files and node_modules. Extend for new local artefacts.

### frontend/Dockerfile

**Dockerfile** · Compose → Node image

npm ci and standalone build produce a non-root runtime with public and static assets. Rebuild after proxy changes.

### frontend/app/business.tsx

**business.tsx** · Home → React state

Business computes financial and ROI outputs from editable assumptions. Change for revised validated pricing or expense logic.

### frontend/app/layout.tsx

**layout.tsx** · Next App Router → CSS and manifest

Layout wraps children in the document shell and supplies metadata. Edit for global browser behaviour.

### frontend/app/page.tsx

**page.tsx** · App Router → api, Dexie, MediaRecorder, Business

Home, refresh, open, remember, boot, capture, sync, action, record and speak coordinate browser events and API data. Edit to change task, review or management workflows.

### frontend/app/style.css

**style.css** · layout.tsx → responsive rendering

The grid, banner, node, form and phone rules turn semantic markup into the navy and gold UI. Check small screens after changes.

### frontend/eslint.config.mjs

**eslint.config.mjs** · npm lint → ESLint

Applies the Next rules and records exceptions. Revisit disabled hooks rules on refactor.

### frontend/next-env.d.ts

**next-env.d.ts** · Next → TypeScript

Generated framework types, no runtime logic. Regenerate with Next rather than hand editing.

### frontend/next.config.mjs

**next.config.mjs** · Next build → API proxy

rewrites matches the versioned path and selects native or container backend at build time. Change if moving ports.

### frontend/package-lock.json

**package-lock.json** · npm ci → node_modules

Exact dependency tree. Regenerate through npm when dependency versions change.

### frontend/package.json

**package.json** · npm → Next and test tooling

Defines dev, build, start, lint, check and test. Update for dependency or command changes.

### frontend/playwright.config.ts

**playwright.config.ts** · Playwright → native API and browser server

defineConfig provisions isolated DB paths and credentials. Adjust ports here and in proxy settings together.

### frontend/public/icon.svg

**icon.svg** · manifest → installed icon

Vector checkmark for the app. Edit for branding.

### frontend/public/manifest.webmanifest

**manifest.webmanifest** · browser → PWA

Names the standalone app, icon and launch path. Update if relocating the UI.

### frontend/public/sw.js

**sw.js** · Home registers → Cache Storage

Install, activate and fetch listeners cache only shell paths. Bump the cache name with the registration code if cache policy changes.

### frontend/tests/visit.spec.ts

**visit.spec.ts** · Playwright → running Next app

login, click, field and file automate the three-role journey and screenshots. Change when UI behaviour changes.

### frontend/tsconfig.json

**tsconfig.json** · Next and tsc → type checks

Controls strict TypeScript and module resolution. Modify when changing compile targets.

### scripts/doctor.ps1

**doctor.ps1** · operator → local executables

Collects versions and migration status, checks model and Compose configuration. Extend for new prerequisites.

### scripts/models.ps1

**models.ps1** · operator → Hugging Face files

Downloads four local tiny-model assets via temporary files. Update provider and verify weights before changing models.

### scripts/postgres_test.py

**postgres_test.py** · developer → private PostgreSQL binaries

main starts a disposable cluster, applies migrations, runs pytest and stops the cluster. Edit PG_BIN or port for a different lab.

### scripts/samples.py

**samples.py** · developer → Pillow and ReportLab

Regenerates synthetic images and work order. Change only with corresponding labels and test updates.

### scripts/seed.ps1

**seed.ps1** · developer → backend.app.seed

Re-runs idempotent local seeding. Adjust if changing the application entry point.

### scripts/setup.ps1

**setup.ps1** · developer → uv, Alembic, seed and npm

New-LocalKey generates development-only configuration. Installs dependencies and prepares the database. Modify when onboarding changes.

### scripts/speech.py

**speech.py** · fixture author → optional eSpeak NG library

callback collects synthetic audio buffers and adds reproducible noise. Edit when changing speech test prompts.

### scripts/start.ps1

**start.ps1** · developer → Uvicorn or Next dev

Selects API or web via positional argument. Change only with port and routing updates.

### scripts/test.ps1

**test.ps1** · maintainer → Ruff, pytest, Compose, npm and Playwright

Invoke-Check stops at a nonzero exit. Extend for new acceptance tests.

### taskpacks/demo/solar.json

**solar.json** · seed → Spec and assess

Defines solar requirements, serial group, confirmation and fictional calculation. Copy and increment version for changes.

### taskpacks/schema.json

**schema.json** · pack author → Spec

Generated JSON Schema describes allowed pack inputs. Refresh from Spec.model_json_schema after changes. Server validators also enforce cross-field constraints.
