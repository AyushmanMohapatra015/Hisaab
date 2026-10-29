# Part 2 response intake — 2026-10-28

**2026-10-29 update:** the corrected follow-up has been integrated with
coordinator fixes and verified. This document describes the initial rejected
proposal. Current acceptance evidence: `docs/changes/staged-warnings.md`.

Reviewed `Responses_Agent1/ROUND2_PART2_RESPONSE.txt` against current source.
Status: **useful implementation proposal; not applied or accepted**. Returned
code/tests remain UNRUN. No application code or financial records changed in
this review. A coordinator reviewed stage logic; one read-only helper reviewed
policy calculations. No broader agent fan-out was used.

The response used the older 49-file snapshot, before the persisted recording
retry limit. Preserve current retry configuration, column/migration and endpoint
reservation as well as the Part 1/privacy changes when making narrow adapters.

Useful work includes aggregate receipts, zero/negative balances, rounded WORK
totals, inclusive duplicate windows, active-history lookup, staged consent and
an authoritative audit chain. This is substantially more useful than a generic
review, but the following corrections are required:

1. **Source binding is incomplete.** `_verify_stage_chain` checks that each audit
   `stage_sources` list is a prefix of final sources and that source-role sets
   are a subset of acknowledged-stage roles. After a button acknowledgement,
   an extra owned positive clip can be appended with that stage's role without
   appearing in its authoritative audit record. Grounding accepts positive stage
   clips, and the prefix/subset checks do not reject it. Require an exact audited
   source extension at each transition and exact coverage at the chain tail.
   Bind confirmation method and exact source ID/hash where spoken. This is a
   provenance defect identified by code inspection, not a demonstrated numeric
   write bypass or a completed runtime exploit test.
2. **Settings boolean coercion.** Response lines 439–444 use ordinary Pydantic
   numeric settings; `True` can become 1 before strict GatePolicy validation.
   Reject booleans before coercion while allowing valid numeric environment
   strings. Test actual Settings inputs, not only the pure dataclass.
3. **Multi-employer policy contract.** Response lines 344–350 and 372–379 reuse
   a single employer ID for all grouped operations. An alpha balance can hide a
   beta overpayment; history can be matched using the wrong employer. Current
   speech batches are single-employer, so immediate exposure is limited. Either
   enforce that precondition explicitly or provide an exact per-employer mapping;
   do not silently accept broader inputs. Test resolved-ID and mixed-name cases.
4. **Incomplete regression package.** Required tests for forged/cross-worker
   bindings, restart/expiry, changed policy, duplicate aging, role cleanup and
   rejection at every stage are absent. Existing repeat-work happy paths also
   need intentional extra duplicate acknowledgements; changing only one large-
   amount test is insufficient. Preserve original test assertions and add the
   appropriate current stage yes, rather than bypassing gates for fixtures.

Do not label G3/G6 implemented or refresh statement packets as accepted safety
source yet. A complete follow-up package is requested in
`AGENT1_ROUND2_PART2_FOLLOWUP.md`. The helper executed no tests; no live provider
calls, latency or accuracy measurements were made.
