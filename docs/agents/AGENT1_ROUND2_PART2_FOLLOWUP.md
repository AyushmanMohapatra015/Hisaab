# Agent 1 Part 2 correction request

Return a complete corrected Part 2 implementation and complete proposed tests
against the actual attached current source. Your previous response is attached
as **unaccepted proposal**, not applied code. You are still a web AI with no
repo/command access: all tests/commands are **UNRUN**. No execution or coverage
claims. Root AGENTS and the original Part 2 requirements still apply.

Preserve your useful G3/G6 calculations and staged consent architecture. Fix
every blocker in the attached `AGENT1_ROUND2_PART2_TRIAGE.md`:

1. Bind each transition to an exact source prefix plus its exact authorized
   extension. Record button versus voice and the precise spoken source ID/hash.
   At final confirmation all acknowledgement clips must be covered exactly once
   by their own authoritative records. A prefix/subset-role check alone is not
   enough. Add a failing-case test that button-acknowledges identity, appends an
   unrelated owned positive clip as IDENTITY_CONFIRMATION, then attempts final
   confirmation. It must fail without entries, employers or final-save audit.
   Repeat the coverage test for plausibility and duplicate acknowledgements.
2. Reject boolean Settings inputs before Pydantic numeric coercion. Preserve
   valid environment-variable strings, finite/half-day checks and ordered bounds.
3. Fix the resolved-employer policy interface. A single supplied employer ID
   must not supply every operation's opening balance/history. Prefer explicitly
   rejecting mixed employers for that interface, consistent with current speech
   batches, unless a complete per-employer mapping is demonstrably simpler.
   Keep internal source-free multi-employer seeds supported through an explicit
   correct path; never silently offset different employers.
4. Return the missing adversarial tests: stale/forged/missing/changed audit
   bindings and policy; cross-worker IDs/sources; changed balances/history after
   an acknowledgement; duplicate window aging to zero; restart and expiry;
   malformed pending state; every stage's No and voice/button parity; new role
   retention/export/purge. Use independent expected counts and hash heads.
5. Supply exact, complete updates to existing tests that repeat a financial
   entry inside ten minutes. They must acknowledge the duplicate question before
   final save. Never add fixture-specific production exemptions or remove the
   old safety assertions to make tests pass.
6. Work from the refreshed source with `UTTERANCE_RETRY_LIMIT` and persistent
   retry reservation. Preserve the column, migration, config, last-retry metadata,
   profile locks and retention. Your previous 49-file snapshot predates this.

Return complete gates module/tests and exact narrow valid integration diffs.
Do not return full main.py/service.py replacements, placeholders or diffs that
assume your previous proposal is already installed. Include all imports, config
example additions and deterministic Hindi templates. Retain strict FINAL-only
financial writes and separate full G5 read-back after every safety question.

Return in order: refreshed snapshot acknowledgement; corrected binding and
policy contracts; complete code/diffs; complete tests UNRUN; concise coordinator
integration checklist. Explain any deliberate deviation from the original task.
