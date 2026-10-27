# Strict ledger boundary — 2026-10-27

P0.6/P0.7 safety task completed against the existing backend; no external Agent 1
full-file replacement was applied and Agent 2's frontend worktree was not modified.

## Resulting behaviour

`ledger/validation.py` produces immutable validated operations. Preparation checks
the complete proposed batch before replacing any pending state. Confirmation
revalidates the stored operations inside the SQLite write transaction before
creating employers or entries.

Rejected values include booleans/numeric strings, fractional rupee amounts/rates,
non-positive money, unsupported/non-finite day counts, unknown/extra/missing fields,
invalid employer types, non-canonical dates, future dates, dates older than 31 days,
and individual values/derived amounts beyond SQLite's signed 64-bit integer range.
Day values that lose precision when serialized as the existing floating-point day
field are rejected. Half-day calculations use integer half-day units and half-up
rupee rounding; no arbitrary rate ceiling or 31-day duration ceiling was added.
Unusually large but structurally valid proposals still need the separate G3 gate.

The reference date is the current clock converted to Asia/Kolkata at each validation
boundary. A proposal at the oldest backfill date can become invalid across midnight
even within its five-minute expiry; confirmation fails without writes and explicit
rejection can still dismiss it. Existing date-sensitive unit fixtures now freeze
their clock rather than silently aging out as the calendar advances.

Referenced utterances must belong to the worker and match the supplied original
audio hash at both preparation and final confirmation. Source metadata cannot be
silently omitted from an accepted pending payload. This is source ownership and
consistency, not complete semantic number grounding or multi-turn provenance.

Confirmation requires an actual boolean. ADD state cannot become undo merely by
injecting a target key. Undo resolves the target from active worker-owned entries,
using original employer/date fields rather than trusting mutable snapshot fields.
Historical entries outside the new-entry backfill window remain voidable.

The canonical entry fields and hash function are unchanged; old rows are not
rewritten and no database migration is required.

## API and speech behaviour

An invalid newly parsed proposal returns NEEDS_CLARIFICATION without a confirmable
batch. An invalid persisted proposal fails confirmation with 409 and no partial
ledger/employer writes. It can be explicitly rejected.

A successful commit remains COMMITTED if the resulting totals exceed the current
Hindi number-to-words range: a template asks the worker to read the on-screen
totals, and the numeric balance snapshot is returned. Speech-cache filesystem
errors likewise retain truthful save status with text and audio_unavailable.
This avoids reporting a failed save after entries have already been committed.

## Verification

- 185 offline backend tests pass, including malformed operations at both boundaries,
  tampered stored batches, source isolation, undo metadata, immutable historical
  hashes, IST midnight, half-day rounding and post-save speech failures.
- Desktop and phone browser flows, production build, mock smoke and Ruff pass.
- Existing recording retention and expired-audio retry tests remain passing.
- Independent read-only review identified the day-serialization and post-save
  summary hazards; both were addressed with regression coverage.

No live Gnani calls, physical-device measurements or public deployments were made.
The existing Docker preview needs a rebuild to load this source change:
`docker compose up -d --build`.

## Remaining boundaries

This validator does not establish that every semantically valid number was spoken,
bind all valid proposal changes to previously heard consent, implement separate
plausibility/duplicate stages, or fix query clarification/multi-recording provenance.
Those remain separate tasks. Integer storage capacity is not a promise that every
such magnitude has suitable speech rendering or frontend precision. Large values
need complete product limits and gate policy before production use.

Agent 1's current external follow-up snapshot predates this implementation; review
its returned patches against current code instead of reapplying Package A blindly.
