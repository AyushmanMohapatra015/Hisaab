# Agent 1 response triage — 2026-10-26

Reviewed `Responses_Agent1/Response1_Agent1.txt` against the current baseline
`f041dde`. Independent read-only review parsed proposed Python blocks with AST
without executing them. This is a triage of suggestions, not applied code.

Do not apply the full-file replacements as a batch.

1. **Supplied tests do not parse:** response line 2563 has a space in
   `test_concurrent_confirm_ across_two_ledger_instances...`. Eight proposed
   implementation blocks parse; the ninth, test block fails syntax parsing.
2. **Retention regression:** its `main.py` replacement omits the newer startup/
   hourly recording sweep and `audio_expired` retry guard. These working features
   must survive any integration.
3. **Overpayment gap:** proposed `check_overpayment` around lines 1406–1432
   requires `available > 0`, missing payment with zero available earnings or
   an already negative balance. Specify advance policy and test boundary cases.
4. **Evidence/gates still trusted:** storing evidence and acknowledgement fields
   does not prove grounding, bind them to an exact payload, or re-evaluate gates
   transactionally against changes to the ledger.
5. **Query state remains pending:** proposed balance clarification answers without
   clearing its internal state. Test the following unrelated turn as well.
6. **Provenance test can falsely pass:** it deliberately makes response IDs equal,
   then queries those equal IDs, failing to independently assert both distinct
   recording rows and durable evidence links.
7. **Test-policy issues:** some tests conflate duration with backfill age, mix
   fixed October dates with unfrozen runtime validation, and exempt a first new
   employer to preserve old tests. Clarify policy rather than encoding exceptions
   purely to keep tests green. The response's assertion of 50 listed files also
   conflicts with the actual 58-file packet; completeness is not established by
   that assertion.

The range/negated-payment findings are useful but were already conservatively
fixed after the external snapshot was created. Further clause-level negation,
grounding and employer/state work remains.

Safe integration order: strict ledger validation with frozen clocks; query and
retry-metadata state fixes; durable provenance with additive migration; employer
resolution and staged confirmations; exact payload/ledger-version binding and
overpayment/duplicate revalidation; independent race/property tests. Preserve
the current 91-test baseline and review every proposed change against current
source. No backend replacement from the response has been applied in this turn.
