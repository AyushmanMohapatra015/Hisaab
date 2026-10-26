# Hisaab: Voice Wage Ledger for Daily-Wage Workers

Build plan and agent brief for The Great Indian AI Internship Challenge. Language: Hindi (with Hinglish). Prepared Monday 26 October 2026. Submission deadline: Tuesday 10 November 2026, 11:59 PM IST. Tagline: Bol do, hisaab pakka.

## 0. How to use this document

Hand this whole document to the coding agent. It is the single source of truth for scope, architecture, API usage, schedule and acceptance tests.

- Read sections 1 to 3 first (what and why), then 4 to 9 (how), then 10 to 12 (tests, schedule, launch).
- **VERIFY** marks an assumption taken from public docs that must be tested against the live API before anything is built on it. Record every result in `docs/api-findings.md`.
- **HUMAN** marks work the agent cannot do (accounts, recordings, filming, posting, submitting). The agent lists these as blocked tasks and keeps going on everything else.
- Official API docs index: https://docs.gnani.ai/llms.txt . Read the page for each endpoint before coding against it. Never guess a parameter.
- Challenge page: https://www.gnani.ai/internship

## 1. Mission and constraints

**Mission.** Build a working voice-first web app (installable PWA) where a daily-wage worker says what work they did and what they were paid, hears it read back for confirmation, and always knows how much each employer owes them. Core models: Gnani Prisma v2.5 (speech-to-text) and Gnani Timbre v3.0 (text-to-speech).

**Challenge rules that shape the build** (official page, read 26 Oct 2026):

| Rule | Implication |
| --- | --- |
| Deadline Tue 10 Nov 2026, 11:59 PM IST | Target final submission Mon 9 Nov. |
| Enrolled students in India, 18+, solo or team of two | Record each member's contribution in the submission. |
| Open brief, but the project must use Gnani models or APIs and name them | STT and TTS sit in the core loop, not as decoration. |
| Build on the API platform (app.gnani.ai/voice) only. The agent builder is out of scope. Evon is not on the API | Do not plan around the agent builder or Evon. |
| 5,000 programme credits per registration, held by the primary registrant | Budget calls carefully (section 5.7). |
| Synthetic data only: no real phone numbers, account numbers, Aadhaar, PAN or recorded calls in the project or demo | Demo uses scripted or consented recordings and made-up names. |
| Public demo post on LinkedIn or X with #GnaniAI and #GreatIndianAIInternshipChallenge, tagging Gnani AI. Live before submitting. One nominated post per platform | Post early so engagement accumulates before the cutoff. |
| Shortlist is by verified engagement on nominated posts, then eligibility check, then individual interviews | Demo video quality matters as much as the build. |
| Not allowed: bought engagement, bots, paid promotion, engagement swaps, plagiarism, misleading demos | Organic posting only. The demo must show real behaviour. |

**Definition of done for the whole project.**

1. A deployed HTTPS URL that works on a mid-range Android phone in Chrome over mobile data.
2. All P0 backlog items (section 11) complete and every acceptance test in section 10.1 passing.
3. An evaluation report with real numbers from the test corpus (section 10.2).
4. A 60-second demo video, a live post, and a submitted entry.

## 2. Product definition

**Problem.** Informal workers are paid on spoken agreements with nothing written down. One study of India's construction labour market (Varun K, NBER Summer Institute 2025 slides) reports oral agreements, 12% of workers unpaid at least once in the past month, and 30% of employers failing to pay on time. A Berkeley Haas IBSI study of Mumbai's labour nakas notes that over 90% of Indian workers are informally employed, often under short-term verbal contracts, with non-payment, underpayment and delayed wages widely reported. In a dispute the worker has no record to show.

**Persona.** Ramesh, 34, mason's helper in a city. Speaks Hindi with some Hinglish. Low to moderate literacy. Budget Android phone. Works for three or four contractors a month and is paid in cash at irregular intervals. He does not type; he sends voice notes.

**Design principles (non-negotiable).**

1. Voice first, with big-button fallback. No typing anywhere in the main flow.
2. Confirm before save. Every entry is read back and confirmed before it enters the ledger. A mis-heard amount must never be committed silently.
3. Append-only ledger. Entries are voided, never edited, and every void is itself recorded.
4. Private by default. Nothing is shared with an employer unless the worker chooses.
5. Honest claims. The app keeps a supporting record. It does not claim to be legal proof or to recover wages.
6. Fast on weak networks. Target under 6 seconds from end of speech to spoken read-back on 4G.
7. Hindi-first UI with icons, large touch targets, high contrast.

**Non-goals (do not build).** Employer accounts or a marketplace. Payments or UPI. GPS or face attendance. Automatic legal filing. Multi-language UI (stretch only). Native apps. Voice cloning.

## 3. Core flows

| Flow | Worker says (example, Hindi) | System behaviour | Spoken reply |
| --- | --- | --- | --- |
| A. Add entry | आज शर्मा जी के यहाँ काम किया, पाँच सौ दिहाड़ी, दो सौ मिले | Parse into WORK (1 day x 500) and PAYMENT (200). Hold as pending. | Read-back: शर्मा जी के यहाँ एक दिन का काम, दिहाड़ी पाँच सौ रुपये, और दो सौ रुपये मिले। सही है? |
| A2. Confirm | हाँ (voice) or green tick button | Commit both entries to the ledger. | लिख लिया। शर्मा जी के यहाँ अब कुल बाकी ... रुपये। |
| B. Balance | शर्मा जी का कितना बाकी है | Compute from ledger. | Days worked, total earned, total received, balance. |
| B2. All balances | सबका हिसाब बताओ | One line per employer. | Spoken summary, largest balance first. |
| C. Undo | आखिरी वाला हटाओ | Find last confirmed entry, read it back, ask to confirm, then append a VOID. | Confirmation then: हटा दिया। |
| D. Statement | Tap the पर्ची button | Generate Hindi PDF per employer and month. | Short confirmation, share sheet opens. |
| E. First run | (none) | Spoken welcome, mic permission help, optional name. No signup wall. | Short Hindi welcome. |

**Edge cases the parser must handle.** Half day (आधा दिन = 0.5). Several days (तीन दिन काम किया). Payment only. Advance (एडवांस, पेशगी). Work only with no payment. Unknown employer. Missing amount. Hours-based work (reply that the app counts in days for now). Silence or background chatter. Utterance longer than 25 seconds. Two employers in one sentence (ask to say them one at a time).

## 4. Architecture and stack

```
Phone (PWA in Chrome)             Backend (FastAPI)                       Gnani API (api.vachana.ai)
+-------------------+  audio    +--------------------------------+ wav  +--------------------------+
| big mic button    | --------> | POST /api/utterance            | ---> | POST /stt/v3  (Prisma)   |
| MediaRecorder     |           |  1 ffmpeg -> 16 kHz mono wav   | <--- | transcript               |
| audio playback    |           |  2 STT (boost, optional ITN)   |      +--------------------------+
| yes/no buttons    | <-------- |  3 NLU parse + safety gates    | text +--------------------------+
| ledger view       | reply+mp3 |  4 Hindi read-back text        | ---> | POST /api/v1/tts/inference|
+-------------------+           |  5 TTS (disk cache)            | <--- | (Timbre v3.0) audio      |
                                |  6 pending batch -> commit     |      +--------------------------+
                                |  SQLite + audio files + PDFs   |
                                +--------------------------------+
```

| Layer | Choice |
| --- | --- |
| Frontend | React + Vite + TypeScript, plain CSS, vite-plugin-pwa. No heavy UI libraries. |
| Backend | Python 3.11+, FastAPI, Uvicorn, httpx (async), pydantic v2, SQLAlchemy 2 with SQLite (WAL mode), rapidfuzz, pytest, respx. |
| Audio | ffmpeg installed in the container. |
| PDF | WeasyPrint with Noto Sans Devanagari (test Devanagari shaping early). Fallback: headless Chromium print-to-PDF. |
| Deploy | One Docker container on Render, Fly.io or Railway, with a persistent volume for the database and audio. HTTPS is required for microphone access (localhost is exempt in development). |
| Phone testing | cloudflared or ngrok tunnel to the dev server. |
| Optional LLM | Behind an interface, off by default (section 6.6). |

**Security and privacy.**

- The Gnani API key lives only on the server. Never ship it to the browser or commit it.
- Per-profile token in localStorage, optional 4-digit PIN (P1). Rate limit per profile and globally to protect credits.
- Logs contain request ids, durations and status codes only. No transcripts or audio in logs.
- Audio and PDFs are served through short-lived signed URLs.
- A Delete my data button removes all rows and files for the profile. Audio retention defaults to 30 days and is configurable.
- Public demo URL sits behind a simple access code (DEMO\_ACCESS\_CODE) so strangers cannot burn credits.

**Environment variables.**

| Variable | Default / note |
| --- | --- |
| GNANI\_API\_KEY | Required. From app.gnani.ai/voice. |
| GNANI\_BASE\_URL | https://api.vachana.ai |
| GNANI\_MOCK | 0. Set 1 for offline development and tests. |
| STT\_LANGUAGE | hi-IN (compare with en-IN on Hinglish, section 5.4) |
| STT\_DUAL\_PASS | 0 (section 5.4) |
| STT\_BOOST\_SCORE | 1.0 |
| TTS\_MODEL | timbre-v3.0 |
| TTS\_VOICE | Decide on day 1 by listening. Candidates: Shivani, Chetana (warm female), Yashraj (warm male). |
| TTS\_LANGUAGE | hi-IN |
| CONFIRM\_BY\_VOICE | 1 (buttons are always shown too) |
| CREDIT\_CALL\_BUDGET | Set after the day-1 credit probe (section 5.7). |
| DATA\_DIR, DB\_URL, ALLOWED\_ORIGINS, DEMO\_ACCESS\_CODE | Standard. |
| LLM\_PROVIDER, LLM\_API\_KEY | none |

## 5. Gnani API integration spec

### 5.1 Basics

- Base URL https://api.vachana.ai . Auth header on every request: `X-API-Key-ID: <key>`. Keys are created in the console at https://app.gnani.ai/voice .
- A Python SDK exists (`pip install gnani-vachana`, Python 3.10+, `from gnani.stt import GnaniSTTClient`). Prefer a thin httpx wrapper in `backend/app/gnani/` for control over timeouts, retries and mocking. Keep the SDK as an optional cross-check.
- Documentation last verified by Gnani: 5 August 2026. Re-read the pages on day 1 in case they changed.

### 5.2 Speech-to-text (Prisma v2.5), REST

`POST /stt/v3` as multipart/form-data.

| Field | Use in Hisaab |
| --- | --- |
| audio\_file | Required. WAV, MP3, OGG, FLAC, AAC or M4A. Maximum 60 s, ideal 30 s or less. The server converts to 16 kHz mono. |
| language\_code | hi-IN. Hindi is in the supported list (bn-IN, en-IN, gu-IN, hi-IN, kn-IN, ml-IN, mr-IN, pa-IN, ta-IN, te-IN). |
| format | `verbatim` (spoken form) or `transcribe` (inverse text normalization: digits, rupee signs, Indian comma grouping). |
| itn\_native\_numerals | false. |
| bias\_list, bias\_score | Word boosting. Up to 100 single words, letters only, passed as a JSON array string or comma-separated. bias\_score one of 0.0, 0.5, 1.0, 1.5, 2.0. Works with format=verbatim and the default model. |
| enable\_substitution, substitution\_map | Not used (max 10 rules, applied after ITN). |

Response: JSON with `success`, `request_id`, `timestamp`, `transcript`. Errors: 400 bad request, 403 forbidden (also what an exhausted-credit or bad-key situation can look like), 429 rate limit, 500 and 503 transient. Streaming over WebSocket also exists (`wss://api.vachana.ai/stt/v3/stream`); it is a stretch goal only.

**Client rule:** auto-stop recording at 25 seconds so no clip ever exceeds the REST limit.

### 5.3 Audio pipeline

1. Browser MediaRecorder produces webm/opus on Chrome for Android (mp4 on iOS Safari). WebM is not in the documented format list, so always transcode.
2. Server runs `ffmpeg -y -i in.webm -ac 1 -ar 16000 -c:a pcm_s16le out.wav`.
3. Reject clips shorter than 0.4 s with a Hindi prompt to speak again.
4. Store the original and the wav. Compute sha256 of the original for the ledger record.

### 5.4 Pass strategy (accuracy on numbers is the whole game)

- **Pass 1 (always):** format=verbatim, bias\_list set to the worker's known employer names (single words) plus a few fixed domain words, bias\_score 1.0. Verbatim keeps numbers as spoken words, which our Hindi number parser converts.
- **Pass 2 (only if STT\_DUAL\_PASS=1, or for the eval):** format=transcribe without boosting. Gives an independent digit reading to compare against Pass 1. It doubles credit use, so it is off by default.
- **Boosting caveat:** an invalid bias list is silently ignored and still returns HTTP 200. Write an A/B test proving boosting changes the transcript. **VERIFY** that Devanagari words containing vowel signs (matras) are accepted as letters.
- **Language code on Hinglish:** **VERIFY** by testing hi-IN and en-IN on the same code-mixed clips. en-IN is documented to accept English-Hindi mixed audio and return Latin script. hi-IN is expected to return Devanagari. Choose by measured accuracy and set STT\_LANGUAGE accordingly.

### 5.5 Text-to-speech (Timbre v3.0), REST

`POST /api/v1/tts/inference`, header `X-API-Key-ID`, JSON body. Returns raw binary audio.

| Field | Value |
| --- | --- |
| text | Hindi text with all numbers written as Hindi words (the TTS docs advise spoken-word numbers, dates and currency to avoid mispronunciation). |
| model | `timbre-v3.0` |
| voice | One of the v3.0 voices. Female: Shivani, Lakshmi, Kalpana, Chetana, Vasudha, Riyaa, Tarika. Male: Avinash, Shubham, Prakash, Devansh, Yashraj, Harshad. Every v3.0 voice speaks all 10 languages. |
| language | `hi-IN` (or `auto`) |
| audio\_config | container, sample\_rate, bitrate and so on. **VERIFY** that mp3 at 96k is accepted for v3.0 (small payloads suit mobile data). Default container is wav. |

Rules:

- Voices are not interchangeable between models. A v2.5 voice sent with timbre-v3.0 (or the reverse) returns 400. Keep model and voice together in config and fail fast on mismatch.
- Timbre v3.0 supports inline audio tags such as `<pauses>` and `<slow>`. Use at most one `<pauses>` before the confirmation question. **VERIFY** the effect in Hindi.
- Cache every synthesized phrase on disk keyed by sha256(model|voice|language|text). Fixed phrases and repeated amounts then cost nothing after the first call.

### 5.6 Errors and resilience

- Timeouts: 15 s for STT and TTS.
- Retry 429, 500 and 503 up to 2 times with exponential backoff and jitter. Never retry 400, 401 or 403.
- On a final failure, keep the uploaded audio with status FAILED and show a Hindi message (थोड़ी देर बाद फिर कोशिश करें) with a Retry button. The worker never has to re-speak.
- Circuit breaker: after 5 consecutive failures, switch the UI to a degraded mode (text and big buttons, no voice) and say so.

### 5.7 Credits

Each registration gets 5,000 programme credits. The billing unit is not stated on the challenge page. **VERIFY on day 1:** note the dashboard balance, run 10 STT clips of about 10 seconds and 10 TTS phrases, note the balance again, and derive credits per STT second and per TTS character. Write the numbers in `docs/api-findings.md`, set CREDIT\_CALL\_BUDGET with a 30% reserve for demo day and the eval run, and expose remaining budget at `GET /api/health`.

Savings: mock mode for all tests, TTS disk cache, dual pass off by default, recorded fixtures reused, per-profile daily limit (default 60 utterances), access code on the public URL.

### 5.8 Mock mode

With GNANI\_MOCK=1 the STT wrapper returns fixture transcripts keyed by audio sha256 (fallback: filename) and the TTS wrapper returns pre-generated wav files. The full test suite must pass offline.

### 5.9 Day-1 verification checklist (write results to docs/api-findings.md)

1. Hindi clean-speech transcript quality on 10 sample utterances (verbatim vs transcribe).
2. Same utterances with grinder or traffic noise mixed in.
3. Number handling: do verbatim outputs spell colloquial amounts (डेढ़ सौ, ढाई सौ, सवा सौ, साढ़े तीन सौ, पौने दो सौ) as words, digits, or garbage.
4. Boosting A/B on employer names, including matras.
5. hi-IN versus en-IN on Hinglish clips.
6. Latency p50 and p95 for STT on 5 to 10 second clips from your network.
7. TTS: mp3 acceptance, audio tag effect in Hindi, three voices compared by two real listeners.
8. How amounts written as Hindi words are pronounced by TTS (listen to 20 amounts).
9. Credit burn per call (section 5.7).
10. Behaviour on silence, very short clips and 60 s plus clips (error codes and messages).
11. Whether webm or ogg/opus is accepted directly (if so, skip ffmpeg for latency).
12. Rate limits observed.

## 6. Language understanding (NLU) spec

Pipeline: normalize, convert number words, detect intent and fields, validate with safety gates, build read-back. Rules come first. An LLM fallback is optional (6.6).

### 6.1 Normalization

Unicode NFC. Map Devanagari digits to ASCII. Strip fillers (अरे, वो, मतलब, ऐसा). Unify spellings: दिहाड़ी, दिहाडी, दिहाड़ि; रुपये, रुपए, रूपये, रुपया, रु, ₹. Map Latin words the ASR may emit (site, advance, payment) to Devanagari equivalents. Keep a `normalize.py` unit-tested with real transcripts collected on day 1.

### 6.2 Hindi number parser (`nlu/numbers_hi.py`)

Support 0 to 99 as a lookup table (Hindi 1 to 99 is irregular, so do not derive it by rule), the multipliers सौ (100), हज़ार or हजार (1,000) and लाख (100,000), and the colloquial fraction words:

| Spoken | Rule | Example | Value |
| --- | --- | --- | --- |
| सवा | +0.25 | सवा सौ | 125 |
| डेढ़ | 1.5 | डेढ़ सौ | 150 |
| ढाई, अढ़ाई | 2.5 | ढाई सौ | 250 |
| साढ़े N | N + 0.5 | साढ़े तीन सौ | 350 |
| पौने N | N - 0.25 | पौने दो सौ | 175 |
| सवा N | N + 0.25 | सवा दो सौ | 225 |

Also handle N times सौ for N up to 99 (बारह सौ = 1,200), compounds (दो हज़ार पाँच सौ = 2,500), and digits that appear directly in the transcript. Ambiguous ranges (दो-तीन सौ) return AMBIGUOUS so the system asks the worker. Full test vectors are in Appendix B.

### 6.3 Cue words and field assignment

| Field | Cue words |
| --- | --- |
| Work happened | काम किया, काम पर गया, काम हुआ, गया था |
| Days | N दिन; आज implies 1 day; आधा दिन = 0.5 |
| Daily rate | दिहाड़ी, मजदूरी, रेट, रोज़ का, N के हिसाब से |
| Payment received | मिले, मिला, दिए, दिया, दे दिया, पैसे दिए, पेमेंट |
| Advance | एडवांस, पेशगी |
| Balance query | कितना बाकी, कितना देना है, बाकी कितना, हिसाब बताओ |
| Undo | हटाओ, मिटा दो, कैंसिल, आखिरी वाला |
| Yes | हाँ, हां, जी, सही, सही है, ठीक है, बिल्कुल |
| No | नहीं, ना, रुको, फिर से, गलत |

The word गलत means NO while a confirmation is pending and UNDO when idle. Conversation state decides.

A number is assigned by proximity to cue words: near दिन it is days, near दिहाड़ी/रेट it is the rate, near मिले/दिए it is a payment. A single bare amount with a payment verb is a payment. A single bare amount with a work verb is the rate.

**Dates.** आज is today. कल defaults to yesterday for past-tense work and the read-back says the date aloud and shows it on screen. परसों is two days ago. Weekday names resolve to the most recent such day. Timezone Asia/Kolkata. No future dates. Backfill allowed up to 31 days.

**Employer.** Patterns: X जी के यहाँ, X की साइट, X ठेकेदार, X के साथ. Resolve against the worker's known employers using rapidfuzz on normalized Devanagari. Score 90 or above auto-matches. 75 to 90 asks (शर्मा जी ही?). Below 75 proposes a new employer and asks to confirm. If no employer is spoken and the worker has exactly one active employer, use it and read it back. Otherwise ask.

### 6.4 Parse output (pydantic model `ParseResult`)

```json
{
  "intent": "ADD_ENTRIES",
  "ops": [
    {"kind": "WORK", "employer": "शर्मा जी", "date": "2026-11-02", "days": 1, "rate_inr": 500},
    {"kind": "PAYMENT", "employer": "शर्मा जी", "date": "2026-11-02", "amount_inr": 200}
  ],
  "query": null,
  "missing": [],
  "flags": [],
  "source": "rules"
}
```

Intents: ADD\_ENTRIES, QUERY\_BALANCE, QUERY\_ALL, UNDO\_LAST, CONFIRM\_YES, CONFIRM\_NO, HELP, UNKNOWN. `source` is `rules` or `llm`.

### 6.5 Safety gates (these prevent silent errors)

| Gate | Rule |
| --- | --- |
| G1 Number grounding | Every number in a parse result must be derivable from the transcript. Any result with an invented number is discarded. |
| G2 Cross-pass agreement | With dual pass on, amounts from the verbatim parser and from ITN must match. If not, ask for the amount again (रकम फिर से बोलिए). |
| G3 Plausibility | Daily rate outside 100 to 3,000, days outside 0.5 to 31, payment above 100,000, or payment above the outstanding balance plus this entry's earnings triggers a confirm question (पक्का?). Bounds live in config. |
| G4 Missing fields | Ask exactly one question at a time, in this order: employer, amount, days or rate. |
| G5 Read-back before commit | Nothing is committed without an explicit yes by voice or button. |
| G6 Duplicate guard | Same employer, date and amount within 10 minutes asks before adding again. |
| G7 Low content | Under 2 words, or no recognized cue, replies समझ नहीं आया, फिर से बोलिए. |

### 6.6 Optional LLM fallback

Call only when rules leave a required field empty and the transcript has 4 or more words. Temperature 0, JSON output validated by pydantic, 6 second timeout, gate G1 applies in full. On any failure ask the worker to repeat. Record `source: llm` so the eval reports how often it was needed. Keep it behind `llm_fallback.py` with a provider interface and LLM\_PROVIDER=none as the default.

### 6.7 Read-back text

All replies are built from templates (Appendix A). All numbers are converted to Hindi words before TTS. Fractions: 1.5 is डेढ़ दिन, 0.5 is आधा दिन, 2.5 is ढाई दिन.

## 7. Data model

SQLite, WAL mode. Money is stored as integer rupees. Times are ISO strings in Asia/Kolkata.

```sql
CREATE TABLE workers (
  id TEXT PRIMARY KEY, display_name TEXT, pin_hash TEXT, created_at TEXT NOT NULL);

CREATE TABLE employers (
  id TEXT PRIMARY KEY, worker_id TEXT NOT NULL REFERENCES workers(id),
  name TEXT NOT NULL, name_norm TEXT NOT NULL, aliases TEXT DEFAULT '[]',
  default_rate_inr INTEGER, archived INTEGER DEFAULT 0, created_at TEXT NOT NULL);

CREATE TABLE utterances (
  id TEXT PRIMARY KEY, worker_id TEXT NOT NULL REFERENCES workers(id),
  audio_path TEXT, audio_sha256 TEXT, duration_ms INTEGER,
  stt_verbatim TEXT, stt_itn TEXT, stt_request_id TEXT,
  parse_json TEXT, parse_source TEXT,
  status TEXT NOT NULL, -- RECEIVED, TRANSCRIBED, PARSED, AWAITING_CONFIRM, COMMITTED, REJECTED, FAILED
  created_at TEXT NOT NULL);

CREATE TABLE entries (
  id TEXT PRIMARY KEY, worker_id TEXT NOT NULL REFERENCES workers(id),
  employer_id TEXT NOT NULL REFERENCES employers(id),
  utterance_id TEXT REFERENCES utterances(id),
  kind TEXT NOT NULL,          -- WORK, PAYMENT, ADVANCE, VOID
  work_date TEXT NOT NULL,     -- ISO date
  days REAL, rate_inr INTEGER, amount_inr INTEGER NOT NULL,
  voids_entry_id TEXT REFERENCES entries(id),
  prev_hash TEXT NOT NULL, entry_hash TEXT NOT NULL, created_at TEXT NOT NULL);

CREATE TABLE conversation_state (
  worker_id TEXT PRIMARY KEY, state TEXT NOT NULL, payload_json TEXT, expires_at TEXT);

CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, worker_id TEXT, event TEXT, detail_json TEXT, created_at TEXT);
```

**Ledger rules.**

1. Never UPDATE or DELETE rows in `entries` (the Delete my data purge is the only exception). A correction is a VOID entry that references the original through `voids_entry_id`.
2. For WORK, `amount_inr = round(days * rate_inr)`.
3. Balance for an employer = sum of WORK amounts minus sum of PAYMENT and ADVANCE amounts, ignoring any entry that has a VOID pointing at it and ignoring the VOID rows themselves.
4. Hash chain per worker: `entry_hash = sha256(prev_hash + canonical_json(entry fields) + audio_sha256)`. The first `prev_hash` is 64 zeros. `GET /api/integrity` recomputes the chain and reports OK or the first broken entry.
5. Be honest in the UI and the post: the chain makes the worker's own record tamper-evident. It is not independent third-party proof, because our server holds it.
6. All money arithmetic uses integers. Property-test that balance equals the sum of the parts after any sequence of adds and voids.

## 8. Backend API contract

All routes except `/api/profile` and `/api/health` require `Authorization: Bearer <token>`. All responses are JSON unless noted.

| Method and path | Purpose | Key fields |
| --- | --- | --- |
| POST /api/profile | Create a profile | In: display\_name (optional). Out: token, worker\_id |
| POST /api/utterance | Core turn. Multipart with the audio blob | Out: utterance\_id, state, transcript, reply\_text, reply\_audio\_url, ops\_preview, balance\_snapshot, retry\_allowed |
| POST /api/confirm | Button path for yes or no | In: batch\_id, answer (yes or no). Same output shape as above |
| POST /api/utterance/{id}/retry | Re-run a FAILED utterance from stored audio | Same output shape |
| GET /api/employers | Employers with current balances | id, name, balance\_inr, days\_total, last\_entry\_date |
| GET /api/ledger?employer\_id= | Entries newest first | kind, date, days, rate, amount, status, audio\_url |
| POST /api/entries/{id}/void | Button path for undo | Creates a VOID entry |
| GET /api/balance?employer\_id= | Numbers plus the spoken text | earned, received, balance, reply\_audio\_url |
| GET /api/statement.pdf?employer\_id=&month=YYYY-MM | Hindi statement | application/pdf |
| GET /api/complaint-draft.pdf?employer\_id= | Draft complaint letter | application/pdf, watermarked DRAFT |
| GET /api/export.json | Full data export | entries, employers |
| GET /api/integrity | Verify hash chain | status, first\_broken\_entry |
| DELETE /api/me | Delete all data and files | 204 |
| GET /api/health | Version, credit budget left, STT and TTS reachability |  |
| GET /media/{signed} | Signed audio or PDF URLs |  |

`state` values: ANSWERED (a query was answered), NEEDS\_CLARIFICATION (one question asked), AWAITING\_CONFIRM (read-back played), COMMITTED, REJECTED, ERROR.

**Conversation state machine** (one row per worker in `conversation_state`, expires after 5 minutes):

- IDLE: a new utterance is parsed. Missing fields lead to AWAITING\_CLARIFICATION(field). A complete parse leads to AWAITING\_CONFIRM(batch).
- AWAITING\_CLARIFICATION(field): the next utterance fills that field only, then the parse is re-run. Two failed attempts return to IDLE with a spoken apology.
- AWAITING\_CONFIRM(batch): yes commits all operations in the batch atomically and speaks the new balance. No discards the batch, keeps the utterance for audit, and asks the worker to say it again.
- AWAITING\_UNDO\_CONFIRM(entry): same pattern for voids.
- Only one pending batch per worker. A new full utterance while pending replaces the batch after a spoken warning.

## 9. Frontend spec

**Screens.**

1. Home: one card per employer (name, balance in large type, days worked). A very large round mic button fixed at bottom centre. A secondary button for the statement (पर्ची).
2. Listening overlay: animated level meter, countdown ring, big stop button. Tap to start, tap to stop. Auto-stop after about 1.5 s of silence (AnalyserNode RMS threshold) or at 25 s.
3. Confirm sheet: read-back text in very large type, replay icon, green tick and red cross buttons. If CONFIRM\_BY\_VOICE=1 the mic opens automatically for a 4-second yes or no listen after playback.
4. Ledger: timeline per employer, each row with a play icon for the original recording, status chip, and a void action.
5. Settings: voice choice, delete all data, export, access code entry, a one-line explanation of what the app is and is not.
6. First run: spoken welcome, microphone permission guidance in Hindi with pictures, optional name by voice. No signup wall.

**Behaviours.**

- Browsers block autoplay. The first tap on the mic unlocks audio, and every reply is played through one persistent audio element.
- Always show the reply text as a caption. Noisy sites make audio hard to hear.
- Visible, large states: listening, uploading, thinking, speaking, error. Never leave a spinner without text.
- Haptic tick on record start, commit and error where supported.
- All user-facing strings live in one `strings.hi.ts` so another language could be added later.
- Performance: JS bundle under 250 KB gzipped, no external CDNs or web fonts (self-host a subset of Noto Sans Devanagari). Works on Chrome 100 and above on Android.
- Visual design: high contrast, minimum 18 px text, minimum 56 px touch targets, deep blue and amber palette, no reliance on colour alone (icons plus text).
- P2: queue audio in IndexedDB when offline and send when the connection returns.

**Statement PDF (P1).** Title हिसाब की पर्ची. Worker name (optional), employer, period. Table of date, work, rate, received. Totals and balance. Footer: made from the worker's own records, not an official document. Short integrity code (first 8 hex characters of the chain head). Test Devanagari shaping on day 1 (no broken conjuncts or empty boxes).

**Complaint draft (P1).** A Hindi letter template with placeholders for name, address, employer and dates, filled with the ledger totals, watermarked DRAFT. **HUMAN:** verify the correct authority, format and any helpline for the target state before the draft cites any of them. Until verified, the template names no statute and no phone number.

**Sharing.** Use the Web Share API with the PDF as a file where supported. Fallback is a download link plus a wa.me link carrying a short text summary.

## 10. Testing and evaluation

### 10.1 Acceptance tests (all must pass)

| ID | Scenario | Pass condition |
| --- | --- | --- |
| AT-1 | Clean audio of the Flow A sentence | Read-back names शर्मा जी, 1 day, 500, 200 received. After yes, two entries exist and the spoken balance equals the ledger. |
| AT-2 | Same sentence with 10 dB grinder noise | Read-back is correct, or a clarification is asked. A wrong read-back with no flag is logged as an eval failure. |
| AT-3 | Voice balance query for one employer | Spoken numbers equal the ledger. |
| AT-4 | Query for all employers | One line per employer, largest balance first. |
| AT-5 | Voice undo | Last entry read back, confirmed, VOID appended, balance restored. |
| AT-6 | Work with no rate | One question asked for the rate, then the entry completes. |
| AT-7 | Colloquial numbers: डेढ़ सौ मिले, ढाई हज़ार दिहाड़ी | Parsed as 150 and 2,500 (unit tests plus at least 5 real recordings). |
| AT-8 | Rate of 5,000 per day | Plausibility question asked before the read-back. |
| AT-9 | Same entry twice in 10 minutes | Duplicate question asked. |
| AT-10 | Gnani returns 503 | Two retries, then FAILED with a Retry button. Audio is preserved. Retry succeeds later. Ledger untouched. |
| AT-11 | Delete my data | All rows and files removed. `/api/integrity` is OK in normal use and reports BROKEN in a test DB where a row was altered by hand. |
| AT-12 | Full unit suite with GNANI\_MOCK=1 | Passes offline. |
| AT-13 | Statement PDF | Devanagari renders correctly and totals match the ledger. |
| AT-14 | Latency on 4G, 20 trials | Report p50 and p95 from end of speech to start of reply audio. Goal: p50 at most 5 s. |

### 10.2 Evaluation corpus and harness

**Corpus (HUMAN records, agent builds the harness).** About 60 utterances, each recorded by at least 3 speakers (one female) on at least 2 phones. Speakers work from situation cards, not scripts (for example: you worked two days for Sharma ji, rate 450, he gave you 300), so the phrasing is natural. Coverage: add work and payment (15), work only (8), payment only (8), advance (4), balance queries (8), undo (4), yes or no (6), colloquial fractions (7), Hinglish (6). Each file has a truth JSON in the same schema as `ParseResult`.

**Variants** produced by `eval/mix_noise.py` (ffmpeg or pydub): clean; mixed with real recorded site noise (angle grinder, drilling, traffic, crowd) at about 20, 10 and 5 dB SNR; telephone-band (300 to 3,400 Hz band-pass, 8 kHz, mu-law, back to 16 kHz); speakerphone at 1 metre (re-recorded). **HUMAN:** record the ambient noise yourself or use CC0 sources and note the licence in `eval/NOISE_SOURCES.md`.

**Metrics.**

| Metric | Definition | Goal (clean) | Goal (10 dB) |
| --- | --- | --- | --- |
| Intent accuracy | Correct intent | 95% or more | 90% or more |
| Amount exact match | Every amount and day count in the utterance correct before confirmation | 90% or more | 75% or more |
| Employer match | Correct employer resolved | 90% or more | 80% or more |
| Read-back correct | Whole read-back matches truth | 85% or more | 70% or more |
| Wrong and unflagged | Read-back wrong and no gate or clarification fired (the dangerous case) | 5% or less | 10% or less |
| Clarification rate | A gate asked a question (informational) | report | report |
| Latency | Server time per turn, p50 and p95 | report | report |

The goals are targets, not promises. Report whatever is measured. Do not simulate human confirmation: measure how often real workers catch a wrong read-back only in the user test (10.4).

**Harness.** `python eval/run_eval.py --corpus eval/corpus --variants clean,noise10,noise5,tel8k --out eval/report.md`. Cache every STT response on disk keyed by audio sha256 and STT config, so NLU iterations re-run for free. First run: 25 utterances and 3 variants (about 75 STT calls). Run the full corpus once, near the end. `report.md` lists the metrics table, the 15 worst failures with transcripts, boosting on versus off, hi-IN versus en-IN, and single versus dual pass.

### 10.3 Unit and property tests (no network)

Number parser (Appendix B vectors, plus round-trip number to Hindi words to number for 0 to 99,999), normalizer, cue and field assignment, date resolution (freeze the clock), employer fuzzy matching, each safety gate, ledger arithmetic and void logic, hash chain, template rendering (no digits left in TTS text), PDF generation smoke test.

### 10.4 Real-user test (HUMAN, 3 to 5 workers)

1. Ask permission first and explain in Hindi what the app does and that nothing is shared. Use made-up employer names for the test. No real wage data is entered.
2. Tasks: add a work-and-payment entry, check one balance, undo an entry. Include one deliberately wrong read-back to see if the person catches it.
3. Observe silently: time to first success, retries, points of confusion, whether the person trusts the read-back, whether the person hears the audio in a noisy place.
4. Record notes, not faces. Quotes and photos only with explicit permission. Thank the person and share what you learned.
5. Write results in `docs/user-test.md` with counts: tasks attempted, tasks completed unaided, wrong read-backs caught. These numbers go in the post and the submission, stated honestly.

### 10.5 Device and browser matrix

Chrome on a budget Android phone (under about 10,000 rupees) is the primary target. Also test Chrome desktop and, best effort, iOS Safari (MediaRecorder produces mp4 there). Test on 4G and on throttled 3G.

## 11. Backlog, schedule and cut lines

### 11.1 Backlog

**P0 (must ship).**

1. Repo scaffold, Dockerfile (ffmpeg and PDF dependencies), pytest, mock mode.
2. Gnani STT and TTS wrappers with timeouts, retries, mocking, credit counter and TTS disk cache.
3. Audio pipeline: browser recording to server-side wav.
4. Normalizer, Hindi number parser, intent and field parser, templates, number to Hindi words.
5. Safety gates G1, G4, G5, G7.
6. Ledger with void logic, balances and hash chain. Conversation state machine.
7. API endpoints: profile, utterance, confirm, retry, employers, ledger, balance, void, health, delete.
8. Frontend: first run, home, listening, confirm sheet, ledger, settings, captions, error states.
9. HTTPS deploy behind an access code.
10. Eval harness, noise mixer and report.
11. Demo seed script with synthetic employers and entries.

**P1 (ship if on schedule).** Statement PDF. Complaint draft PDF. Word boosting with A/B proof. Optional dual pass. Gates G2, G3, G6. Fuzzy employer matching with confirmation. Numeric keypad fallback for amounts. Optional 4-digit PIN. Web Share and wa.me sharing. Export and integrity screen.

**P2 (stretch, only after M2).** WebSocket streaming STT for lower latency. Contractor confirmation link (a voice-note or page where the employer can confirm a balance, strictly opt-in by the worker). Offline queue. LLM fallback. Second language switch (Bengali). Audio tags for a more empathetic tone. Simple usage analytics on the admin side with no personal data.

### 11.2 Day-by-day schedule

Today is Monday 26 October 2026. Agent and Human columns run in parallel.

| Date | Agent | Human | Exit criteria |
| --- | --- | --- | --- |
| Mon 26 Oct | Scaffold repo. Build STT and TTS wrappers and mock mode. Write `scripts/smoke_test.py`. Start `docs/api-findings.md`. | Confirm registration and credits. Create the API key and give it to the agent as an environment variable. Decide solo or team of two. Record 10 sample utterances (clean and with noise). | Smoke test prints a Hindi transcript and saves a spoken reply. |
| Tue 27 Oct | Finish checklist 5.9. Credit probe. Audio pipeline. Number parser, normalizer and tests (Appendix B). | Listen to TTS voices and pick one. Start recording the eval corpus and ambient noise. | **Decision gate G0 (evening):** if clean-speech amount accuracy on the day-1 samples is below 70% even after trying hi-IN, en-IN and boosting, stop and re-plan with the human. Appendix B tests green. Credit budget set. |
| Wed 28 Oct | Parser, gates G1/G4/G5/G7, templates, ledger and hash chain. CLI: audio in, read-back out. | Listen to 20 amounts spoken by TTS and flag mispronunciations. | Unit tests green. CLI works end to end. |
| Thu 29 Oct | API endpoints and state machine. Frontend scaffold with mic and playback. | Open the tunnel URL on the real phone and try it. | Add-entry works on the phone (ugly is fine). |
| Fri 30 Oct | Full frontend screens. Confirm flow. Ledger. First run. | Continue corpus recording. | AT-1, AT-3, AT-5, AT-6 pass by hand. |
| Sat 31 Oct | Error states (AT-10), rate limits, deploy to HTTPS with access code. | Test on a budget Android phone over 4G. | **Milestone M1: walking skeleton deployed.** |
| Sun 1 Nov | Statement PDF, complaint draft, G2/G3/G6, boosting A/B, fuzzy employers, numeric keypad. | Finish corpus recording with all speakers. Verify the labour-authority wording for the complaint draft. | AT-7, AT-8, AT-9, AT-13 pass. |
| Mon 2 Nov | First eval run (25 utterances, 3 variants). Fix the top failures. Tune thresholds. | Line up 3 to 5 workers for tomorrow. Prepare consent script. | **Milestone M2: feature freeze.** P0 and P1 done. Only bug fixes after this. |
| Tue 3 Nov | Demo seed script. Final eval run on the full corpus. Blocker fixes. | User tests with workers. Film the demo on the deployed app. | Footage, `eval/report.md`, `docs/user-test.md`. |
| Wed 4 Nov | README, architecture diagram, draft `SUBMISSION.md`. Tag release v1.0. | Edit the video and **publish the post by evening.** Save the post URL. | Post live. Nominated link saved. |
| Thu 5 to Sun 8 Nov | Bug fixes only. Watch credits. Finish `SUBMISSION.md`. | Reply to every comment. Share honestly in relevant communities. Optional follow-up post with eval and user-test numbers. | No regressions. Links all work. |
| Mon 9 Nov | Final check of the live URL. | **Submit the entry.** | Submission confirmation saved. |
| Tue 10 Nov | Buffer only. | Buffer only. Deadline 11:59 PM IST. |  |

### 11.3 Cut lines (apply automatically and tell the human)

- If M1 is missed by more than half a day: drop everything in P1 except the statement PDF.
- If amount accuracy on the first eval run is under 80% on clean audio: turn on dual pass by default, add a separate spoken amount confirmation (say the amount again), and limit each utterance to one operation.
- If the PDF stack fights back for more than 2 hours: ship the statement as a styled web page with a print button.
- If credits fall under the reserve: freeze evals, serve from cache, and ask the Gnani community on Discord about options.

## 12. Demo, post and submission

### 12.1 The 60-second demo (film on the deployed app)

Format: vertical 1080 x 1920, burned-in Hindi and English subtitles, real app audio kept audible, no music over speech. Everyone on camera is a consenting volunteer. Say on screen that names and amounts are made up.

| Time | Shot | On-screen text or line |
| --- | --- | --- |
| 0:00 to 0:05 | Black screen, one stat | Informal workers are paid on spoken agreements. 12% went unpaid at least once in a month (NBER SI 2025 study of India's construction labour market). |
| 0:05 to 0:15 | Worker on a real site, grinder or traffic noise audible, taps the mic and speaks | Hindi subtitles of what he says. |
| 0:15 to 0:27 | Screen recording: transcript appears, app reads the entry back with captions, he says haan | Confirm before save. |
| 0:27 to 0:37 | He asks how much is owed. The app speaks the balance | Balance in large type. |
| 0:37 to 0:45 | Ledger timeline, tap to replay the original clip. Statement PDF opens | Every entry keeps its recording. |
| 0:45 to 0:55 | Results card with real numbers | Built on Gnani Prisma v2.5 and Timbre v3.0. Tested on \[N\] utterances including 10 dB site noise: \[X\]% amounts right. Tried with \[K\] real workers. |
| 0:55 to 1:00 | Closing frame | Bol do, hisaab pakka. #GreatIndianAIInternshipChallenge #GnaniAI |

Honesty rules: show the real UI and real latency (cut dead air only if you say edited for length); never show a faked read-back; if a take had a clarification question, keep it in because it shows the safety design.

### 12.2 Post copy (fill the brackets with real numbers only)

English:

> Daily-wage workers are paid on spoken agreements. When there is a dispute, there is no record. I built Hisaab: a worker says what work they did and what they were paid, in Hindi. The app reads it back, the worker confirms, and the ledger keeps the entry with its recording. Built on Gnani AI's Prisma v2.5 (speech-to-text) and Timbre v3.0 (text-to-speech). Tested on \[N\] utterances, including site noise, and with \[K\] workers. All data in the demo is made up. \[one honest limitation sentence\] #GreatIndianAIInternshipChallenge #GnaniAI

Hindi (second post or comment): दिहाड़ी मज़दूरों का हिसाब अक्सर मुंहज़ुबानी होता है। Hisaab में बोलिए, सुनिए, पक्का कीजिए। Bol do, hisaab pakka.

**Posting rules.**

- Upload the video natively. Put both required hashtags in the post text. Tag Gnani AI (LinkedIn: type @ and pick the Gnani.ai company page. X: the handle linked from the Gnani site footer is @GnaniAi; check it before posting).
- Tagging alone does not complete the entry. Nominate the post link(s) in the submission form. One nominated post per platform. The post must be live before the final submission.
- Post by Wednesday 4 November so engagement accumulates before the cutoff. Evening in India is the usual high-attention window, but treat that as a guess and not a rule.
- Organic only. Do not buy engagement, use bots, pay for promotion or join engagement swaps. Share with real communities (college groups, local developer groups, people who work with labour issues) and ask for honest feedback. Reply to every comment.
- Do not post a live access code publicly. Offer a time-limited code in replies if someone wants to try it.

### 12.3 Submission content (draft in SUBMISSION.md)

| Field | Draft |
| --- | --- |
| Title | Hisaab: a Hindi voice wage ledger for daily-wage workers |
| Problem | Informal workers are paid on spoken agreements with no record, so wage disputes cannot be settled from anything the worker holds. |
| Who uses it | Daily-wage construction and labour workers who speak Hindi or Hinglish and use budget Android phones. |
| Gnani models and APIs | Prisma v2.5 STT REST (`POST /stt/v3`, hi-IN, verbatim output, word boosting for employer names, optional ITN pass). Timbre v3.0 TTS (`POST /api/v1/tts/inference`, voice \[chosen voice\], Hindi). |
| Each member's contribution | **HUMAN:** one line per person. |
| Written explanation (200 to 300 words) | Problem. Solution flow. How each Gnani model is used. Design decisions: confirm before save, safety gates, append-only ledger. Results: eval numbers and user-test counts, stated plainly. Limitations. Next steps. |
| Demo video | The 60-second video file or link. |
| Nominated posts | One link per platform used. |

Final checklist: both hashtags present, posts public and live, links open in a private window, video plays, live URL works, access code works, no real personal data anywhere, SUBMISSION.md matches what was submitted.

## 13. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Hindi STT is less accurate on noisy site audio than hoped | Day-1 measurement and gate G0. Confirm-before-save and safety gates. Dual pass option. Short utterances. Report numbers honestly. |
| Colloquial amounts (डेढ़ सौ, ढाई हज़ार) come back as unexpected text | Test on day 1. Our own parser handles spoken forms. Ask the amount again. Numeric keypad fallback (P1). |
| Credits run out | Credit probe, budget, mocks, caches, rate limits, access code, 30% reserve. |
| API outage during filming or judging | Film early (3 Nov). Cached TTS for demo phrases. Degraded mode. Keep backup footage. |
| Word boosting silently does nothing | A/B test in the eval. Code asserts the transcript changed in the test fixture. |
| TTS mispronounces amounts | Spoken-word numbers. Listen to 20 amounts on day 3. Adjust phrasing. |
| Autoplay or microphone problems on some phones | Unlock audio on the first tap. Captions always. Device matrix. |
| Devanagari PDF shaping is broken | Test on day 1. Chromium fallback. Web page fallback. |
| Post gets low engagement | Strong 60-second demo, early posting, honest outreach, follow-up post with results. Engagement shortlists and interviews decide, and neither is fully in our control. |
| Privacy harm or data exposure | Private by default, delete button, minimal data, no real data in the demo, consent in all tests. Do not claim legal compliance. |
| Overclaiming legal value | Wording rule: record, not proof or evidence. Complaint letter is a draft. |
| Scope creep | Backlog labels and cut lines. Every task maps to a backlog item. |
| Docs and marketing disagree on languages | Trust the API docs and measured behaviour. Log differences in `docs/api-findings.md`. |
| Solo schedule slips | Milestones M1 and M2 and automatic cut lines. |

## 14. Repository, working agreement and first steps

### 14.1 Repository layout

```
hisaab/
  README.md  AGENTS.md  .env.example  Dockerfile  docker-compose.yml
  docs/  api-findings.md  DECISIONS.md  STATUS.md  user-test.md  situation_cards.md
  backend/
    pyproject.toml
    app/
      main.py  config.py
      gnani/  stt.py  tts.py  errors.py  mock.py  credits.py
      audio/  convert.py
      nlu/  normalize.py  numbers_hi.py  words_hi.py  parse.py  gates.py  llm_fallback.py  templates_hi.py
      ledger/  models.py  service.py  hashchain.py  balance.py
      pdf/  statement.py  complaint.py  templates/
      api/  routes.py  schemas.py  deps.py
    tests/  (unit, property, api tests; fixtures with recorded STT outputs)
  eval/  corpus/  mix_noise.py  run_eval.py  NOISE_SOURCES.md  report.md
  frontend/  (Vite + React + TypeScript PWA)
  scripts/  smoke_test.py  seed_demo.py
```

### 14.2 Agent working agreement (copy into AGENTS.md)

1. Read the relevant docs.gnani.ai page before writing each integration. Never invent an API field. If docs and behaviour disagree, trust measured behaviour and log it in `docs/api-findings.md`.
2. No secrets in git. Only `.env.example`.
3. Small commits. Run tests before each commit. Number parser and ledger code are written test-first.
4. Every user-facing sentence comes from a template. No free-form generated text goes to workers.
5. Every task maps to a backlog item (P0, P1 or P2). When behind schedule, apply the cut lines in 11.3 and tell the human.
6. Keep `docs/DECISIONS.md` (decision, reason, date) and an end-of-day `docs/STATUS.md` (done, blocked on HUMAN, next, risks, credits left).
7. Protect credits: use mock mode and caches in development. Never run STT or TTS inside loops without a cap.
8. Use synthetic data only in development and demos.
9. Ask the human only for items in the HUMAN list, or when a decision gate fires.

### 14.3 First 60 minutes (agent)

1. Initialise the repo and structure above. Dockerfile with ffmpeg and the PDF dependencies.
2. Create `.env.example` from section 4.
3. Implement `gnani/stt.py` and `gnani/tts.py` with mock mode. Write `scripts/smoke_test.py`: takes a wav, prints verbatim and ITN transcripts with latency and request ids, then synthesizes a sample read-back and saves it.
4. Create `docs/api-findings.md` with the 12 checks from 5.9 as a checklist.
5. Write the failing tests from Appendix B for the number parser.
6. Generate `docs/situation_cards.md`: 60 short situations for the human to speak from, in Hindi and English, covering the corpus categories in 10.2.
7. Post a STATUS note listing everything blocked on HUMAN.

### 14.4 HUMAN task list

| Task | By |
| --- | --- |
| Confirm registration, eligibility and 5,000 credits. Create the API key and hand it to the agent as an environment variable. | Mon 26 Oct |
| Decide solo or team of two (teammate must meet the same eligibility rules). | Mon 26 Oct |
| Record 10 sample utterances, clean and with noise. | Mon 26 Oct |
| Listen to voices and choose one. Check 20 spoken amounts. | Tue 27 to Wed 28 Oct |
| Record the eval corpus (3 or more speakers, 2 or more phones) and ambient noise. | Tue 27 Oct to Sun 1 Nov |
| Test on a budget Android phone on 4G. | Sat 31 Oct |
| Verify the correct labour authority and letter format for the complaint draft. | Sun 1 Nov |
| Find 3 to 5 workers, get consent, run the user tests. | Tue 3 Nov |
| Film, edit, post. | Tue 3 to Wed 4 Nov |
| Engage honestly with comments. | Wed 4 to Sun 8 Nov |
| Submit. | Mon 9 Nov |

### 14.5 Decisions the human makes by Tuesday 27 October

Solo or team of two. Which city to film and test in. Whether to allow an LLM fallback and with which provider (default is none). Hosting provider and a domain or subdomain if wanted. Whether you are comfortable judging Hindi transcripts yourself (if not, add a Hindi-speaking reviewer for the corpus labels).

## Appendix A. Hindi phrase bank (templates)

Write every number as Hindi words before sending text to TTS. Days: 1 is एक दिन, 0.5 is आधा दिन, 1.5 is डेढ़ दिन, 2.5 is ढाई दिन.

| ID | Template |
| --- | --- |
| T\_WORK\_PAY | {employer} के यहाँ {days\_words} का काम, दिहाड़ी {rate\_words} रुपये, और {paid\_words} रुपये मिले। \<pauses> सही है? |
| T\_WORK\_ONLY | {employer} के यहाँ {days\_words} का काम, दिहाड़ी {rate\_words} रुपये। \<pauses> सही है? |
| T\_PAY\_ONLY | {employer} से {paid\_words} रुपये मिले। \<pauses> सही है? |
| T\_ADVANCE | {employer} से {amount\_words} रुपये एडवांस मिला। \<pauses> सही है? |
| T\_COMMITTED | लिख लिया। {employer} के यहाँ अब कुल बाकी {balance\_words} रुपये। |
| T\_BALANCE | {employer} के यहाँ {days\_words} का काम, कुल कमाई {earned\_words} रुपये, मिले {received\_words} रुपये, बाकी {balance\_words} रुपये। |
| T\_BALANCE\_ZERO | {employer} के यहाँ कोई बाकी नहीं है। |
| T\_ASK\_EMPLOYER | किसके यहाँ काम किया? |
| T\_ASK\_RATE | दिहाड़ी कितनी थी? |
| T\_ASK\_AMOUNT | रकम फिर से बोलिए। |
| T\_NEED\_AGAIN | समझ नहीं आया, फिर से बोलिए। |
| T\_REJECTED | ठीक है, छोड़ दिया। फिर से बोलिए। |
| T\_UNDO\_CONFIRM | यह एंट्री हटाऊँ? {summary}। सही है? |
| T\_UNDONE | हटा दिया। |
| T\_PLAUSIBLE | {amount\_words} रुपये की दिहाड़ी? पक्का? |
| T\_DUP | यह पहले ही लिखा है। फिर से जोड़ूँ? |
| T\_EMPLOYER\_NEW | नया मालिक {employer} जोड़ूँ? |
| T\_EMPLOYER\_CHECK | {employer} ही? |
| T\_FAIL | थोड़ी देर बाद फिर कोशिश करें। |
| T\_WELCOME | नमस्ते। माइक दबाइए और अपने काम का हिसाब बोलिए। |

## Appendix B. Hindi number test vectors

| Spoken | Value |
| --- | --- |
| सौ | 100 |
| पाँच सौ | 500 |
| दो सौ पचास | 250 |
| सवा सौ | 125 |
| डेढ़ सौ | 150 |
| ढाई सौ | 250 |
| पौने दो सौ | 175 |
| सवा दो सौ | 225 |
| पौने तीन सौ | 275 |
| साढ़े तीन सौ | 350 |
| सवा पाँच सौ | 525 |
| पौने पाँच सौ | 475 |
| साढ़े सात सौ | 750 |
| बारह सौ | 1,200 |
| अठारह सौ | 1,800 |
| एक हज़ार | 1,000 |
| डेढ़ हज़ार | 1,500 |
| ढाई हज़ार | 2,500 |
| साढ़े तीन हज़ार | 3,500 |
| दो हज़ार पाँच सौ | 2,500 |
| तीन हज़ार दो सौ पचास | 3,250 |
| पच्चीस | 25 |
| पचहत्तर | 75 |
| निन्यानवे | 99 |
| एक लाख | 100,000 |
| सवा लाख | 125,000 |
| डेढ़ लाख | 150,000 |
| 500 (digits in the transcript) | 500 |
| दो-तीन सौ | AMBIGUOUS (ask the worker) |
| आधा दिन | 0.5 days |
| डेढ़ दिन | 1.5 days |

Also test spelling variants (हज़ार and हजार, डेढ़ and डेढ, ढाई and अढ़ाई) and the same values written as digits.

## Appendix C. Example API calls (verify against the live docs first)

```bash
# STT: verbatim transcript with word boosting
curl --request POST --url https://api.vachana.ai/stt/v3 \
  --header 'X-API-Key-ID: '"$GNANI_API_KEY" \
  --form audio_file='@sample.wav' \
  --form language_code=hi-IN \
  --form format=verbatim \
  --form 'bias_list=["शर्मा","वर्मा"]' \
  --form bias_score=1.0

# STT: ITN pass (digits, rupee sign, Indian grouping)
curl --request POST --url https://api.vachana.ai/stt/v3 \
  --header 'X-API-Key-ID: '"$GNANI_API_KEY" \
  --form audio_file='@sample.wav' \
  --form language_code=hi-IN \
  --form format=transcribe

# TTS: Timbre v3.0 (audio_config values are a VERIFY item)
curl -X POST https://api.vachana.ai/api/v1/tts/inference \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key-ID: '"$GNANI_API_KEY" \
  -d '{"text": "लिख लिया। शर्मा जी के यहाँ अब कुल बाकी तीन सौ रुपये।", "voice": "Shivani", "model": "timbre-v3.0", "language": "hi-IN", "audio_config": {"container": "mp3", "bitrate": "96k"}}' \
  --output reply.mp3
```

## Sources

- Challenge page: https://www.gnani.ai/internship
- API docs index: https://docs.gnani.ai/llms.txt (STT REST, TTS REST, available voices and quick start pages)
- Varun K, Wage theft, Reneging and Liquidity Constraints in Informal Labor Markets, NBER Summer Institute 2025 slides
- Berkeley Haas IBSI research page on wage disputes in Mumbai's labour nakas
