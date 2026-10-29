# Agent 1: speech evaluation, Part A — explicit Prisma selection and provenance

Implement a substantial, focused backend/evaluation capability. Return complete
new modules and narrow diffs against attached source; tests/commands are UNRUN.
Current app has staged financial confirmation and statements. Do not change their
contracts, frontend, numeric grounding or ledger data. Preserve mock defaults,
zero live budget, retention, retries, cancellation and existing evaluation behavior.
No live calls, deployment, package installation or model downloads are authorized.

First read https://docs.gnani.ai/api/STT/speech-to-text and identify the documented
version-specific fields. Log documentation separately from measured behavior.
Prisma v2.5 remains the default; v3.0 is an opt-in experimental setting. Never
infer a model from the endpoint's /v3 path. G2 dual pass remains disabled.

Deliver:
1. Strict allowlisted STT model setting and a pure version-aware request builder.
   v2.5 retains its documented omission/default behavior and bias list/score.
   v3.0 uses its documented explicit model field and supported context fields;
   preserve explicit Hindi verbatim output. Do not enable transliteration,
   codemix, substitution or automatic language detection without parser evidence.
   Never silently ignore user configuration whose meaning changes by model.
2. Requested and observed model provenance: distinguish unknown/missing response
   identity from verified agreement. A mismatch must not silently produce ledger
   proposals. Explain compatibility with legacy mocked v2.5 response fixtures.
   Bound returned metadata and expose no provider credentials. Prefer additive
   Transcript fields with safe defaults; avoid financial schema migrations.
3. Evaluation cache/config updates include model, context, request-builder source,
   audio identity and mock fixture identity. Preserve filename collision fix and
   corpus preflight. Existing caches must not cross model/config boundaries.
   A bounded CLI can select a model for one run without changing shared defaults.
   Retain global HTTP-attempt budget and distinguish transport attempts from
   successful clips and cache hits. Do not introduce unlimited retry loops.
4. Machine-readable evidence distinguishing mock/live/cache-only runs, requested
   versus observed model, source hashes, labels and timing scope. Do not claim
   provider response verification from the request setting or mock fields.
5. Adversarial offline tests: exact v2.5/v3.0 outbound payloads, invalid models,
   unsupported combinations, missing/mismatched response models, malformed JSON,
   zero budget, retry consumption, model/config cache separation and identical
   audio with different mock filenames. Preserve the original test assertions.

Do not alter money templates or add LLM inference. Summarize code changes briefly;
omit repeated source-hash prose. At response limit, finish the current file/function
and stop with an exact checkpoint. Coordinator integrates and executes tests.
Part B follows only after Part A is accepted and its source snapshot refreshed.
