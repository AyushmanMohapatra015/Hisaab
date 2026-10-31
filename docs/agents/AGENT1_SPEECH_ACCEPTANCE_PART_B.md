# Agent 1 web task: Speech Acceptance Part B

Implement Part B ONLY. Part A has already been corrected and integrated locally.
Read every SPEECH_B_*.md attachment before responding. These are source snapshots,
not files you can access from a terminal. You are a web agent: return narrow diffs
and complete NEW files. Mark all tests UNRUN. No invented execution/digest claims.
If an attachment is cut off, name the missing source; do not guess or repeat A.

## Context

Hisaab is a Hindi voice wage ledger. Confirmation precedes financial writes;
all worker text is deterministic. The public frontend redesign is a separate task.
Part A adds a developer CLI which defaults offline, accepts explicit per-run and
cumulative live caps, preserves audio and generates private JSON reports. It reuses
the production speech clients. Coordinator fixed syntax, endpoint allowlisting,
WAV truncation diagnostics, path/collision checks and failure reporting. Backend
baseline: 696 passed, 6 Windows symlink skips. Do not undo those corrections.

Measured evidence: one phone STT balance query succeeded in 887ms; identity v2.5
verified. Human reported INR 0.04 charge. One TTS balance specimen requested
v3.0/Shivani and produced 7.68s of audio; binary response cannot verify identity.
Human says it sounds good and clear. Original WAV has streaming length sentinel;
separate local remux is available. Exact numerical/date comprehension, target-phone
app operation, larger speech corpus, and TTS cost remain incompletely assessed.
These are observations, NOT completed acceptance gates or population accuracy.

No credentials, recordings, local reports or cache contents are attached. Use the
embedded exact report writer and synthetic fixtures. The first checks predated
the reusable CLI, so do not assume old reports fit its schema. Handle legacy reports
as unsupported with clear guidance; never silently migrate or fabricate fields.

## Deliverables: offline human evidence and report (P0)

1. NEW scripts/review_live_speech.py: offline CLI that reads one or more Part A
   report.json files and a human-review manifest; emits JSON and Markdown summaries
   under a NEW output directory inside data/live-check. Never call STT/TTS, construct
   an HTTP client, import a runner just to execute it, access .env or usage.db,
   change caps, alter input artifacts, run subprocesses or require new dependencies.
   Standard library is sufficient. Reuse already available helpers if useful without
   triggering their execution or forcing a large shared refactor.
2. NEW backend/tests/test_review_live_speech.py: meaningful offline regressions
   with synthetic reports/audio hashes and no real provider calls.
3. NEW docs/speech-human-review.md: concise usage, manifest example, status meanings,
   compact physical Android checklist and ten-recording collection matrix.
   STATUS/DECISIONS additions should be proposed snippets, not full replacements.

## Evidence binding and validation

- Version the manifest schema. Each review identifies the Part A report by relative
  path plus exact SHA256 of report bytes. Bind the audio actually heard (original
  or optional remux) or STT source clip by path and SHA256 as well. Verify current
  bytes against the report and manifest; stale/mismatched evidence cannot pass.
  Distinguish heard remux from original; never transfer its review to another file.
- Labels: anonymous reviewer ID, reviewed_at with explicit timezone, device class
  (desktop / physical_android / emulated_phone / other), and service. No real names,
  phone numbers or transcripts in public output by default. Do not treat desktop
  listening, emulation or successful synthesis as physical Android validation.
- Strict enumerations/limits; reject unknown fields, bool-as-number, malformed hashes,
  duplicate reviews, duplicate report entries, conflicting identifiers and invalid
  dates. Validate untrusted shapes before indexing. Bound file sizes and report count.
- Read inputs and write outputs only under repo data/live-check. Reject traversal,
  symlinks/junction ancestors, dangling links, oversized/nonregular files, existing
  output collisions and input/output overlap. Validate lexical ancestors before
  resolving. Exclusively claim a new output directory. Do not modify old reports.
- Hashes provide consistency, not authenticity against hostile local modification.
  State this limit. Do not execute content found in reports or manifests.

## Human review semantics

- Use explicit pass / fail / not_assessed / not_applicable values. Empty feedback
  and missing review remain pending, not pass. Explain which evidence is missing.
- STT: human checks transcript meaning, exact financial numbers/dates when present,
  employer identity, and recording-consent provenance. Separate provider output
  from parser correctness. No ops in a balance query does not prove amount accuracy.
- TTS: human checks intelligibility, expected number/date pronunciation where
  applicable, clipping and whether the spoken meaning matches the fixed template.
  Mark irrelevant checks not_applicable only when justified by the specimen.
- Manual cost observations are optional separate evidence. Use decimal strings,
  explicit currency/unit, observation time, and whether value is a charge or balance.
  Do not subtract mixed credit/rupee units, imply account totals, infer cost from
  attempt counts or count the same observed charge twice. Missing cost is pending
  cost evidence, not automatically a functional failure. Preserve user-reported
  provenance. Never fabricate the unreported TTS cost.
- Distinguish transport status, model provenance, human speech review, physical
  device evidence, and cost coverage. A report with cap_exhausted, cancellation,
  malformed audio, unknown attempt accounting or failed parsing cannot become a
  successful end-to-end result just because a reviewer liked a different artifact.
- No overall production-ready/accuracy percentage claim. Report per-case outcomes
  with explicit denominators, failures and pending cases; cache playback timing is
  historical and must not be pooled as fresh live latency. Unverified binary TTS
  model identity stays unverified even after a positive pronunciation review.

## Outputs and command behavior

- JSON machine-readable summary and readable Markdown listing anonymous case IDs,
  evidence status, reasons, checklist coverage and missing human actions. Default
  reports omit raw transcripts, absolute local paths and audio embeds. Render any
  human notes as escaped plain text to prevent Markdown/HTML injection. Private
  artifact references may be relative but must not become external links.
- Validate the whole plan first. On invalid schema/path/hash fail with sanitized
  errors, no partial success report and no rewritten inputs. Missing optional human
  evidence produces a valid pending report. Explicit failure is distinguishable from
  pending. Document exit codes (e.g. complete review, pending/failed review, invalid
  input); do not imply a successful exit proves the app is ready for production.
- Write reports atomically within an exclusively claimed fresh directory; refuse
  reruns at the same location. Local I/O errors must not leak settings or partial
  acceptance claims. Do not add a --live mode or auto-regeneration option.

## Human checklist and collection matrix

Checklist: HTTPS/microphone permission, record/stop limits, audible readback, accurate
amounts/employer/date, explicit final yes before save, no/cancel leaves ledger
unchanged, keypad fallback, interruption/navigation, balance query, PDF download/
share, repeat on real Android. Keep app and speech checks separately identified.
Never mark these done on behalf of the human.

Ten clips cover integer work, half days, compound amounts, work+payment, advance,
relative dates, employer balance, all balances, yes/no and undo. Reuse the existing
collection guide and its privacy rules; define explicit expected data without
pretending samples exist. Keep scope small enough for a complete web-agent response.

## Required regressions

No network/budget/.env access; valid pending vs fail vs reviewed case; report/audio
hash changes; wrong heard-remux hash; unsupported legacy schema; malformed types;
duplicate/conflicting reviews; decimal currency validation; physical vs emulated
phone; failed Part A run cannot pass; transcript/notes injection; output collision;
unsafe paths and Windows reparse points. All fixtures synthetic. Cover behavior,
not internal formatting. Do not refactor Part A unless essential; request exact
additional sources if a required dependency is missing.

## Response structure

Inventory, new files/diffs, UNRUN commands, limitations, proposed doc snippets.
Finish at file boundaries if response limits approach. List unfinished files and
continuation position precisely. Do not repeat completed Part A work or generate
another source upload packet in place of the requested implementation.
