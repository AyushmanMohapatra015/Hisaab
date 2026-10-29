# Evaluation reproducibility — 2026-10-29

Fixed a demonstrated mock-cache collision: identical audio bytes with different
fixture filenames previously shared transcripts despite different fixture labels.
Cache schema 2 includes the mock filename, adapter/converter/harness source hashes
and a hash of the configured endpoint, alongside existing language, format,
boost, employer and fixture-manifest settings. Old cache entries are not reused;
future live reruns still require explicit approval and existing call budgets.

Rows now include cache key, original-audio SHA256 and the allowlisted evaluation
configuration. Each report also emits `.meta.json` with UTC generation time,
label/source hashes, selected variants, local miss cap and live misses. Credentials
and absolute local file paths are not exported in the metadata configuration.
The model label documents the current request default, not verified provider
model identity. A future explicit-model integration must update that label and
cache configuration before model comparisons.

The regression first reproduced incorrect transcript reuse, then passed with
separate keys and correct results for two synthetic files. A repeat run verifies
both cached results remain correct. All checks are offline with zero live budget.
These are evaluation-tool checks, not speech accuracy measurements.
