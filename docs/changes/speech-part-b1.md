# Speech Part B1 integration

P0 evaluation reliability; reviewed Responses_Agent1/SPEECH_PART_B1_RESPONSE.txt.
Integrated corpus/context preflight, distinct mock/live/cache-only execution and
cache source identity, strict cached-response provenance, per-run retry-aware
attempt budget wrapping the persistent budget, atomic progress checkpoints and
single/paired reports. Added paired CLI eval/compare_models.py and pure comparison
metrics, plus a ten-recording human collection guide in eval/corpus/README.md.

Coordinator fixes: two incorrect original diff contexts resolved explicitly;
Markdown-wrapped mock URLs corrected; resume fingerprints now cover audio content,
mock manifest, configuration/parser source and single-run outbound request fields.
Changed-audio resume rejection is covered by the comparison regression test.
Default model remains Prisma v2.5, mock enabled, budget zero. STT_V25_BOOST_SCORE
is a model-specific alternative; explicit legacy STT_BOOST_SCORE with v3 fails
closed. Legacy .env.example still contains that setting: remove the legacy boost
setting when deliberately configuring a v3 run; do not silently discard it.

Full offline suite after integration: 577 passed, 5 Windows symlink skips, one
existing Starlette TestClient deprecation warning. Ruff and diff whitespace pass.
No live calls or real speech measurements; mocked HTTP tests are not provider
verification. No frontend, financial schema or confirmation behavior changed.

Limits: corpus variants requested by a run must exist on every label; preflight
rejects missing variants rather than running an incomplete corpus. Unknown response
model identity is separately counted, not a verified model match. Checkpoints and
cache artifacts are local developer inputs, not cryptographically authenticated
records; do not resume artifacts received from untrusted parties. Same-run model
latencies reflect HTTP transfer/retries/waits; cached timings are historical.
Context that is only supported on v3 must be explicitly scoped; common-label
context must be valid for both models. Production warning gates and spoken
confirmation are not simulated by isolated parse comparisons. B2 conversation
replay remains queued. Physical-device/Hindi review and live-quality gates remain.
