# Hisaab master handoff

**Snapshot: 2 November 2026.** Owner: GitHub account AyushmanMohapatra015.
Repository: https://github.com/AyushmanMohapatra015/Hisaab
Original workspace: `D:\Gnani.ai_Project`. Application baseline: `a50464a`.

This is a dated recovery map. Prices, provider contracts, dependency versions,
service availability and account permissions must be checked again on return.

## 1. Read this first after a long break

Hisaab is a Hindi voice wage ledger: speak about work or payment, inspect a
structured proposal, hear a fixed read-back, explicitly confirm, then save.
It has an English/Hindi interface, employer ledgers, missing-number keypad
fallback, statements and a separate animated landing page.

The core application is implemented. It is **not publicly deployed** at this
snapshot. One real laptop speech transaction passed human review. Broader speech,
independent usability and physical-phone acceptance remain incomplete. Hundreds
of offline tests are not a speech-accuracy percentage.

On return:

1. Read this file, `docs/STATUS.md` from the top, `docs/PUBLIC_RELEASE_REVIEW.md`
   and `docs/REMAINING_HUMAN_TASKS.md`.
2. Inspect Git status, branch, recent commits and remote before editing.
3. Start mocked, with zero live-call budget and fictional data.
4. Run `Prepare-Deployment.cmd` or its Python equivalent below.
5. Complete outstanding acceptance before expanding scope.

The original scope is `Hisaab Build Plan and Agent Brief.md`. `AGENTS.md` is the
working agreement. Source and recent measured reports outrank old packets and
plans. STATUS is chronological: old "not built", "no live calls" or "not pushed"
entries describe their date, not necessarily the present. This handoff is a map;
check the repository if it has advanced since the snapshot.

## 2. Product purpose and boundaries

Example: one day at INR 500, payment received INR 200, no prior balance. The app
prepares two operations. Final approval saves them together; remaining is INR
300. Older saved history changes the final balance. A pending draft does not
change saved totals. Negative remaining balances represent overpayment/advance
and must not be clamped to zero.

This is a constrained wage workflow, not a general chatbot, certified payroll,
bank reconciliation or financial advice. Unrelated speech must not create money
entries. Employer, date, days, rate and payment direction need human review.
English interface does not enable English speech: input/read-back and PDF remain
Hindi. UI translation is fixed text, not model-generated translation.

## 3. What was implemented

- Landing at `/`, ledger at `/app/`; warm paper/charcoal/terracotta visual system.
- Original notebook-oriented landing media, constrained animation/reduced motion.
- English default, remembered Hindi choice; fixed bilingual interface strings.
- Home balances/employers/current task; focused employer and Settings screens.
- Hindi recording, WAV conversion, STT, deterministic parsing and template TTS.
- Employer resolution and explicit acknowledgement for uncertain/new identity.
- Separate plausibility/duplicate warnings before final financial approval.
- Atomic multi-operation saves; expiry, rejection and stale/replaced draft guards.
- Missing rate/amount clarification through voice or restricted numeric keypad.
- Typed-input revision binding, provenance and final confirmation.
- Employer balances/history, append-only VOID, owned JSON export and full purge.
- Native Hindi monthly PDF and monthly PNG statement export.
- Hash-linked entries and retained audio/source hashes.
- Ownership isolation, signed media, cache/retention lifecycle and bounded retries.
- Persistent outgoing-request budget, mock fixtures and no-spend development.
- Corpus evaluation, paired STT comparison and conversation replay tools.
- PWA shell preparation; private API/audio excluded from service-worker caching.
- Docker packaging, prepared Render practice deployment and local recovery drill.
- Security policy, MIT code license, Dependabot configuration and alerts.
- One-command local deployment checks and a separate personal interview guide.

**Not implemented:** RAG, Evon inference, Odia speech, general LLM fallback,
offline financial writes, production backup automation or public live deployment.
Discussed super-document ideas are not automatically completed features.

## 4. Architecture and reasons

```text
Browser: React 19 + TypeScript + Vite + scoped CSS
   -> FastAPI / Pydantic API, ownership and per-profile coordination
   -> deterministic Hindi parser, employer resolution and gate policy
   -> SQLAlchemy + SQLite WAL, confirmed ledger and pending state
   -> ffmpeg + Gnani STT/TTS when separately enabled
   -> WeasyPrint / Pango / Noto Devanagari fonts for native PDF
```

Vite builds frontend assets into the Docker image; FastAPI serves the built UI
and API together. Development uses Vite proxying to the backend. SQLite stores
structured data; DATA_DIR also holds audio, signing material and usage accounting.

Rules were chosen for inspectable numeric behavior. Integer rupees avoid floating
money errors. Days use a Float column with domain validation, including half-day
cases; do not claim every numeric field is integer. SQLite simplifies operation
but is not proof of high concurrency. ffmpeg normalizes browser formats. Native
PDF handles Hindi shaping and shareable statements.

**Run one Uvicorn worker / instance.** Per-profile locks are process-local.
`BEGIN IMMEDIATE` serializes ledger writes but does not provide distributed
conversation locking. More workers need a reviewed coordination design.

## 5. End-to-end financial workflow

1. Profile creation optionally checks DEMO_ACCESS_CODE. Server returns a random
   bearer token; only its hash is stored server-side. Browser retains the token.
2. Browser obtains mic permission, records a short utterance and uploads audio.
3. Server validates ownership/input, hashes source and converts as necessary.
4. Live requests reserve EACH HTTP attempt before transport; mock uses fixtures.
5. STT text is normalized and parsed into intent, employer and numeric/date fields.
6. Missing information enters clarification. Keypad accepts only offered numeric
   fields with a current revision; it cannot silently edit an unrelated draft.
7. Required stages are IDENTITY, PLAUSIBILITY, DUPLICATE, FINAL, in that order,
   skipping stages that do not apply.
8. Fixed templates describe the proposal; live TTS reads it back. English UI uses
   fixed structured descriptions. Nonfinal acknowledgement is not final consent.
9. Current FINAL batch plus explicit yes appends all operations in one transaction.
10. Rejection/expiry/replacement saves no financial entries; real success refreshes
    totals and displays saved state.

Recordings, transcripts, audit or pending rows may be written BEFORE approval.
The guarantee concerns financial entries, not "zero database writes of any kind".
Pending conversation state expires after about five minutes.

Balance is active work earned minus active payments received. A void prepares an
exact owned target for review, then final approval appends a VOID linked to that
record. The original remains. Full-profile purge is a separate destructive privacy
operation, not ordinary entry removal.

## 6. Code map

| Path | Responsibility |
| --- | --- |
| `backend/app/main.py` | Routes, upload orchestration, reply stages, startup/retention |
| `backend/app/config.py` | Environment settings and fail-closed validation |
| `backend/app/api/schemas.py` | Profile, confirmation, keypad request contracts |
| `backend/app/api/locks.py` | Per-profile lock lifecycle |
| `backend/app/api/media.py` | Media signing, expiry and path guards |
| `backend/app/nlu/numbers_hi.py` | Hindi numeric parsing |
| `backend/app/nlu/normalize.py`, `words_hi.py` | Normalization/vocabulary |
| `backend/app/nlu/parse.py` | Deterministic intent/field parsing and validation |
| `backend/app/nlu/grounding.py` | Numeric/source grounding |
| `backend/app/nlu/employers.py` | Employer normalization/candidates/resolution |
| `backend/app/nlu/templates_hi.py` | Fixed worker-facing Hindi sentences |
| `backend/app/ledger/service.py` | Transactions, proposals, acknowledgements, save/void/purge |
| `backend/app/ledger/models.py`, `migrations.py` | Tables and schema evolution |
| `backend/app/ledger/gates.py`, `validation.py` | Thresholds and domain validation |
| `backend/app/ledger/hashchain.py`, `provenance.py` | Integrity and source evidence |
| `backend/app/gnani/stt_contract.py` | Model-specific request field rules |
| `backend/app/gnani/stt.py`, `tts.py`, `transport.py` | Provider requests/retries/caches |
| `backend/app/gnani/credits.py` | Persistent HTTP-attempt cap |
| `backend/app/audio/` | Conversion and media retention |
| `backend/app/pdf/` | Controlled statement rendering/template |
| `backend/app/evaluation/` | Corpus/comparison/replay and evaluation accounting |
| `backend/tests/` | Offline unit/API/integration/lifecycle/security regressions |
| `frontend/src/worker/App.tsx` | Navigation, recording, session/review state, worker views |
| `frontend/src/worker/Keypad.tsx` | Restricted numeric clarification UI |
| `frontend/src/worker/Icon.tsx`, `style.css` | Shared SVGs and worker styling |
| `frontend/src/api.ts` | Authentication, request and session-expiry helpers |
| `frontend/src/strings.en.ts`, `strings.hi.ts` | Fixed interface translations |
| `frontend/src/statement-image.ts` | Image export from owned server summary |
| `frontend/src/landing/` | Landing, strings, styling and media interaction |
| `frontend/public/landing/` | Published media and provenance |
| `frontend/src/pwa.ts`, `frontend/vite.config.ts` | Worker scope/cache and build |
| `frontend/e2e/` | Desktop/phone-sized browser regressions |
| `scripts/prepare_deployment.py` | Local test/lint/mock/build readiness |
| `scripts/run_local_mock.py` | Fixed localhost-only mock launcher |
| `scripts/run_render_practice.py` | Protected cloud practice launcher |
| `scripts/check_live_readiness.py` | Readiness without speech requests |
| `scripts/check_live_speech.py`, `review_live_speech.py` | Bounded live collection/offline human review |
| `scripts/render_statement_specimens.py` | Synthetic native PDF specimens |
| `scripts/smoke_test.py` | Mock smoke by default; explicit live mode is paid |
| `scripts/seed_demo.py` | Demo setup: inspect before using against existing data |
| `scripts/prepare_agent*.py` | Historical external-agent packet builders |
| `eval/` | Corpus guides, comparison/replay CLIs and scenarios |

App.tsx and ledger/service.py are substantial files. Prefer narrow reviewed
changes; never replace them wholesale with a web agent's stale snapshot.

## 7. Data model and integrity limits

`workers`: ID, display name, token hash, creation time.
`employers`: owned ID, name and normalized name.
`utterances`: owned audio path/hash/name/duration, STT text/request ID, parse,
status, application retry count and creation time.
`entries`: ordered sequence/ID, owner/employer, source, kind, date, days, integer
rate/amount, optional void target, audio/previous/entry hashes.
`conversation_state`: per-worker pending payload/stage/expiry.
`entry_sources`: ordered source utterances with role and hash.
`keypad_inputs`, `entry_keypad_inputs`: current revision, typed field/value/status,
record hash and confirmed-entry links.
`audit_log`: owned event/detail/time.
Separate `usage.db`: persistent spent HTTP-attempt count.

Hash calculation binds canonical JSON, previous hash and audio SHA256. It detects
changes relative to the chain, not an administrator rewriting the entire state.
It is not a blockchain, externally timestamped signature or legal certification.
Retained hashes cannot recover expired audio. Schema migrations must preserve
ownership, source relationships and confirmed history. Back up before changes.

## 8. API map

| Method/path | Purpose |
| --- | --- |
| GET `/api/health` | Mode/readiness |
| POST `/api/profile` | Create profile, optional display_name/access_code |
| POST `/api/utterance` | Owned multipart field `audio` |
| POST `/api/utterance/{utterance_id}/retry` | Owned bounded retry |
| POST `/api/confirm` | `batch_id`, `answer` = yes/no |
| POST `/api/clarification/keypad` | `revision`, field rate/amount, numeric `value` string |
| GET `/api/employers` | Owned employer list |
| GET `/api/ledger` | Owned entries, optional employer_id |
| GET `/api/balance` | Balance/read-back, optional employer_id |
| GET `/api/statement-summary` | Owned employer_id/month summary |
| GET `/api/statement.pdf` | Owned employer_id/month PDF |
| POST `/api/entries/{entry_id}/void` | Prepare exact removal review |
| GET `/api/integrity` | Owned chain check |
| GET `/api/export.json` | Machine-readable owned export |
| DELETE `/api/me` | Full profile purge |
| GET `/media/{relative}` | Short-lived expires/signature access |

Use main.py/schemas.py for complete contracts; this map is abbreviated. Owned
calls use Bearer profile token. Profile access code is a different credential and
does not protect every static page. Do not invent response fields.

## 9. Provider integration and spending

Default requested STT: Prisma v2.5, hi-IN, explicit verbatim. Prisma v3.0 is an
experimental opt-in with different context/bias fields. TTS requested: Timbre
v3.0, Shivani, hi-IN, WAV default. Base URL: https://api.vachana.ai.
Server-side auth: X-API-Key-ID. Never put it in frontend environment variables.

Read official docs before changes:
https://docs.gnani.ai/api/STT/speech-to-text
https://docs.gnani.ai/api/TTS/tts-inference
and `docs/api-findings.md` (documentation and measurement are separate).

stt_contract.py validates model-specific shape. Do not send v2.5 bias_score to
v3.0. STT_DUAL_PASS is rejected because cross-pass gating is incomplete.
LLM_PROVIDER must be none; setting a key does not implement an LLM fallback.

Mock uses explicit fixtures; unknown audio fails. Mock TTS is a beep. It does not
transcribe arbitrary mic recordings. Do not report mock replay as provider quality.

CallBudget reserves BEFORE every HTTP attempt, including retries. The cap is a
cumulative count, not provider money or a fresh allowance each restart. Cache hits
avoid extra attempts. Never delete/reset usage.db to evade the cap.

**Six historically authorized live attempts were used; no new allowance exists.**
Four were in one successful laptop flow after two earlier attempts. First STT
cost INR 0.04 was owner-reported, not a universal price. The older dashboard balance
was 5,000 credits (roughly 11.1k STT minutes / 18.5 lakh TTS characters), not a
current verified balance. Recheck current balance, prices and credit terms.

30 October live laptop evidence: 8.94-second browser recording; one day INR 500,
payment INR 200, remaining INR 300; human heard clear replies and correct details.
Requested models do not prove observed model identity: fresh provenance was not
persisted for that run. This is not broad accuracy, latency or phone evidence.

New paid work needs current docs, reviewed consenting fictional recordings,
references, dashboard check and NEW explicit attempt cap including retries/TTS.
Read tooling --help; do not blindly copy old --live examples.

## 10. Environment configuration

`.env.example` is the safe public template, not the real private configuration.
Defaults: mock=1, key empty, Prisma2.5/hi-IN, Timbre3/Shivani/WAV, call budget 0,
daily profile limit 60, per-utterance retries 2, profile daily retries 20, retention 30
days, DATA_DIR ./data, SQLite ./data/hisaab.db, localhost 5173 allowed origin,
LLM_PROVIDER none. Confirmation-by-voice is enabled in the general template;
the prepared Render practice launcher forces it off and requires explicit UI save.

Plausibility defaults: rate100–3000, days0.5–31, payment warning 100000,
duplicate window 600 seconds. These trigger acknowledgement; they are not evidence
that every amount outside thresholds is invalid. Consult GatePolicy for semantics.

DATA_DIR and DB_URL must point to the intended installation. Code-only snapshots
do not include their contents. Do not overwrite .env on an existing machine.

## 11. Fresh local setup

Install Git, Python 3.12 (container/CI baseline), Node 24/npm, Chrome for browser
tests, ffmpeg for local recordings. Docker Desktop is recommended for native PDF
on Windows. Code declares Python >=3.11; old local venv used 3.14. Recreate rather
than copy virtualenv across machines.

From PowerShell:

```powershell
git clone https://github.com/AyushmanMohapatra015/Hisaab.git
cd Hisaab
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e './backend[dev]'
npm --prefix frontend ci
```

Create .env from .env.example ONLY if it does not exist; keep mock 1/budget 0.
Terminal1:

```powershell
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Terminal2: `cd frontend`, then `npm run dev`. Open http://localhost:5173/ and
http://localhost:5173/app/. Backend defaults 8000; HISAAB_BACKEND_URL changes proxy.
Different host/port means different browser storage/profile identity.

Built preview:

```powershell
npm --prefix frontend run build
.venv/Scripts/python.exe scripts/run_local_mock.py --port 8018
```

Open http://127.0.0.1:8018/app/. Launcher forces mock/zero/localhost, empty profile
creation code and data/landing-local-preview. --check tests ffmpeg without serving.
It does not install native Windows Pango for PDF.

Docker: `docker compose up --build -d`; open http://localhost:8000/app/.
Review .env substitutions first: existing settings can affect Compose. Volume
hisaab-data persists. `docker compose stop` stops safely; **never down -v** on data
you want to keep. Image uses UID 10001, ffmpeg, fonts and native PDF dependencies.

For Git dubious ownership, verify the directory and use an exact trusted path
safe.directory exception, never wildcard '*'. Do not reinitialize repository.

## 12. Tests and evidence

Double-click `Prepare-Deployment.cmd` or:

```powershell
.venv/Scripts/python.exe scripts/prepare_deployment.py
```

It runs backend tests, lint, mock smoke and frontend build, stopping on failure.
It creates no cloud resources, Git commits or paid authorization.

Individual commands from root:

```powershell
.venv/Scripts/python.exe -m pytest backend/tests -q --basetemp=data/pytest-manual-new
.venv/Scripts/python.exe -m ruff check backend scripts eval
.venv/Scripts/python.exe scripts/smoke_test.py
npm --prefix frontend run build
```

Use a NEW disposable basetemp under data/. pytest clears its base: never point at
real data. Windows default Temp previously caused hundreds of fixture permission
errors; they were not application HTTP404 errors.

Browser: after build, `cd frontend`, `npx playwright test`. Requires Chrome and
free port 8001. It starts a separate mock server, default data/e2e. Override
HISAAB_E2E_PORT/HISAAB_E2E_DATA_DIR for isolation. Desktop/Pixel5 viewports do not
prove actual phone behavior. Never point browser tests at real ledger data.

Latest local full backend: **747 passed, 6 skipped, one Starlette warning**.
Windows symlink cases are skipped. Counts are dated; rerun rather than promise
these numbers forever. CI Ubuntu runs backend lint/tests/smoke and frontend
install/build. It does not run the full browser suite or actual native PDF.

A previous GitHub failure compared signed media URLs across a second boundary.
Only that test's media clock was frozen; production expiry was not weakened.

Measured evidence:

- Full offline backend tests, frontend build/PWA generation.
- Focused browser checks: bilingual access, Settings keyboard, review scope,
  keypad, exports, session races. Each report's count belongs to its own scope.
- Human laptop visual review reported "all works", not per-control evidence.
- One real human-reviewed laptop STT/TTS workflow with INR 500/200/300.
- Native Linux PDFs: three corrected specimens/five pages visually inspected,
  including conjuncts, negative balance, empty month and multipage statement.
- Actual browser PDF download and same-profile persistence after container restart.
- Local restore drill: stopped volume, 15 matching file hashes, both SQLite
  integrity checks, same-profile login, matching balance/export, WAV and PDF.
- Corrupt archive/nonempty restore targets rejected in that drill.
- Gitleaks no leaks47 commits; OSV no known installed Python vulnerabilities.

Unproven: broad speech accuracy/latency, independent user outcomes, actual
iPhone/Android mic/share/install, cloud mount permissions/memory, operational
offsite backups and production safety.

## 13. Historical local services

Review target was http://127.0.0.1:8025/app/, container
hisaab-fresh-review-20261031, image hisaab:phone-review, synthetic named volume.
Do not assume it is running months later: inspect docker ps and ports. Access
codes are intentionally not copied here; inspect private local environment.

Other historical ports:8018preview,8021live laptop,8024old container,8026restore.
Each can have another database/mode/code. Same code need not work everywhere.

Temporary phone HTTPS8443/certificate8041 and restore8026 were stopped. Three
phone containers exited with restart=no; local test TLS private keys retired.
No firewall/Windows-trust change or public tunnel was left by that task. If the
owner installed HisaabLocalPhoneTestCA on iPhone, removal still needs human
confirmation. Standard hosted HTTPS was chosen instead.

## 14. Hosting prepared, not deployed

render.yaml: one Docker service hisaab-practice, Singapore,0.5c-512mb compute,
1 GB disk mounted/data, one worker, /api/health, auto-deploy off. **Paid resources.**
Promotional-credit eligibility, expiry, coverage and overage remain unverified.
Preparing files does not approve charges. Recheck current Render docs/prices.

Practice settings: GNANI_MOCK1, CREDIT_CALL_BUDGET0, CONFIRM_BY_VOICE0,
DATA_DIR/data/practice, DB_URL sqlite:////data/practice/hisaab.db, LLM_PROVIDERnone,
generated private DEMO_ACCESS_CODE, port 8000. Launcher rejects live settings.
Do not delete guards to turn a practice server into live speech.

Deployment sequence:
1. Review media rights and build advisories; GitHub can stay private.
2. Check Render account/credits and displayed compute+disk bill.
3. New>Blueprint; connect ONLY Hisaab through GitHub App; main/render.yaml.
4. Review and approve resource cost, apply, watch build/startup logs.
5. Retrieve generated code privately; assigned HTTPS URL plus /app/.
6. Fictional save, PDF/image download, restart, SAME-profile persistence check.
7. Measure memory and UID 10001 disk write permissions. No chmod777, disk removal
   or ephemeral SQLite workaround.512 MB capacity has not been measured on Render.
8. iPhoneSafari share/download/install/layout; borrowed Android if available.
9. Live microphone requires separate reviewed config and new paid-attempt cap.

A free static frontend alone cannot host Python/SQLite/ffmpeg/native PDF.
Vercel-only static deployment is not this complete service. Prepared simplest
architecture is one Docker service with persistent disk. Local recovery does not
prove cloud operations. Read DEPLOYMENT_QUICKSTART.md and RENDER_DEPLOYMENT.md.

## 15. Backups, migration and recovery

GitHub/source ZIP saves CODE, not ledgers, media, secrets or usage. node_modules,
virtualenv, Docker volumes and ignored interview file are not in Git. Before
losing this laptop, make a separate encrypted PRIVATE runtime/secret backup.

Follow BACKUP_RECOVERY.md. Preserve DATA_DIR plus any external DB_URL location,
usage.db, source/generated audio and media-signing material. JSON/PDF/PNG are
exports, not complete backups. Stored absolute paths and original times matter.

Stop ALL writers before an offline copy; retain WAL/journal files if present.
Copy whole dataset, record hashes/version, verify, restart. Raw copying an active
SQLite main file can omit committed WAL data. Keep encrypted off-device copies
and a deletion/retention schedule.

Restore into a NEW EMPTY isolated destination; validate archive paths/hashes,
ownership and SQLite integrity. Start mock/zero/no key. Check same-profile access,
balances/records, original audio, PDF, chain and usage. Reconcile privacy deletions
since snapshot before exposing. Never lower cumulative spending accounting.

The local drill's artificial marker7 belonged only to an isolated MOCK volume;
it is not seven provider calls. Real historical spending count remains6. Never
restore blindly over an existing good volume or delete a volume to fix startup.

## 16. Security, privacy and license

Repo private. MIT applies to code/authored docs; landing image/video excluded.
Owner must confirm artwork source and generation terms before publication.
Preserve watermark/provenance; third-party packages retain their own licenses.

No secrets in Git. .env.example only. Ignore runtime data/keys, raw agent uploads,
interview notes and build artifacts. Five raw responses were removed from current
tree; old commits still contain them. Do not force-push just to hide development.

2 Nov audit: Gitleaks 8.30.1 verified official checksum,47 commits/~2.81MB no leaks;
custom535 blob scan no recognized provider tokens/private keys. Earlier hits are
test assignments. Scans are not a line-by-line privacy or full penetration audit.
OSV 62 local packages0 known findings, native WeasyPrint absent. npm10 build-chain
findings8 moderate, 2 low, production0. GitHub alerts enabled:3 open alerts for minimatch,
glob,deepmerge. Secret scanning/push protection rejected on private plan; recheck
when eligible. One collaborator owner, no hooks/deploy keys/Actions secrets,
variables/artifacts at review; these settings may change.

Ownership and signed URLs reduce exposure, not absolute safety. localStorage
tokens have XSS risk. Use HTTPS, controlled origins, sanitized errors, no access
logs exposing signed URLs, and no private response/audio service-worker caches.
Retention defaults30 days for source/converted/generated speech, startup/hourly
cleanup. Hashes/history can remain. Full privacy purge is separate.

Access code gates creation, not every static request. Daily/retry limits are not
a complete public anti-abuse strategy. There is no magic account recovery for a
lost browser token. Hash chain is not proof against a privileged administrator.

## 17. Dependabot and Git operations

Eight bot PRs individually reviewed; none merged/approved/closed:
- #1 setup-node 4 to 7, #2 setup-python 5 to 7, #3 checkout 4 to 7: CI green; read release notes.
- #4 WeasyPrint <70 to <71: CI green; actual PDF new-version test needed.
- #5 PWA 1.3 to 2: CI green; same 10 audit findings; browser/serviceworker checks needed.
- #6 Vite 7 to 8: CI green; major compatibility check, coordinate #7.
- #7 React plugin 5 to 6: npm ci FAILS, requires Vite 8; don't merge alone.
- #8 TypeScript 5 to 7: CI green; optional compiler upgrade, review deliberately.

Do not merge all on green badges; do not force audit downgrade or use legacy-peer
flags to hide real incompatibility. Application and native PDF/browser tests
must match changed dependencies.

Useful commands from repository root:

```powershell
git status --short
git diff
git log -8 --oneline
git remote -v
git fetch origin
git rev-list --left-right --count HEAD...origin/main
```

Test relevant behavior before each small commit, then explicit paths:

```powershell
git add -- path/to/reviewed-file
git diff --cached --check
git diff --cached --stat
git commit -m 'fix: describe the actual change'
git push origin main
```

Unstage accidental add without losing work: `git restore --staged -- .` from root.
This unstages all current staged changes, not only one historical add invocation.
Never use reset --hard / git clean as an unstage operation. git add . respects ignores but
can still capture unrelated files. Remote exists; don't rerun init/recreate repo.
Non-fast-forward push needs remote review, not automatic force-push. Author
pictures/emails do not by themselves prove lost commits.

Milestones: bed9739backend,1a8f204bilingual/landing,f1fa6afdeployment/recovery,
1a133efclocktestfix,7cc38e5repohygiene,3f043daMIT,0959635security,a50464adeploylauncher.
Use git log for full records; summaries are navigation aids.

## 18. Remaining work and scope decisions

P0 release: assess/remediate10 build findings, confirm media rights, inspect old
personal content, verify public-eligible security controls. Preserve financial
confirmation, ownership and accounting while doing so.

P1 acceptance: eight-case solo recording plan exists but collection/review pending.
More speakers/noisy speech unmeasured. NEW paid cap required.3–5independent-person
usability not completed; don't claim it if only solo evidence is available.

P1 hosting: budget/credits decision, apply reviewed Blueprint, cloud mounts/memory/
HTTPS/persistence, encrypted backups, physical iPhone/borrowed Android. Some device
checks happen AFTER initial protected hosting, not before any deployment.

P1 delivery: reliable fictional demo, film/subtitles if required, accurate resume
claims and interview rehearsal. Programme eligibility/deadlines need a current
check; public posts/submission require owner's instruction.

P2 optional: RAG, Evon, extra languages, Recent activity, super-doc extras. Discussed,
not all approved. Useful whitespace doesn't need filler. Acceptance first.
Evon is a text LLM, not drop-in STT/TTS; MoE active parameters are not full weight
size. Read EVON_ASSESSMENT.md and recheck current hardware/API/license options.

## 19. Troubleshooting

| Symptom | What to check |
| --- | --- |
| Access code rejected | Exact origin/port/server and private env code; whitespace; different service/database |
| Generic error | Health and sanitized server error; don't paste secrets |
| Only beep | Mock mode expected, not Hindi TTS |
| Mic unavailable | Home/live setup, permission, trusted HTTPS on phone |
| Recording after navigation | Session/ref guards, late permission/response cleanup, stopped media tracks |
| Windows PDF fails | Native Pango/fonts absent; use Docker, not only pip package |
| Cloud PDF/startup fails | Actual memory/disk ownership; no silent paid upgrade |
| Wrong balance | Pending versus saved, selected employer, opening balance, voids; don't patch money |
| New browser empty | Token is browser+origin-specific; new browser is new identity |
| Hundreds pytest errors | First fixture error/Windows Temp; fresh disposable data basetemp |
| CI red locally green | Exact OS/runtime and logs; don't remove safety assertions |
| Expired audio URL | Fresh authenticated URL; don't disable expiry |
| Budget exhausted | Stop, inspect accounting/authorization; don't reset usage |
| Port busy | Inspect services; don't kill unrelated processes |
| Dependency conflict | Coordinated compatible versions, not --force to suppress it |

## 20. Documentation and interview guide

STATUS: recent implementation and blockers. DECISIONS: trade-offs. api-findings:
contracts versus measurement. REMAINING_HUMAN_TASKS/ACCEPTANCE_RUNBOOK: acceptance.
DEPLOYMENT_QUICKSTART/RENDER_DEPLOYMENT: preparation and paid hosting steps.
BACKUP_RECOVERY: full snapshots/restore. PUBLIC_RELEASE_REVIEW/SECURITY: release
controls. SOLO_SPEECH_ACCEPTANCE/speech-human-review: recording and review.
DEMO_REHEARSAL: reproducible demo, not final filming. docs/changes: focused feature
evidence. docs/design: design references, not all built. docs/agents: historical
assignments, never authoritative replacements for current source.

Personal file: `docs/HISAAB_TECH_INTERVIEW_PREP.txt` is IGNORED by Git. Copy it
separately when moving computers. It contains natural exact spoken answers,
workflow/concepts, follow-ups, demo script and practice schedule. Metrics dated.

Safe introduction: "Hisaab is a Hindi voice wage ledger. A person speaks about
work or payment, the app prepares the record and reads it back, and the person
confirms before it changes the ledger. I focused on preventing a recognition
mistake from becoming a silently saved financial entry."

Be honest about supervised coding/web-agent assistance and your reviewed work.
Understand and own the decisions; don't invent unaided authorship, user numbers,
accuracy, revenue, deployment or impact. Old interrupted responses were proposals;
the integrated code and tests are the actual deliverable.

## 21. Offline package and future maintainer instructions

A source ZIP from git archive contains tracked code/docs/media, not .env, data,
tokens, DBs, recordings, dependencies, Docker volumes or ignored interview notes.
Keep private interview notes beside it for personal use. Runtime data and secret
recovery need a SEPARATE encrypted private backup. Do not upload that to a web agent.

Future developer/agent starting prompt:

> Read this master handoff, STATUS, AGENTS and the brief. Verify current Git state.
> Start mocked with zero paid allowance. Preserve ownership, source provenance,
> staged final confirmation, append-only voids and cumulative accounting. Reproduce
> issues, use narrow changes and relevant tests. Ask for human evidence where
> needed; never invent acceptance. No automatic paid requests, public hosting,
> destructive history rewrite or data deletion.

Web agents cannot access local files unless given them. Old packets are stale:
generate current narrow snapshots and require exact diffs and UNRUN labels.
Review truncated/broken replies before integration; don't blindly replace code.

After months away, recheck Gnani docs, Render schema/prices, Python/npm advisories,
CI, permissions, media terms and actual credits. This document is not new spending
authorization. The repository and measured artifacts remain the evidence.

## 22. Reproducibility and archive recovery notes

The frontend lockfile captures npm versions; backend Python requirements use
version ranges rather than a full pinned production lock. A fresh install months
later can resolve differently. Record actual installed versions and rerun tests.
A source archive is an offline copy of source, not a bundled offline installer:
Python/npm dependencies and Docker base images still need installation/downloads.

The source ZIP has no .git history. Prefer cloning the GitHub repo or the private
Git bundle to resume versioned work. The bundle includes historical raw uploads
and remote refs: keep it private, do not publish it as a sanitized source release.
Restore into a new directory with:

```powershell
git clone --branch main path/to/Hisaab_History.bundle Hisaab-Restored
```

Do not initialize or overwrite an existing working repository to restore.

Keep the personal archive and any encrypted runtime backup separately; neither
the source ZIP nor Git bundle recovers a lost server profile token or its data.

## 23. How implementation progressed

The project was developed through repeated integration and verification, not one
single generated application. Broad sequence:

1. Established the build brief, deterministic Hindi number/intent parsing,
   ownership, SQLite ledger, explicit proposal/confirm and mock Gnani clients.
2. Hardened numeric grounding, employer identity and staged warning consent so
   acknowledgement could not become silent final financial approval.
3. Added multiple-recording provenance, retries, audio conversion/retention and
   cache lifecycle cleanup. Fixed late-session/browser response races.
4. Built evaluation correctness, paired comparison and real-API offline replay.
   Some external responses were incomplete/incompatible; reviewed repairs were
   integrated rather than blindly applying proposed whole-file replacements.
5. Completed numeric keypad backend binding, owned typed evidence and UI review.
6. Added employer/month statement summaries, native Hindi PDF and image export;
   restored native Linux render dependencies and verified downloaded artifacts.
7. Accepted notebook landing media, integrated a separate landing, then refined
   the ledger UI. English was added as default while Hindi speech remained.
8. Corrected Settings/employer screens to remove unrelated recording content;
   improved icons, meaningful mic feedback, confirmation scope and keyboard focus.
9. Performed bounded real speech checks, including the human-reviewed laptop flow.
   Physical phone testing was deferred after a temporary hotspot HTTPS experiment.
10. Verified local restart/persistence and isolated snapshot recovery. Added
    fail-closed Render practice preparation and one-command local checks.
11. Cleaned current Git tracking, added security/licensing, audited full history,
    enabled dependency alerts, reviewed bot PRs and prepared this durable handoff.

Historical proposal material in Agent2, Agent_Keypad and Responses_Agent1 may be
local/ignored, not deliverables. The suggested super-document extras are optional
and must be checked against actual source before claiming integration. Feature
reports under docs/changes preserve the detailed review trail.
