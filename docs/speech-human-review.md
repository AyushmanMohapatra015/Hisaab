# Offline speech review — Part B

This developer tool records evidence for individual speech cases. It never makes
speech calls, reads .env or usage.db, changes budgets, or writes ledger entries.
Part A performs bounded collection; Part B reviews its reports and existing audio.
Passing a case is not a production-readiness or general accuracy claim.

## First use

Inputs must be under data/live-check. Use schema 1 live reports produced by
scripts/check_live_speech.py. Earlier ad-hoc first-check reports are intentionally
unsupported. Do not relabel them or run paid calls merely to produce new reports.
Their compatibility findings and human feedback remain in docs/api-findings.md.

Create a UTF-8 JSON manifest under data/live-check, initially:

```json
{
  "schema": 1,
  "manifest_id": "speech-review-01",
  "reviews": [],
  "cost_observations": []
}
```

List the exact Part A reports you want evaluated. Example command (these paths
are examples, not an assertion that new live cases have been collected):

```powershell
.venv/Scripts/python.exe scripts/review_live_speech.py --manifest data/live-check/reviews-input.json --reports data/live-check/runs/stt-case/report.json data/live-check/runs/tts-case/report.json --out-id review-01
```

This writes summary.md and summary.json to data/live-check/reviews/review-01/.
Empty reviews yield pending cases, not automatic passes. Use a fresh --out-id for
each report revision. Existing output folders are refused; inputs are never edited.
You may use --out-dir instead, restricted to a fresh directory under data/live-check.
Do not publish private source reports, recordings or review notes.

## Bind a review to exact files

Add one review per report. Paths are relative to repository root. SHA256 values
must be full lowercase hashes of actual bytes; placeholder hashes will fail.
Get them locally with Get-FileHash -Algorithm SHA256, without uploading private
recordings to third-party hash websites. Changing a report or audio invalidates
the old review. Hashes establish consistency, not authenticity against malicious
local edits. Use anonymous reviewer IDs and accurate timezone-aware timestamps.

Common review fields:

```json
{
  "case_id": "tts-balance-01",
  "report_path": "data/live-check/runs/tts-case/report.json",
  "report_sha256": "REPLACE_WITH_REAL_LOWERCASE_SHA256",
  "service": "tts",
  "reviewer_id": "reviewer01",
  "reviewed_at": "2026-10-30T18:00:00+05:30",
  "device_class": "desktop",
  "tts_review": {
    "heard_variant": "original",
    "heard_audio_path": "data/live-check/runs/tts-case/tts_original.wav",
    "heard_audio_sha256": "REPLACE_WITH_REAL_LOWERCASE_SHA256",
    "intelligibility": "not_assessed",
    "number_and_date_pronunciation": "not_assessed",
    "no_clipping": "not_assessed",
    "template_meaning_match": "not_assessed"
  }
}
```

If you listened to the remux, use heard_variant remux and its exact path/hash,
as recorded by Part A. Do not claim to have listened to the original instead.
Assess each field independently: pass, fail, or not_assessed. Named TTS specimens
contain numbers, so number pronunciation is applicable. No TTS check may be skipped
as not_applicable. Binary audio never verifies the requested model/voice identity.

For STT replace tts_review with stt_review containing:

```json
{
  "clip_path": "data/live-check/recordings/query.wav",
  "clip_sha256": "REPLACE_WITH_REAL_LOWERCASE_SHA256",
  "transcript_meaning": "not_assessed",
  "financial_numbers_and_dates": "not_applicable",
  "employer_identity": "not_assessed",
  "consent_verified": "not_assessed"
}
```

Use financial_numbers_and_dates not_applicable only for a reference without
financial operations; a balance query with no numbers is not an amount-accuracy
test. Financial operations require that check. Transcript meaning and consent
cannot be skipped. Employer identity is applicable when the reference identifies
an employer. Never infer a financial result from an empty operation list.

device_class must be desktop, physical_android, emulated_phone or other. A phone
recording played on a laptop is not a physical_android listening check. Physical
Android case evidence concerns that audio review only, not the whole worker app.

## Optional manual costs

Example cost observation, only after the corresponding charge was actually seen:

```json
{
  "observation_id": "charge01",
  "case_id": "tts-balance-01",
  "kind": "charge",
  "amount": "0.04",
  "unit": "INR",
  "observed_at": "2026-10-30T18:05:00+05:30",
  "observer_id": "reviewer01",
  "provenance": "Manually observed dashboard deduction"
}
```

This is an example amount, not the unreported TTS cost. Our first STT's INR 0.04
charge is human-reported historical evidence; do not attach it to a different call.
Use decimal strings, not numeric/boolean JSON values. Units are INR or CREDITS.
One charge per case/unit prevents duplicate charging in summaries. Balance_before
and balance_after are separate snapshots, not automatically inferred deductions.
INR and credits are never converted, mixed or inferred from HTTP attempt counts.
Missing cost remains separate pending evidence and does not fail a speech review.

## Status and exit codes

| Exit | Meaning |
| --- | --- |
| 0 | All listed cases passed their speech review; other app/device/accuracy gates still apply |
| 2 | Valid output contains pending human reviews or failed cases; inspect status and reasons |
| 1 | Invalid schema/hash/path/accounting or local I/O error; no usable completed output bundle |

Failed transport, mismatched parse or invalid audio cannot be overridden by positive
human feedback. Pending reviews are shown separately from failures. Emulated-phone
review never becomes physical Android evidence. Cached timing is excluded from fresh
live latency. No population accuracy percentages or production-ready label are issued.
If a write fails, the tool removes its own partial output files where possible;
filesystem permissions may prevent cleanup. summary.json is the completion artifact.
Local files are trusted against concurrent hostile modification; no authenticity claim.

## Physical Android checklist (HUMAN, not automatically completed)

Record device/browser, test date, anonymous reviewer and outcome in private notes.
Keep app-flow observations separate from individual audio reviews.

1. Open the actual app over HTTPS; check microphone permission grant and denial.
2. Record/stop a short synthetic wage statement; check the 25-second limit.
3. Listen to the readback; check employer, exact amounts, days and date.
4. Ensure the entry is not saved before the explicit final yes.
5. Reject/cancel a proposal and verify the ledger remains unchanged.
6. Try a missing amount and the numeric keypad fallback, then final confirmation.
7. Navigate or interrupt during recording/playback; no stale audio or entry save.
8. Ask an employer balance query and compare it with the seeded synthetic balance.
9. Download and inspect a Hindi statement PDF on the phone.
10. Exercise native sharing where available; cancellation must not imply it was sent.
11. Repeat after a reload/session change; check saved entries and profile isolation.

Live steps need a separately approved bounded attempt allowance. Do not enable
unbounded live mode or loop recordings. This checklist does not authorize spending.

## Ten-recording collection matrix (planned, not collected)

| Clip | Synthetic case | Human truth to check |
| --- | --- | --- |
| 01 | One day's work | Employer, day, integer rate, date |
| 02 | Half-day work | Exact half day and earnings |
| 03 | One-and-a-half-day work | Duration and rate without rounding |
| 04 | Compound amount | Exact spoken rupees, e.g. fifteen hundred fifty |
| 05 | Work plus payment | Separate earnings and receipt operations |
| 06 | Advance | Advance distinguished from work |
| 07 | Relative-date statement | Reviewed IST reference date and resolved date |
| 08 | Named-employer balance | Correct employer, no write |
| 09 | All-employer query | Scope and no write |
| 10 | Yes/no or undo | Correct intent; confirmation/write safety tested separately |

Use multiple consenting speakers and at least two phones where available, synthetic
names/amounts only, no debt records from real people. Keep team/scripted speech
distinct from worker recordings. See eval/corpus/README.md for the existing guide.
One clip cannot cover both yes and no; collect separate variants if needed and count
each explicitly. None of this matrix is assumed completed by creating a report.
