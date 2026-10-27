# G1: transcript-grounded financial proposals

P0 safety work, 2026-10-27.

Speech-backed additions are reconstructed from stored, worker-owned STT
transcripts inside both preparation and final-confirmation transactions. The
guard checks ordered kind, date, days, rate and received amounts against this
reconstruction before employers/entries can be inserted. It ignores `parse_json`
and caller-supplied proof/verified dictionaries.

## Replay contract

- Source IDs and hashes must match the worker's stored utterances. Accepted
  STATEMENT/CLARIFICATION sources must follow upload insertion order. Each
  clarification fills exactly the next missing field; missing, extra, flagged,
  unsupported or incomplete transcript chains fail closed.
- The date anchor is the first source's creation time converted to IST. Supported
  relative-date/weekday rules and the default date derive from that anchor, so
  crossing midnight during STT, retry or confirmation does not shift an entry's date. The
  existing current-date/31-day backfill validation still applies separately.
- `आज` plus a recognized work cue supplies the existing one-day default when
  no explicit duration overrides it. Work totals derive from validated days and
  rates using the existing integer half-up rounding; a derived total need not be
  spoken separately. Multiple explicit durations are flagged even with `आज`.
- Reconstruct only employers that existed by the first source's timestamp. This
  preserves the original sole-employer fallback and avoids shifting subsequent
  missing-field questions when another employer is created later.
- Final voice yes is excluded from numeric replay and attached afterward as
  CONFIRMATION. Future identity/plausibility/duplicate acknowledgement sources
  need their own validated contract; they must not become numeric clarifications.
- Audio-file existence is unnecessary: retention preserves transcripts and
  hashes. A missing or unsupported transcript cannot back a new speech write.

The lexer also rejects malformed digit fragments and known unsupported English/
Roman-Hindi numerals, signs and approximations instead of dropping them and
recovering a nearby multiplier. For example, `5O0 सौ`, `1e3 सौ`, `five सौ` and
`माइनस पाँच सौ` cannot silently become a positive 100/500-rupee proposal. This is
a conservative vocabulary guard, not complete English/Hinglish-number support.

## Compatibility and handled failures

New pending additions store `input_mode=speech|internal`. Missing/mismatched mode
metadata fails final confirmation. Older pending additions should be repeated
or rejected after upgrading; their history is untouched. The marker catches
missing evidence metadata but is not a signature against a database administrator
rewriting an entire proposal and its sources.

Trusted internal seed/tests may still prepare strictly validated operations
without audio sources. No public endpoint accepts such raw operation JSON.
Employer identity is a separate check; matching numbers does not establish that
a fuzzy employer match is correct. Full database compromise, speech-recognition
accuracy and unsupported language semantics are outside G1's guarantees.

Invalid preparation discards the proposal and rejects its uncommitted sources.
A failed voice confirmation returns the existing repeat template and clears its
pending state instead of HTTP 500. Button confirmation returns 409 and remains
explicitly dismissible with No. VOID continues to use authoritative existing
entry fields and its separate confirmation. No entry schema/hash change occurs.

## Verification

New tests were written first: 28 failed and 3 passed before implementation.
The final suite contains 40 new G1 cases covering invented/swapped numbers,
operation/date changes, misleading parse/proof metadata, missing/changed
transcripts, clarification replay, source order, IST/midnight, retained metadata,
rounding, malformed numerals, repeated days and voice/button failure handling.
Review separately reproduced and fixed delayed-STT and next-day retry date shifts.
Older synthetic source fixtures now contain their actual supporting transcripts;
the retention fixture uses its original recording date rather than today's date.

Actual final test/lint/browser results are recorded in `docs/STATUS.md`. No live
provider calls or real speech/user-impact measurements were made.

## External Agent 1

The next substantial assignment is split into employer identity/conversation
resolution and staged plausibility/duplicate safeguards. Instructions live in
`docs/agents/AGENT1_ROUND2_PART1.md` and `AGENT1_ROUND2_PART2.md`. Run
`scripts/prepare_agent1_round2.py` to generate one-file upload snapshots under
ignored `Agent1/Round2`. Send Part 1 first. Refresh Part 2 against accepted Part 1
using `--part2-ready` only after integration and verification.
