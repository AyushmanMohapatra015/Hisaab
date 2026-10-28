# Recording retry limits — 2026-10-28

P0 speech reliability: `UTTERANCE_RETRY_LIMIT` allows two application retries
per failed recording by default, configurable from 0 to 10. The initial upload
is separate. Each speech request still uses its bounded transport retries and
the persistent global HTTP-attempt budget.

An additive `utterances.retry_count` column defaults to zero on old databases.
The authenticated endpoint preserves ownership, failed-status and superseded
recording checks. A conditional SQLite update reserves a retry before awaiting
speech. Failures/interruption consume it; restarts do not reset it. Entry fields,
financial hashes and source provenance are unchanged.

Exhausted error responses set `retry_allowed=false`. Extra retry requests receive
429 `recording_retry_limit` before speech processing. Missing/expired audio keeps
the existing expiry response and does not consume a retry. No new worker prose
is introduced. Upload daily limits remain separate; broader per-profile/global
time-window retry limits remain pending. One server worker is still required.

Tests cover disabled/default limits, final-retry UI metadata, direct endpoint
enforcement, cross-profile isolation, restart persistence and migration of an old
recording table. Existing expiry/supersession tests continue to pass. Synthetic
audio and mocked failures are used throughout; no provider credits were spent.

Full backend regression: **372 passed, 5 skipped** (Windows symlink permissions).
The existing Starlette TestClient deprecation warning remains. Ruff passes.
