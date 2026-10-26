# Read-only review for Agent 1 handoff — 2026-10-26

No application code was changed during this handoff review. These are actionable starting points, not an exhaustive audit or a claim of live speech performance.

| Finding | Evidence/trigger | Required result |
|---|---|---|
| Range discarded during clarification | Coordinator and review agent reproduced `fill_field(parse("आज शर्मा जी के यहाँ काम किया"), "rate", "दो-तीन सौ")`: rate 100, no flags/missing fields | Ambiguous range must ask again, with no confirmable incorrect amount |
| Negated payment becomes positive | Review agent reproduced `parse("आज शर्मा जी से पाँच सौ नहीं मिले")`: positive PAYMENT 500, no flag | Do not infer money was received from a denial of receipt |
| Missing-employer balance query loses intent | Current query handler asks for employer but does not persist a corresponding query clarification | Employer-only reply completes the balance query and never creates an entry |
| Clarified entry loses original source link | Pending clarification retains parse fields but current prepare path uses final utterance ID/hash | All contributing statement/clarification sources remain auditable |
| Loose persistence validation | Current confirmation path consumes dictionaries, casts rates through `int()` and does not comprehensively validate dates/day increments | Invalid or injected stored operations fail atomically at the ledger boundary |

Independent review agreed that Agent 1's cohesive scope should include NLU, typed evidence, gates, persisted conversation and ledger-boundary invariants. It highlighted one future interface hazard: a yes used to acknowledge a safety warning must not be replayable as final-save consent. Rotate/invalidate stage tokens while preserving the public response/body contract, and test repeated clicks and races.

Full remediation requirements and acceptance tests are in `AGENT1_PACKET.md`. The coordinator will review Agent 1's implementation rather than treating completion messages or increased test counts as sufficient proof.
