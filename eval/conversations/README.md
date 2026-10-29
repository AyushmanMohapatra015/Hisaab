# Offline conversation replay

The coordinator implemented this harness directly after the interrupted external
B2 responses proved incompatible. No rejected prefix/tail code is required.

Run from repository root with the installed backend environment:

```powershell
.venv/Scripts/python.exe eval/replay_conversations.py --validate-only
.venv/Scripts/python.exe eval/replay_conversations.py --out data/conversation_report.md
.venv/Scripts/python.exe -m pytest backend/tests/test_conversation_replay.py -q --basetemp=data/pytest-replay-new
```

The CLI exits 1 if any scenario fails and 0 if all pass. Invalid plans fail before
any app or report is created. JSON and Markdown reports include every planned
scenario, failed action/boundary, incomplete scenarios on interruption, fixture
and core source hashes. Reports exclude auth tokens and absolute temporary paths.
Reports are written atomically after each scenario and during interruption cleanup.

## Scope

Fifteen synthetic scenarios run through actual FastAPI handlers, real parser,
SQLite ledger, grounding, stage confirmation and source linkage. Unique synthetic
PCM clips map to scripted Hindi transcripts through the production mock manifest.
This tests application behavior; it measures neither speech recognition, native
TTS pronunciation, browser recording/sharing nor production gate accuracy on real
speech. No HTTP provider reservations occur; the startup usage DB may be created.

Coverage includes missing employer/rate/payment amount, date anchoring across
midnight, atomic work+payment amounts and balances, voice/button confirmations,
No at each acknowledgement stage, all four stages with a fuzzy employer, ordered
source roles/hashes/ownership, stale and foreign batches, replacement utterances,
restart, expiry, balance query, original entry/hash immutability, VOID rejection,
VOID commit/replay and intentionally missing STT fixtures.

## Schema and safety

Each JSON file is <=64KiB and declares schema_version=1, id, canonical IST
reference_time and 1..60 actions. A directory has 1..30 unique scenarios. Actors
are created with profile actions; all later references must be defined. Action
ids and actor aliases use ASCII slugs. Unknown keys, non-strict numbers, invalid
times and future batch references are rejected in whole-directory preflight.

Actions: profile, say (scripted text), confirm (yes/no, optional saved batch action
id), ledger, void (owned descending ledger entry index), advance (positive seconds,
maximum one hour) and restart. Expectations always include HTTP status and global
financial entry count; optional state, stage, owned exact balances, descending
amounts/dates and per-entry ordered source roles strengthen particular cases.
See fixtures for exact shapes. No arbitrary URLs, SQL, imports or Python actions.
The missing_fixture flag intentionally omits a scripted turn from the manifest.

Storage is a generated temporary directory per scenario. Clocks and HTTP guards
are scoped and restored, DB engines closed on cancellation, and temporary files
removed. Replay uses a serial process lock because clocks are process globals:
run it in a dedicated CLI/test process, never inside a serving application.
No production data directory, credentials or live mode can be specified by plans.

## Limits

The fixture suite is representative, not exhaustive. It does not cover every
parser phrase, retry/retention/purge fault or malformed legacy database; existing
backend tests cover those separately. Expected transcript text is synthetic,
not evidence of actual model output. Source hashes fingerprint core components,
not the entire environment. Reports and fixtures are local developer artifacts,
not cryptographically authenticated records. Do not treat fixture success as a
passed real-speech quality gate. Keypad is not integrated and is outside replay.
