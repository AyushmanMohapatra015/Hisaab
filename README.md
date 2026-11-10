# Hisaab · हिसाब

**बोल दो, हिसाब पक्का।** A Hindi voice wage ledger for daily-wage workers. Gnani Prisma v2.5 transcribes an utterance; deterministic rules extract work and payments; Timbre v3.0 reads the proposed entry back. An explicit yes commits it atomically. Undo adds a VOID, preserving the original record.

> [!TIP]
> **Project overview:** Read the [one-page solution pitch](docs/SOLUTION_PITCH.md) for the problem, workflow, safeguards and technology.

Built from the [build brief](<Hisaab Build Plan and Agent Brief.md>): English/Hindi interface, staged confirmations, numeric fallback, employer ledgers, native Hindi PDF statements and monthly image summaries. Local container recovery and PDF download have been verified. Broader speech, physical-device and real-user acceptance remain; deployment is deferred until the end. See [implementation status](docs/STATUS.md) and the [acceptance runbook](docs/ACCEPTANCE_RUNBOOK.md).

New or uncertain employer names require their own acknowledgement before the full entry read-back and a separate final save confirmation. Existing resolved employers go directly to the read-back. See [employer resolution and consent](docs/changes/employer-resolution.md).

## Security and public contributions

For a full project, architecture and recovery overview, read the
[master handoff](docs/HISAAB_MASTER_HANDOFF.md).

Use fictional records and the default mock mode. See [SECURITY.md](SECURITY.md)
for private reporting and deployment precautions. External review packets and
personal interview notes stay local. The project code and project-authored
documentation are available under the [MIT license](LICENSE). The landing
artwork and video in `frontend/public/landing/` are excluded from that grant;
their reuse depends on the respective creator and generation-service terms.
See [asset provenance](frontend/public/landing/ASSETS.md).

## Run on Windows

From this repository's root (Python 3.11+ and Node 20.19+/22.12+):

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e './backend[dev]'
Copy-Item .env.example .env
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173` for the public landing page and `http://localhost:5173/app/` for the Hindi worker ledger. The default is **offline mock mode**: use the labelled example buttons. STT uses explicit fixture transcripts and TTS plays a synthetic beep, not Hindi speech. Unknown recordings fail rather than returning a fabricated transcript. No provider calls or credits are used. There is no external font/CDN request; the UI uses the phone's system Devanagari font. Override `HISAAB_BACKEND_URL` when the development backend is not at `http://127.0.0.1:8000`.

For real microphone recordings, install **ffmpeg** and add it to PATH, or use Docker. Chrome on Android normally records WebM/Opus, which is converted to mono 16 kHz WAV on the server. Localhost is allowed for microphone access; a phone requires a trusted HTTPS endpoint.

## Run with Docker

```powershell
docker compose up --build
```

Open `http://localhost:8000` for the landing page or `http://localhost:8000/app/` for the ledger. Docker includes ffmpeg, Devanagari fonts and PDF system dependencies. Data is in the persistent `hisaab-data` volume; `docker compose down` preserves it. PDF endpoints are still pending. One Uvicorn worker is intentional: per-profile conversation locks currently live in that process. Run behind an HTTPS proxy before phone testing; this Compose configuration binds to loopback.

## Verify offline

For all local deployment checks together, double-click `Prepare-Deployment.cmd`
on Windows or run `.venv/Scripts/python.exe scripts/prepare_deployment.py`.
Then follow the [deployment quickstart](docs/DEPLOYMENT_QUICKSTART.md).
For a local laptop interview without deployment, use the
[Thursday demo handoff](docs/THURSDAY_LOCAL_DEMO_HANDOFF.md).

```powershell
New-Item -ItemType Directory -Path data -Force
.venv/Scripts/python.exe -m pytest backend/tests -q --basetemp=data/pytest-local
.venv/Scripts/python.exe -m ruff check backend scripts eval
.venv/Scripts/python.exe scripts/smoke_test.py
npm --prefix frontend run build
cd frontend
npx playwright test
```

The test command's basetemp is disposable and must stay inside `data/`. It avoids this machine's pre-existing Windows temp ownership issue. Tests include every Appendix B number, round trips for all 100,000 values from zero to 99,999, isolated profiles, atomic confirmation, voids, integrity tampering, provider retries/caching, and HTTP add/confirm/undo/delete. HTTP provider calls are mocked. A successful mock test does **not** establish speech accuracy, TTS quality, PDF shaping or mobile latency.

The browser checks use installed Google Chrome, the production frontend build and a separate mock database on port 8001. Chrome must be installed and that port free. There are 30 functional cases across desktop and Pixel 5-sized viewports plus 7 screenshot capture cases, including 320px/393px and reduced motion. They do not replace physical Android testing. `HISAAB_E2E_PORT` and `HISAAB_E2E_DATA_DIR` override the isolated server/data location. See [frontend integration review](docs/changes/frontend-integration.md).

## Connect Gnani deliberately

Read [API findings](docs/api-findings.md) first. Set the API key **in the server environment**, `GNANI_MOCK=0`, and a bounded `CREDIT_CALL_BUDGET`. The default zero blocks all live HTTP attempts. Set `DEMO_ACCESS_CODE` before any public exposure. Never put a key in frontend variables or paste one into this repository.

```powershell
.venv/Scripts/python.exe scripts/smoke_test.py path/to/consented-sample.wav --live
```

This makes two STT passes (verbatim and ITN) and one TTS request, each with at most three HTTP attempts. Transcripts are printed only by this explicit local diagnostic. Normal server operation never logs transcripts/audio. Access logging is disabled to keep signed media URLs out of logs.

`CREDIT_CALL_BUDGET` counts outbound HTTP attempts, including retries, in persistent `usage.db`. It is **not a provider-credit estimate**. `GET /api/health` reports attempts left and a null provider balance; reachability remains `not_probed` until measured. No live call is made by health checks. Lowering the cap below spent attempts blocks new calls. TTS caches are private per profile; delete removes them. Main-app dual pass and optional LLM fallback fail at startup if enabled until their gates are implemented.

## Data and safety

Unusual rates, durations, receipts, overpayments and possible duplicate entries
require separate acknowledgements before the final readback confirmation.
Thresholds are configurable in `.env.example` and validated at startup.
See [staged warnings](docs/changes/staged-warnings.md).

Failed recordings allow at most two application retries by default, persisted across restarts. Set `UTTERANCE_RETRY_LIMIT` to 0–10 to change this. This is separate from provider transport retries and the global HTTP-attempt budget. See [retry limits](docs/changes/retry-limits.md).

`PROFILE_DAILY_RETRY_LIMIT` also caps retries across recordings for one profile per IST day (default 20; zero disables retries). Exhausted requests return 429 before speech processing; the allowance resets at midnight and persists across server restarts.

The backend uses SQLite WAL, integer rupees, Asia/Kolkata dates, hashed bearer tokens, five-minute pending batches and five-minute signed media URLs. Employers and entries appear only after confirmation. A rejected, expired, replayed or cross-profile batch cannot write entries. A different utterance invalidates previous confirmation buttons. Work and payment from one turn commit together. Append-only rows are changed only by an explicit full-profile purge.

The per-worker hash chain can reveal modifications to existing rows. A server holding the chain can rewrite it or remove its tail, so it is a supporting personal record, not independent legal proof. Exports include ledger metadata, not bearer tokens. Nothing is shared with an employer automatically. All examples and demo seed names are synthetic.

Original and converted recordings and generated speech caches expire on startup and hourly under `AUDIO_RETENTION_DAYS` (default 30); hashes and ledger history remain. Expired recordings cannot be retried. See [recording retention](docs/changes/audio-retention.md) and [generated speech and lock lifecycle](docs/changes/privacy-lifecycle.md). Inactive profile locks are released after their final request; one server worker is still required. PDF statements and retry limits are implemented; broader acceptance and deployment remain pending. See [backup and recovery](docs/BACKUP_RECOVERY.md) for the tested local recovery scope and remaining operational work. Use [recording cards](docs/situation_cards.md) to prepare consented, synthetic recordings.

For this host's Codex provisioning failure, see [Windows troubleshooting](docs/windows-development.md).
