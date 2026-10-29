# Speech B2: coordinator implementation

The external interrupted prefix and incompatible continuation were not integrated.
Coordinator completed a compact replacement in backend/app/evaluation/conversations.py,
CLI eval/replay_conversations.py, fifteen JSON fixtures, README and focused tests.
The earlier repair request is superseded; no further Agent 1 B2 response is needed.

## Behavior

Strict bounded plans validate in full before application startup. Real FastAPI ASGI
handlers process unique PCM uploads using isolated synthetic transcript manifests.
Each scenario owns a temporary SQLite/audio directory. Scoped clocks support
midnight, expiry and restart; HTTP transport is blocked and usage reservations
must remain zero. Cleanup closes SQLite engines and restores clocks even during
cancellation. Replay is serial and intended for a separate developer process.

After every action, the harness checks immutable prior financial rows, exact row
counts, zero employer/financial writes before final confirmation, integrity and
owned source ordering/hashes. Scenario expectations strengthen exact amounts,
balances, dates and role sequences. It saves sanitized atomic JSON/Markdown reports
with fixture/core-source fingerprints, failures and incomplete scenarios. No tokens
or temporary absolute paths are serialized. CLI exits nonzero for failed scenarios.

Covered: missing employer/rate/payment amount, multi-operation work/payment,
voice/button final confirmation, all four distinct stages including fuzzy identity,
No at each stage, cross-profile/stale batches, replacement, restart, expiry, date
anchoring across midnight, balance query, VOID No/yes/replay, missing mock fixture.

## Verification

15 shipped scenarios pass through the CLI. Nine focused harness tests pass,
including malformed-plan rejection before app construction, failed-scenario
reporting with later success, zero-network guard, cancellation reporting, context
restoration and temporary cleanup. Full backend suite: 586 passed, 5 Windows
symlink skips, existing Starlette TestClient deprecation warning. Ruff and whitespace
checks pass. See eval/conversations/README.md for reproducible commands and limits.

## Limits

No production financial/confirmation/provider code changed. These are scripted
mock transcripts and tones, not measured recognition or TTS quality. Browser,
physical Android, real recordings and deployment remain human/live prerequisites.
The suite is representative; existing retry, retention and purge tests continue
to cover those faults separately. Reports are local diagnostics, not authenticated
records. Keypad remains unintegrated and is handled independently.
