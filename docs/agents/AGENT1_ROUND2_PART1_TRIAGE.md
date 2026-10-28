# Round 2 Part 1 intake — 2026-10-28

Received `Responses_Agent1/ROUND2_PART1_RESPONSE.txt`. Its source snapshot is the
original 37-file upload based on `c342f28` plus the then-uncommitted G1 code. It
predates the coordinator's generated speech retention and profile-lock work.

**Update: corrected Part 1 is now integrated and verified.** The notes below
record the original intake defects. See `docs/changes/employer-resolution.md`
for actual accepted interfaces, coordinator fixes and test results. The original
response must not replace that newer implementation.

The response supplies a substantial employer resolver, stage adapters, provenance
changes and proposed tests. These are useful implementation proposals, not an
accepted baseline. No returned code has been applied or tests executed during
this intake. The response accurately labels execution UNRUN.

Initial review identifies integration blockers:

1. In proposed `_validate_grounding`, `all_recordings` contains `(role, row)`
   tuples, but the ordering comparison indexes the prior tuple with
   `["source_order"]`. Multiple recordings raise TypeError rather than reaching
   the intended validation. This breaks common clarification/voice-ack paths.
2. Proposed `_validate_employer_resolution` explicitly exempts first-employer
   speech proposals from identity acknowledgement to preserve old unit tests.
   Remove that exception and update tests to exercise the added consent stage.
3. Button acknowledgement validation inspects fields in the supplied dictionary
   without verifying an authoritative accepted-stage record. An audit event is
   written but is not consulted by that validation. Persist/consume an exact
   binding and rotate state atomically so a repeated identity yes cannot advance
   the same stage twice.
4. The identity digest includes all numeric sources. Identity can be asked before
   remaining numeric fields; later clarifications change that digest. Resolve
   the consent scope and digest lifecycle before building financial stages on it.
5. The proposed final-write guard rejects only `IDENTITY`. Before Part 2 adds
   other question stages, additions must require an explicit `FINAL` stage and
   fail closed for unknown stages, retaining the separate VOID path. The
   numeric-source-only digest also cannot serve as the financial risk binding.

This is an initial contract review, not an exhaustive defect review or a judgment
that the resolver is unusable. Review and test the full proposal during
implementation. In particular, preserve G1, strict monetary validation,
historical hashes, recording ownership and the coordinator's lifecycle updates.

Part 2's assignment has been updated with this checkpoint and the proposed
interfaces. The generator now includes lifecycle source/tests and, when present,
the accepted employer module/tests; `--part2-ready` rejects missing Part 1 files.
File presence alone does not certify acceptance: coordinator review and passing
tests are still required. Original generated uploads remain unchanged so their
snapshot matches this response. Generate the final Part 2 upload after acceptance.
