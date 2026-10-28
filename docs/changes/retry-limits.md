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

## Daily profile allowance

`PROFILE_DAILY_RETRY_LIMIT` now caps application retries across all recordings
for one profile in an IST calendar day (default 20; 0 disables retries). A
`RETRY_RESERVED` audit event is inserted in the same SQLite write transaction
as the per-recording counter increment, before speech awaits. Failed/interrupted
attempts remain spent; rejected quota requests spend neither counter. Counts
survive restart, reset at midnight IST and remain isolated by worker ID. These
operational events are removed by existing full-profile purge, outside the
financial hash chain. No schema change is needed for this daily allowance.

Quota responses return 429 `daily_retry_limit` and seconds until midnight in
`Retry-After`. Failure responses hide Retry when either allowance is exhausted.
Missing/expired recordings retain the existing expiry behavior. Initial uploads,
provider transport retries and the global outbound-attempt budget stay separate.
This does not add a global daily rate cap; profile recreation is still bounded
by access protection and the global attempt budget. Existing historical retry
counts cannot reconstruct prior retry dates: daily accounting starts with these
new reservation events, while lifetime per-recording counts remain enforced.

Latest backend result: **373 passed, five skipped** for Windows symlink permissions.
The new regression covers two recordings, a second profile, exhausted-request
provider exclusion, restart, exact IST midnight and purge of reservation data.
