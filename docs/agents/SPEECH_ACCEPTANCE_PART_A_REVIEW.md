# Speech Acceptance A review — 2026-10-30

Source: Responses_Agent1/SPEECH_ACCEPTANCE_PART_A_RESPONSE.txt (72882 bytes).
Disposition: useful implementation proposal, NOT integrated or executable as-is.
Two complete Python fenced blocks and a documentation diff are present. Static
ast.parse of original script fails; test block parses. Neither block executed.
Agent's assertion that all 24 source files were digest-verified is unsupported:
our packet inventory contained 26 files and the web agent cannot claim local checks.

## Required corrections before integration

1. Blocker: execute_check contains `live_root_ base = root / LIVE_CHECK_SUBDIR`.
   This is a SyntaxError (script block line 538). Preserve original proposal and
   correct only in a reviewed candidate, then run real offline checks locally.
2. validate_base_url accepts any HTTPS hostname. A local setting could send the
   API key to an arbitrary origin. Restrict live credentials to documented
   https://api.vachana.ai with no custom port, path, query or credentials. Validate
   injected clients too or clearly constrain injection to fake test transports.
3. WAV diagnostics treat ANY declared data length above available bytes like a
   legitimate sentinel. Distinguish known sentinel markers from ordinary truncated
   data. Do not label truncation as valid PCM compatibility evidence. Also handle
   duplicate fmt/data chunks and unparsed trailing bytes without false validity.
4. Require the live total cap explicitly; do not silently inherit a nonzero env
   cap. Keep cumulative attempt count separate from per-run allowance, including
   exhausted budgets and concurrent reservations. New attempts remain human gated.
5. Filesystem checks must walk lexical ancestors before resolution, not only the
   resolved path: internal symlink ancestors can otherwise be missed. Revalidate
   shared TTS cache files, not just the cache directory. Ensure collisions cannot
   overwrite prior reports/originals on repeated or concurrent run IDs.
6. live_cfg.validate_config(), budget/client creation and filesystem setup can
   raise outside the sanitized exception boundary. Correct lifecycle cleanup and
   preserve a sanitized failure report when possible. Include cancellation and
   I/O failures; do not emit an unhandled traceback containing settings values.
7. Offline mode currently creates data/ before root safety checks. Avoid directory
   creation until explicit output/live work requires it. Confirm zero budget/client
   construction on invalid/offline paths with real fake-transport tests.
8. Documentation examples use a reference file path not present in the actual
   collected corpus. Document the reference schema and create synthetic examples;
   never imply those commands are immediately runnable against human evidence.

## Useful parts to retain

Deterministic named specimens, reuse of production clients and persistent budgets,
honest binary TTS identity, separate human evidence, bounded remux cleanup and
offline default are appropriate. Review for unnecessary size before integrating:
the proposed CLI alone is over 1000 lines for a bounded diagnostic task.

Next: coordinator builds a corrected candidate and verifies it offline. Do not send
Part B until Part A is integrated and its exact source snapshot can be refreshed.
No provider calls, app changes or further costs occurred during this review.


## Resolved integration disposition

Coordinator corrected and integrated scripts/check_live_speech.py and the expanded
backend/tests/test_check_live_speech.py. Review items above are historical findings
against the original response. Current behavior and limits are documented in
docs/changes/speech-acceptance-part-a.md. Focused suite 27 passed / 1 Windows skip;
full backend 696 passed / 6 Windows skips. Ruff, formatting, offline CLI plans,
saved WAV inspection and whitespace checks pass. No paid calls. Part B stays queued
until a refreshed snapshot is prepared. Raw Agent 1 response remains unchanged.
