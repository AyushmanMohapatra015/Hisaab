# Evaluation status

**Not measured.** No multi-speaker corpus has been recorded. There are no real STT, noisy-audio, read-back correctness, or 4G latency results to report.

Offline unit/API tests verify deterministic behaviour on synthetic fixtures. They do not count as the challenge's speech evaluation. See `docs/api-findings.md` for live checks and `docs/situation_cards.md` for recording prompts.

The evaluation harness accepts labelled corpus JSON and caches STT by audio/config. Keep its mock results clearly separated from real evaluation. G0, AT-2, real-recording AT-7, AT-13 and AT-14 remain unverified.
