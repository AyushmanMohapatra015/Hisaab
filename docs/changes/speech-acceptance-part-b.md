# Speech Acceptance Part B integration

Completed locally from the interrupted Agent 1 response; no continuation needed.
Raw proposal remains unchanged in Responses_Agent1. It contained a complete script
and six finished tests, then stopped during a parametrized test. Documentation and
remaining tests were completed by the coordinator.

## Added

- scripts/review_live_speech.py: standard-library offline review CLI.
- backend/tests/test_review_live_speech.py: 38 synthetic offline regressions.
- docs/speech-human-review.md: manifest examples, status meanings, manual costs,
  physical Android checklist and ten-recording collection matrix.

The tool reads supported Part A reports, a human manifest and referenced audio,
all under data/live-check. It creates fresh JSON/Markdown summaries, with per-case
pass/pending/fail, exact artifact hashes, anonymous reviewer/device evidence and
separate cost coverage. Report bytes and original/remux audio are independently
bound; old reviews cannot apply silently to changed artifacts. Legacy ad-hoc reports
are explicitly rejected. No fabricated compatibility records or paid regeneration.

## Corrections beyond the proposal

- Reject required STT checks marked not_applicable. Global queries can omit an
  employer check only when the reference does not identify an employer.
- Invalid TTS diagnostics or failed parsing cannot become reviewed_pass; failed
  cases cannot receive physical Android verification through positive feedback.
- Reject boolean coercion, inconsistent budget accounting, malformed comparison
  flags, contradictory model identity, unknown report/manifest fields and duplicate
  JSON keys. Preserve binary TTS identity as unverified.
- Reserve generated unreviewed IDs and reject ambiguous unbound charges. Currency
  units remain separate, and attempt counts never become a cost estimate.
- Block .env/usage.db inputs. Reject path escapes and lexical symlink/junction
  ancestors. Bounds apply to reports, manifests and heard audio.
- Escape Markdown/HTML including bare URL punctuation; omit raw transcripts and
  financial reference names from generated summaries by default.
- Exclusively claim output directories, write JSON as completion artifact, clean
  only owned partial files on I/O failure and never overwrite inputs.
- Finish interrupted tests, fix imports and replace placeholder audio with genuine
  standard-library synthetic WAVs. All testing uses fixtures; no worker audio is
  committed or copied into test sources.

## Limits

SHA256 binds local bytes; it does not authenticate an adversarially edited report.
Reports are private local developer artifacts, not signed wage evidence. Notes
must use anonymous IDs and synthetic context. Local files are trusted against
concurrent hostile changes. Filesystem denial can prevent partial-file cleanup;
only a successfully completed output bundle should be treated as a review result.
The parser comparison is diagnostic equality, not a complete production ledger
gate replay. Physical Android speech review does not imply worker-app validation.
No broader speech accuracy, readiness or sponsor-cost claim is made.

## Credits

Agent 1 supplied the initial report implementation and six complete tests.
Coordinator completed the interrupted work, corrected the issues above, added
regressions, wrote the usage/checklist documentation and verified integration.
