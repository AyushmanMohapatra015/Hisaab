# Gnani API findings

## Prisma v3.0 assessment — 2026-10-29

Re-read the [official REST page](https://docs.gnani.ai/api/STT/speech-to-text).
`model=prisma-v3.0` selects v3.0; omission retains v2.5. v3.0 documents keyterms,
topic and additional language/output options. bias_score applies only to v2.5;
itn_native_numerals has no effect on v3.0. Existing explicit verbatim mode should
be retained in any comparison because the numeric parser expects spoken forms.
Explicit model selection and provenance are now implemented in `backend/app/gnani/stt_contract.py`,
`backend/app/gnani/stt.py` and `eval/run_eval.py`:
- `STT_MODEL` is strictly allowlisted to `prisma-v2.5` (default) and `prisma-v3.0` (opt-in experimental).
- Outbound `prisma-v2.5` omits `model`, sets `language_code="hi-IN"`, `format="verbatim"`, `itn_native_numerals="false"`, and sends single-word `bias_list` + `bias_score` when employers and boost score are present.
- Outbound `prisma-v3.0` sends `model="prisma-v3.0"`, `language_code="hi-IN"`, explicit `format="verbatim"` (because v3.0 defaults `hi-IN` without `format` to `transcribe` digits), `keyterms` (JSON array up to 200 items), and optional `topic`/`speaker_names`/`previous_text`, while rejecting explicit `bias_score` configuration and omitting `itn_native_numerals`.
- `Transcript` records `requested_model`, `observed_model`, and `model_provenance` (`mock_unverified`, `unknown_response_model`, or `verified_match`). Mismatched response `model` raises `SpeechError("stt_model_mismatch")`.
- Measured behaviour: **No live API calls have been made.** Offline contract and evaluation tests are UNRUN/synthetic only.
- Part B1 evaluation hardening and paired comparison (`backend/app/evaluation/runtime.py`, `backend/app/evaluation/compare.py`, `eval/compare_models.py`):
  - `STT_V25_BOOST_SCORE` configures `prisma-v2.5` `bias_score` without conflicting with `prisma-v3.0`, whereas explicitly setting `STT_BOOST_SCORE` with `prisma-v3.0` continues to fail closed (`ValueError`).
  - `--cache-source {mock,live}` separates cache identity from network permission so `--cache-only --cache-source live` reads verified live caches offline with zero credentials, zero network transport construction, and zero `usage.db` writes.
  - Live STT timing wraps `transport.post` (including upload transfer, retries, and backoff waits); cached timings are labelled historical and mock timings (`0 ms`) are excluded from provider latency summaries.
  - Measured behaviour remains unchanged: **zero live API calls, zero human audio recordings, and zero provider accuracy/latency numbers are claimed.**

## Documentation refresh — 2026-10-29

Read the official STT/TTS REST pages linked below again. STT now documents a
30-second maximum and optional `model=prisma-v3.0`; omitting `model` selects
Prisma v2.5. Current code omits it and browser recording stops at 25 seconds.
The older >60-second checklist item below is superseded by this documented
30-second boundary for future separately authorized limit probes.
TTS introductory samples still show v2.5; configured v3.0 compatibility remains
unmeasured. See `gnani-live-readiness.md` for the bounded verification sequence.

Measured behaviour: no live calls, model verification, credit measurement or
speech-quality measurements in this refresh. Evon's Hugging Face model card
documents text input/output and Odia support; it does not establish Odia STT/TTS
quality for Hisaab. Evon is not integrated.

Recorded 2026-10-26. **No live API calls have been made. No credits have been measured or spent by this implementation session.** Local mock and HTTP contract tests establish application behaviour only.

## Documentation read

- [Documentation index](https://docs.gnani.ai/llms.txt)
- [STT REST](https://docs.gnani.ai/api/STT/speech-to-text): `/stt/v3`, multipart `audio_file`, `language_code`, `format`, `itn_native_numerals`, optional `bias_list`/`bias_score`; JSON transcript.
- [TTS REST](https://docs.gnani.ai/api/TTS/tts-inference): `/api/v1/tts/inference`, JSON `text`, `model`, `voice`, `language`, `audio_config`; binary audio. WAV is the initial default; documented MP3/96k remains a live verification item.
- [Voice catalog](https://docs.gnani.ai/api/TTS/available-voices): Shivani belongs to Timbre v3.0. Provisional voice only, awaiting listeners.

Auth is `X-API-Key-ID`; keys stay server-side. The introduction still emphasizes v2.5 TTS while the endpoint and catalog describe v3.0. The implementation follows the specific endpoint/catalog and preserves the brief's v3.0 choice. Measured behaviour has not resolved this documentation inconsistency yet.

## Verification checklist — all pending live recordings/credentials

| # | Check | Evidence needed |
|---|---|---|
| 1 | Ten Hindi clean clips, verbatim versus ITN | Labelled transcripts and exact amounts |
| 2 | Same clips with traffic/grinder noise | Record SNR and failures |
| 3 | Colloquial amounts | Include all fraction forms from Appendix B |
| 4 | Employer boosting A/B, including matras | Valid/invalid list comparisons; HTTP 200 alone proves nothing |
| 5 | hi-IN versus en-IN on Hinglish | Compare exact money and employer matches |
| 6 | STT latency on 5–10 s recordings | p50/p95 on this network |
| 7 | MP3 at 96k, audio tags, three candidate voices | Listen with two people |
| 8 | Twenty Hindi-word amounts in TTS | Human pronunciation review |
| 9 | Credit burn | Dashboard before/after ten STT and ten TTS calls; retain 30% reserve |
| 10 | Silence, short and >60 s clips | Codes and sanitized failure categories; separate deliberate probe |
| 11 | WebM and Ogg/Opus acceptance | Measured endpoint behaviour, not assumed |
| 12 | Rate limits | Observations within an approved cap; no stress test |

## Offline evidence

The fixture smoke test prints both scripted transcript formats and saves a valid WAV beep. Retry tests simulate two 503 responses followed by success, and prove 400/401/403 are not retried. TTS cache tests prove repeated phrases use no additional HTTP attempts. Every attempt, including retries, is reserved against a persistent local cap. Mock output and live caches are separated.

This does not verify provider support, billable credit units, speech quality, response latency, noise tolerance or pronunciation. `provider_credit_balance` stays null. G0 cannot be assessed without real recordings; do not claim it passed.

Coordinator verification: B1 offline regression suite now 577 passed, 5 skipped. Official REST documentation re-read during integration. No live behavior measured; previous UNRUN labels refer to the external agent only.

## First live-check preparation — 2026-10-30

Documented: official STT and TTS REST pages re-read. STT defaults to Prisma v2.5
when model is omitted; v3 opt-in remains explicit. Hindi verbatim is explicit.
TTS introductory examples still use v2.5; app v3/Shivani needs live verification.
Sources: https://docs.gnani.ai/api/STT/speech-to-text and
https://docs.gnani.ai/api/TTS/tts-inference.

Local offline observation: readiness check constructed no network client or budget.
Configuration valid, key absent, mock enabled, budget zero, recording missing.
No provider response, credit balance, speech quality or latency measured. See
docs/first-live-check.md for human prerequisites and the single-attempt boundary.


## First authorized live STT observation - 2026-10-30

Documented: official REST STT page re-read before integration:
https://docs.gnani.ai/api/STT/speech-to-text. Hindi verbatim, multipart audio_file,
X-API-Key-ID; omitted model defaults to Prisma v2.5.

Measured: one user-authorized HTTP attempt, one successful response, no retries
or TTS. Original phone OGG converted locally with networking disabled to mono
16 kHz PCM16 WAV, duration 4473 ms. Requested and observed model prisma-v2.5,
verified_match; measured client STT latency 887 ms. Provider transcript preserves
the balance-query meaning, with singular/plural wording differing from the human
reference. Parser classifies both phrasings as UNKNOWN: balance query cue coverage
needs correction before claiming the full flow works. No ledger writes occurred.
Ignored evidence: data/live-check/first-report.checkpoint.json and first-input-metadata.json.
Persistent usage.db records exactly one attempt. Dashboard balance before was
reported as 5000 credits; after-call balance/deduction remains HUMAN_CHECK_REQUIRED.
One clip does not establish general speech accuracy. Development defaults remain
mock and zero budget; .env is ignored and key values were not displayed.


2026-10-30 follow-up: human reports the single STT request cost INR 0.04.
This is a user-observed dashboard charge, not a programmatically measured credit
delta or a guaranteed price per request. No additional provider calls made.
Offline replay of the saved transcript and human reference after the query fix
now yields QUERY_BALANCE with the correct known employer and zero operations.
Original checkpoint is preserved as evidence of the pre-fix parser failure;
private post-fix evidence: data/live-check/first-parser-recheck.json.


## First authorized TTS observation - 2026-10-30

Documented: https://docs.gnani.ai/api/TTS/tts-inference re-read before request.
Timbre v3.0 supports Shivani and hi-IN; audio_config container wav is documented.
Measured: one authorized TTS HTTP attempt using production client and deterministic
synthetic balance template (500 earned, 200 received, 300 remaining). Requested
Timbre v3.0/Shivani/hi-IN, binary WAV returned in 2260 ms client elapsed time.
Binary audio does not independently verify model identity. Provider original WAV
uses a sentinel length: naive wave.getnframes() reports about 44739 seconds.
Local ffmpeg remux, networking disabled, preserved original and created a valid
listening copy with 7.680 seconds of PCM. No additional synthesis or STT calls.
Private listening file: data/live-check/first-tts-listen.wav. Cumulative usage.db
now records 2 HTTP attempts (1 STT + 1 TTS), without reset. Ordinary development
configuration remains mock/zero-budget. Pronunciation and TTS cost await human
review; no general accuracy, physical-phone playback or acceptance claim.


## Speech Acceptance A integration - 2026-10-30

Documentation re-read: https://docs.gnani.ai/api/STT/speech-to-text and
https://docs.gnani.ai/api/TTS/tts-inference. No new fields invented; diagnostic CLI
reuses production STT/TTS request builders and clients at the documented origin.
Offline observations: both named TTS plan specimens run without HTTP or budget
writes. Saved provider WAV diagnostic reports known sentinel header and 7680 ms
actual PCM duration. Hash comparison confirms local .env and real usage.db are
unchanged. Full offline backend suite: 696 passed, 6 Windows symlink skips.
These are local/tooling observations, not new provider behavior or live accuracy.
No new paid calls. First STT cost remains human-reported INR 0.04; TTS cost pending.


## Offline human-review tooling - 2026-10-30

Speech Acceptance B integrated with 38 synthetic offline cases. Full backend:
734 passed, 6 Windows symlink skips. No provider integration contract changed,
no new live measurement, credential readout, paid request or credit observation.
Positive audio feedback remains one human observation; detailed numerical/date
pronunciation, target phone behavior, wider speech quality and TTS cost must not
be inferred from tool tests. Legacy first-call reports are not silently relabelled
as new Part A reports. See docs/speech-human-review.md for evidence collection.
# 2026-10-30 live laptop session preparation

Measured outcome: one actual 8940 ms browser recording reached COMMITTED. Stored
synthetic work: 1 day at INR 500; payment INR 200; date 2026-10-30; remaining INR
300. Persistent usage advanced from 2 to 6: exactly four new HTTP attempts,
including any retries. Allowance exhausted, not reset. Human explicitly reports
clear replies and correct employer, amounts and date. This is one laptop-flow
check, not population accuracy, latency, Android or iPhone acceptance. New dashboard
cost is unreported. Requested models remain Prisma v2.5 and Timbre v3.0/Shivani;
the app did not persist fresh response-model provenance, so do not infer verified
model identity from this run. Private evidence:
data/live-check/laptop-flow-review-20261030.json. This manual app-flow artifact is
not relabelled as a Part A schema report for the Part B review tool.

Documentation rechecked: https://docs.gnani.ai/api/STT/speech-to-text and
https://docs.gnani.ai/api/TTS/tts-inference. STT REST uses audio_file and hi-IN;
omitted model selects Prisma v2.5. Timbre v3.0 supports Shivani/hi-IN. No new
request fields invented; current production clients retained.

Measured locally before human recording: persistent data/live-check/usage.db
contains two historical attempts. Human authorized four additional HTTP attempts,
including retries. Prepared localhost:8021 with cumulative cap six, unchanged
usage database, separate laptop-session.db, no automatic voice confirmation and
15-minute server timeout. Starting/health checks are not successful speech tests.
No result, cost or listening pass is inferred from session readiness.
