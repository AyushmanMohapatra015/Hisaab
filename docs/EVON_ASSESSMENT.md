# Evon assessment — 2026-10-30

Assessment only. Evon remains disabled; no weights downloaded, external inference
called, GPU rented or feature implementation authorized by this assessment.

## Verified facts, distinct from our recommendation

[Model card](https://huggingface.co/gnani/gnani-evon-v3.3-30B-A3B): text input/output,
30B MoE with about 3.5B active parameters, BF16, Linux and NVIDIA server hardware
listed, Apache 2.0. The current page says this exact model is not deployed by a
Hugging Face Inference Provider. A model repository is not a ready hosted API.
The card warns against unassessed high-stakes use, including financial advice.
Its benchmarks are publisher results, not Hisaab wage-extraction measurements.

Engineering estimate: 30 billion BF16 weights alone occupy roughly 60 GB before
runtime memory, states and concurrency. Active parameter count does not make the
full checkpoint a 3.5B download. Local laptop RAM measured about 15.7 GiB; this
does not establish adequate memory or GPU support. Quantization and offloading
need separate compatibility, memory, speed and accuracy evaluation.

[Challenge page](https://www.gnani.ai/internship): genuine use of at least one
Gnani model/API is sufficient; Evon is listed among the build resources. Current
selection description says verified demo engagement determines shortlisting and
individual assessed skills/interviews/role fit determine offers. Category awards
have separate criteria. Registration terms remain authoritative. This differs
from the human's assumption that project quality alone determines internship offers.

## Useful possibilities and their practical limits

| Role | Potential benefit | Required work / reality check |
| --- | --- | --- |
| Optional transcript-to-proposal fallback | More varied Hindi/Hinglish wage phrasing | Preserve raw STT, bind every amount/day/date/name to sources, validate strict schema and require existing confirmation. It cannot reconstruct unheard words. |
| Read-only query planner | Select employer/date filters for richer ledger questions | Backend enforces ownership and allowlisted query arguments, computes sums, and renders fixed replies. No model-generated SQL or financial totals. |
| Ambiguity detector / second opinion | Ask a clearer question rather than guessing | Disagreement is not ground truth; additional latency/cost. Questions must select approved templates. |
| Offline evaluation case generation | More adversarial/paraphrase cases for tests | Human-reviewed labels required; synthetic cases do not prove field reliability or production integration. |
| Developer/evaluator explanations | Help inspect implementation/evaluation outside worker flow | Secondary tooling; not a reason to add runtime dependency to every worker request. |
| Translation | Possible language assistance in future | Fixed English/Hindi UI already solves current interface need. Generated financial explanations conflict with fixed-template policy. |
| General chat, wage/legal advice or autonomous bookkeeping | Broader demo scope | Poor fit for current brief, model caution and confirmation rules; not recommended. |
| Domain fine-tuning | Future specialized extractor | Requires a defensible dataset, compatible training stack, compute and evaluation. Not a shortcut to a reliable release. |

The strongest candidate is a bounded extraction fallback, but it is substantial
engineering. Current G1 replays source transcripts through the deterministic parser
before writes. An LLM proposal for a phrase that parser cannot understand will
still fail grounding. Simply adding an API call or marking model JSON trusted
does not solve that. Any alternative extractor must extend the independent source
checks and tests without bypassing grounding. TTS still speaks fixed templates.

## Deployment paths

1. An actually available, documented hosted endpoint from Gnani/another authorized
   provider: best operational fit if offered; access, exact model identity,
   retention, usage licence, pricing and budgets must be verified first. No URL,
   API field, programme-credit coverage or availability has been assumed.
2. Separate Linux/NVIDIA service: host the exact model through a supported server,
   expose an authenticated endpoint to Hisaab. Keep FastAPI/SQLite separate from
   GPU lifecycle. Pin revisions and inspect any required remote model code.
3. Dedicated managed GPU endpoint: possible only after confirming this architecture
   is supported; may require custom deployment and billing, not generic HF tokens.
4. Notebook/temporary GPU: useful for a bounded experiment if hardware is adequate;
   disconnected sessions and quotas make it unreliable as the final app backend.
5. Local quantized CPU/GPU runtime: experimental until hybrid-model compatibility
   and speed are demonstrated. Do not promise it fits this laptop or a free GPU.
6. Community demo/Space: exploratory synthetic prompts only; verify who operates
   it and what model it runs. Do not make a private wage app depend on an unknown
   public demo backend or upload worker recordings/records there.

## Recommendation and adoption gate

Finish real voice and device acceptance first. Gather a small manually labelled
set of actual parser failures; establish what additional meaning is needed. Then
run one Evon experiment outside the live worker path. A planned 30–50-case set
could compare exact amounts/dates/employers, unsafe false acceptance, successful
clarification, latency and cost. This count is a plan, not collected evidence.

Adopt only if it improves useful completion without worsening financial safety
and the hosting cost/latency are acceptable. Keep it feature-flagged, timeout-bound
and off by default; unavailable model must fall back to repeat/keypad. No direct
ledger writes. If there is no measured improvement, leave it out and report why.

Adding a third model name alone does not establish product quality. The stronger
interview story is a measured improvement plus a clear explanation of its limits.
Participants' model choices do not tell us their reliability, evaluation or offers.
