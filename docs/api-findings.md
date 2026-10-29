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
