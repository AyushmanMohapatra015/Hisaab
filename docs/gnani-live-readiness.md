# Gnani integration readiness — 2026-10-29

## Current implementation

Prisma REST transcription and Timbre REST speech generation are implemented in
`backend/app/gnani/stt.py` and `tts.py`, with server-side authentication, bounded
transport retries, persistent HTTP-attempt reservations, mocks and private TTS
caching. This establishes an offline integration, not measured live compatibility.
The default remains `GNANI_MOCK=1`, `CREDIT_CALL_BUDGET=0`.

## First live verification sequence

1. HUMAN: supply the API credential through the server environment, confirm
   dashboard credit balance and authorize a small explicit HTTP-attempt allowance.
   Never paste credentials into responses, browser configuration or Git.
2. HUMAN: provide ten consented synthetic wage recordings with independently
   checked Hindi transcripts and expected amounts. Start with one clean clip.
3. Coordinator: inspect current provider docs and the exact outbound payload,
   then transcribe that single clip under the approved cap. Record sanitized
   response fields, returned model, exact amount correctness and wall-clock latency.
   Transport retries also consume the allowance; do not equate attempts with clips.
4. Generate one deterministic confirmation template with the provisional voice.
   Verify audio response, playback and spoken amount with a Hindi listener before
   expanding to the remaining clips and twenty pronunciation examples.
5. Run a complete recording, clarification, identity acknowledgement and final
   confirmation flow on a real phone. Check the saved amount and original audio.
6. Record results and dashboard credit differences in `api-findings.md`; report
   sample size and failures. Keep noisy speech, boosting and voice comparisons
   separate so the effects can be attributed correctly.

Do not switch the shared development defaults to live or begin bulk calls merely
because credentials are available. Existing caches and mock timings prove no
provider accuracy or latency claim.

## Documentation changes requiring attention

The [STT REST page](https://docs.gnani.ai/api/STT/speech-to-text), read 2026-10-29,
documents a 30-second clip maximum and optional `model=prisma-v3.0`; omitting
`model` selects Prisma v2.5. Our client omits it and caps browser recordings at
25 seconds. The default v2.5 request omits model; opt-in v3 sends it explicitly. Verify the actual returned model before assigning evaluation results.
Older checklist references to clips exceeding 60 seconds are historical; use the
current 30-second boundary for any separately authorized limit probe.

The [TTS REST page](https://docs.gnani.ai/api/TTS/tts-inference) still presents
v2.5 in introductory examples. The configured v3.0 voice/payload needs a measured
live check; do not silently change the brief's model choice to match an example.

## Evon and Odia

The [Evon model card](https://huggingface.co/gnani/gnani-evon-v3.3-30B-A3B)
describes text input/output, including Hindi and Odia, and 30B total parameters
with approximately 3.5B active per token. Its documented deployment targets
Linux/NVIDIA server hardware. Active parameters do not represent total model
storage or guarantee that it fits a small deployment machine.

Evon is not integrated. `LLM_PROVIDER=none` is enforced. A future optional role is
structured intent/field extraction from difficult transcripts, subject to strict
schema validation, numeric grounding, deterministic worker templates and explicit
confirmation. It must be evaluated against the existing parser before adoption.

Odia support in a text model alone does not establish a working Odia voice ledger.
That requires verified STT/TTS support and quality, Odia number parsing/templates,
fonts and independent language-specific acceptance tests. No Odia implementation
is authorized by this readiness document.

2026-10-30: Start with docs/first-live-check.md. Offline readiness checker is available; current local check found no key and no recording. No live call has run.
