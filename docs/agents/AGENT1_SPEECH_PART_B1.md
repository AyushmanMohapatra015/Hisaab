# Agent 1: Speech Part B1 — reliable paired model evaluation

Read ALL attachments before writing code. Part A is integrated; use the attached
current source as authoritative. Existing suite: 566 passed, 5 skipped. These are
offline regression results, not speech accuracy. Return narrow diffs and complete
new modules with tests marked UNRUN. Do not redo Part A or propose whole-file
replacements. New modules may live under backend/app/evaluation and eval/.

This is the first half of Part B. Implement evaluation correctness and paired
comparison now. Conversation replay is B2, queued until this response is reviewed.
Do not request missing frontend or API files: neither is in this assignment.

## Boundaries

- Read https://docs.gnani.ai/api/STT/speech-to-text before provider-related changes.
  Separate documented facts and measured results in docs/api-findings.md.
- Preserve Prisma v2.5 default, explicit Hindi verbatim, mismatch rejection,
  zero default live allowance and existing production retry/confirmation contracts.
- No live calls, downloads, package installation, frontend, financial schema,
  production parser or ledger changes. Use synthetic fixtures and mocked HTTP.
- No published artifacts or invented accuracy/latency numbers.

## 1. Close evaluation gaps before comparison

1. Current --cache-only forces gnani_mock=True and consequently cannot read live
   cache keys. Separate cache source identity (mock/live) from permission to call.
   Add an explicit cache-source selection. Live cache reading must require neither
   credentials nor a nonzero budget. Mock and live cache identities must never mix.
   Offline/cache-only paths must not construct a network-capable transport or
   mutate/create a provider usage database. Assert this with spies/failing clients.
2. Preflight every requested label/variant and model's final request context before
   any conversion or call. Corpus preflight currently omits topic, speaker_names
   and previous_text. Validate types before tuple conversion; malformed containers,
   a late invalid context, unsupported model/context combinations, missing requested
   variants, duplicate selections and out-of-range caps must fail before any call.
   Keep context limits aligned with documented behavior; do not truncate money.
3. Never silently clear explicitly configured boost settings to make a model
   switch succeed. Define and document unambiguous model-specific configuration.
4. Validate cached payload schema, requested/observed identity and provenance.
   A malformed, tampered or mismatched record cannot become a verified success.
   Offline cache errors are explicit; live replacement requires normal budgets.
5. Current failed calls abort before final metadata is emitted. Preserve sanitized
   partial rows, attempted/failed counts and budget usage on provider failure,
   cancellation and local cap exhaustion. Do not swallow KeyboardInterrupt or
   convert cancellation to success. Write checkpoints atomically and fail closed
   on incompatible resume plans. Do not store credentials or arbitrary exceptions.
6. Distinguish cache hits, successful new clips, attempted clips and actual HTTP
   attempts including retries. A per-run attempt ceiling must stop retries at the
   ceiling without resetting/bypassing the persistent production budget. Keep this
   adapter local to evaluation; no production Transport behavior changes.
7. STT timing wraps the HTTP request, including transfer, retries and waits; do not
   describe it as excluding upload. Cached timing is historical. Mock timings are
   excluded from provider latency summaries. Reports are developer diagnostics:
   parse equality does not prove spoken readback or financial gate safety.

## 2. Paired comparison runner and report

Implement a bounded CLI comparing exactly prisma-v2.5 and prisma-v3.0 on the same
audio hashes, truth labels, reference dates and variant selections. Default offline
or mock; live requires explicit mode and shared total HTTP-attempt allowance across
both models. Persist progress and allow exact compatible resume. Record source,
request configuration and corpus hashes, UTC run time, mock/live/cache origin,
requested and observed models, verification status and timing scope per row.

Use pure comparison/report functions. Report expected pairs, complete pairs,
missing caches, missing variants, provider errors, unknown identity and model
mismatch separately. All planned clips belong in denominators. Show both planned
accuracy and clearly labelled conditional-on-success accuracy, never drop failures.
For clean/noise/telephone variants and optional anonymous speaker/device labels,
report exact numeric fields, employer, full operation including date, intent,
clarification and unflagged parse mismatch. Do not claim production warning gates
ran. Compare latency on equivalent successful pairs only, with N and provenance.
No automatic default-model change, no significance claim from a tiny fixture set.

Add backward-compatible optional corpus metadata with bounded anonymous labels.
Keep truth and outputs out of STT hints unless already explicitly provided as
request context. Record context so comparisons do not hide different assistance.

## 3. Meaningful offline verification and human guide

Tests must cover: invalid final label causes zero calls; source-separated caches;
live cache reading without credentials/network/budget writes; bad cache provenance;
same audio with different model/context keys; failed and missing pair denominators;
retry attempts capped across both models; interrupted resume without double-counts;
changed source/labels/config rejected on resume; no secret values in artifacts;
mock timing excluded. Reuse existing regression coverage rather than duplicating it.

Provide a ten-recording HUMAN collection guide: synthetic money/names, consent,
two phone labels and multiple speakers where available, reviewed transcript and
expected money/date/employer, clean plus derived noise/telephone variants with
original identity preserved. Separate real worker speech and scripted speech.
Provide exact offline commands and an acceptance matrix. List unresolved human
prerequisites; do not claim actual recordings or measured provider performance.

## Return format and continuation

Start with attachment inventory confirmation and a short architecture plan. Then
complete new files and narrow diffs with authoritative paths, tests marked UNRUN,
commands and limitations. Finish each file before output limits. If interrupted,
give a checkpoint listing completed files, remaining files and last full boundary;
continue from that boundary without repeating delivered work. Do not start B2.

Coordinator saves response as Responses_Agent1/SPEECH_PART_B1_RESPONSE.txt.
