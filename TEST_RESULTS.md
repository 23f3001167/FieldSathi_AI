# Verification • 18 December 2026, Windows

Core Ultra 7 155H, Intel Arc, approximately 15.5 GiB usable RAM. CPU only. Python 3.12.15, Node 24.21.0, npm 12.2.0, Git 2.56, FastAPI 0.168.3, SQLAlchemy 2.1.10, Alembic 1.20.1, LangGraph 1.3.4, PyAV 16.1.0, RapidOCR 1.4.4, OpenCV 5.1.0.95, faster-whisper 1.2.1. All inputs synthetic. No EY task pack or customer pilot.

|Check|Expected and observed|
|---|---|
|Native SQLite suite|19 passed in 5.32 seconds. Includes complete API workflow and parameterised fixtures.|
|Isolated local PostgreSQL 18|Alembic upgrade and metadata check passed. 19 tests passed in 5.30 seconds. Stopped cleanly.|
|PowerShell test.ps1|Ruff, Pytest, Docker Compose config, npm lint, strict TypeScript, Next production build and Playwright passed.|
|Browser|1 Chromium end-to-end test passed in 12.0 seconds. Browser and backend processes ended. Uses a real local WAV upload rather than a physical microphone.|
|API|Health, /docs and /openapi.json each returned HTTP 200 via TestClient.|
|Dossier|Synthetic accepted record opened as three PDF pages. Extracted bounding boxes passed the width check. JSON preserves source IDs, earlier values, timestamps and reviewer actions.|
|Containers|Docker 29.10.1 and Compose 5.8.1 detected. Compose config validated and Python pins resolved for Linux x86-64. Built both local ey-project images and ran the stack, including migrations, health checks and browser acceptance. Hosted CI not executed.|

## Stress cases

1. Windows synthetic English WAV → expected A102. Pass.
2. Synthetic Telugu → missed. Fail.
3. Synthetic Hindi → missed. Fail.
4. Synthetic Telugu-English → missed. Fail.
5. Synthetic Hindi-English → missed. Fail.
6. English plus fixed artificial noise → correct. Pass.
7. Intentionally blurred label → held, pass.
8. Dark and overexposed synthetic frames → held, pass.
9. Flat unreadable frame and ambiguous two-serial text → no completion, pass.
10. Missing overview → submit remains blocked, pass.
11. Missing document → pending, pass.
12. Browser audio A102 and image A120 → conflict, pass.
13. Work order A102 and A120 image → all three conflicting group members flagged, pass.
14. Invalid numeric format → the parser only accepts positive whole panels. Separate direct check rejected decimals, negative, exponential notation and words. Pass.
15. Five kg instead of panels → held, pass.
16. Same image across steps → duplicate hold, pass.
17. Safety question → expert hold, supervisor resolution and return, pass.
18. Unconfirmed serial and conflicting evidence → early confirmation or submission denied, pass.
19. Offline shell reload, queued SI-01, reconnect and sync plus same-ID API retry → pass.
20. Supervisor return, correction and resubmission → pass.
21. Cross-tenant task, original and PDF denial, worker admin and acceptance denial → pass.
22. Malformed PDF and instruction-like document data → rejected or treated only as data, pass.

## Measurements and limits

Separate six-file speech benchmark, exact serial matches in order above. Tiny 2/6, timings 1.725, 4.622, 1.045, 4.520, 1.980, 0.483 seconds. Small 2/6, 3.592, 34.163, 2.176, 33.571, 3.460, 2.303 seconds. See docs/tiny.json and docs/small.json. Timings include initialisation and variable laptop load. Tiny median 1.853 seconds across six clips includes wrong answers and is not an end-to-end latency claim. Explicitly typed Telugu and Hindi digits passed. No claim of reliable Indic ASR or device TTS.

Latest SQLite test process timings for the first conflicting plate and corrected plate were 914.62 and 276.22 ms. Work order parsing took 5.16 ms. No paid API calls. Local cost is unknown without an allocated hourly rate. The fixed five-case logic set had three true conflicts. FieldSathi flagged all three and no others. Precision, recall and F1 were 1 on that tiny isolated set. Presence-only and last-value proxies detected zero. This is not a human study or an actual LLM evaluation.

Early issues fixed included PyAV 19 API incompatibility, Windows database cleanup, invalid PDF header handling, browser version mismatch, isolated login credentials and an ambiguous Playwright locator. Remaining risks include real audio, Indic PDF shaping, browser permission states, large file workloads, offline conflict handling across multiple devices, actual customer costs, repeat visits and security hardening. See guide chapters 11–14.

Targets only: >95% extraction and missing recall, >90% contradiction F1, all material fields referenced, 60% preparation time reduction, median simple response below 3 seconds and AI below ₹5/task. No field-trial targets are certified.

## Docker verification on 18 December 2026

Separate ey-project-qa Compose project using PostgreSQL 16, synthetic data and independent volumes. Alembic upgrade completed and alembic check detected no remaining operations. An isolated backend image run with networking disabled and read-only model and fixture mounts passed 19 tests in 6.31 s. Playwright against the running Compose frontend passed in 9.5 s, including an offline reload, queued site ID, English WAV, OCR conflict and retake, work order, approval and admin screens.

The API denied unauthenticated task access and worker user-management access. It returned one site capture, both plate versions, all seven originals, a two-page accepted PDF and JSON. Processing times in this single visit were 1287.36 ms for the synthetic English clip, 710.85 and 363.66 ms for the two plates and 13.76 ms for the PDF. After compose down and up without deleting volumes, the same checks passed again. QA services were stopped. This run does not change the Indic speech limitations above.
