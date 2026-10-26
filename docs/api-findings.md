# Gnani API findings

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
