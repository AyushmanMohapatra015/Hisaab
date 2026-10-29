# Agent 1: speech evaluation, Part B — paired comparisons and conversations

ROADMAP ONLY: send AGENT1_SPEECH_PART_B1.md attachments first. B1 covers
evaluation reliability and paired comparisons; B2 covers conversation replay.
B1 is integrated. B2 instructions and current source are now prepared in
AGENT1_SPEECH_PART_B2.md and Agent1/Speech/B2/. This is substantial
implementation work using the accepted explicit-model/provenance interfaces.

Implement a paired comparison runner and report for the exact same labelled
recordings on v2.5/v3.0. Separate clean/noisy/telephone variants and speaker/device
groups, missing pairs, cache hits, failures and unknown model identities. Denominators
must be explicit; never omit failed clips to inflate accuracy. Compare exact money,
employer and full operation/date extraction, clarification, unsafe unflagged errors
and clearly scoped latency. Do not average mock timing into live results. Provide
deterministic data fixtures and comparison math tests; no fabricated real metrics.

Add a deterministic multi-turn conversation replay harness against the real app
in isolated temporary databases using synthetic mocked speech. Exercise missing
fields, employer identity, plausibility, duplicate, final yes, No at each stage,
replacement utterances, stale batch replay, void confirmation, restart and expiry.
Assert zero financial writes until final yes, exact per-employer balances and
recording roles. Report transcript/parser/stage/ledger failures separately; isolated
utterance accuracy is not conversation success. Never feed model-generated prose
to workers or bypass the production confirmation path.

Validate every corpus/plan before live mode. Live comparisons require an explicit
approved attempt budget covering both models; partial runs preserve progress and
mark incomplete pairs. Include an offline-only/cache-only mode that cannot reach
the network. Export sanitized run metadata and a resume checkpoint; no secrets,
raw private recordings or public posting. Include a concise ten-recording human
collection guide with expected truth, consent, two phone labels and amount review.

Return focused modules, narrow diffs, meaningful tests marked UNRUN, exact offline
commands and an acceptance matrix. No live execution, deployment or frontend edits.
Finish files before response limits and checkpoint remaining work.
