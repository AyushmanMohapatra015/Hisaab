# Employer resolution and separate consent — 2026-10-28

P0.4/P0.5/P0.6/P0.7: accepted coordinator integration of external Agent 1 Round 2
Part 1. The response supplied useful resolver/stage proposals; the coordinator
corrected the defects recorded in `docs/agents/AGENT1_ROUND2_PART1_TRIAGE.md`.
This report describes the actual source, not the original proposed signatures.

## Employer matching

`nlu/employers.py` extracts complete token-bounded names and resolves only the
current worker's candidates. Exact names precede unique honorific aliases, so
saved `राम` and `राम जी` remain distinct. Multiword names are retained. Unknown
explicit names never fall back to the sole known employer. Missing names can
use that fallback for additions; balance queries require an existing exact or
unique alias match and never create employers.

Unique full-string fuzzy scores of at least 90 select an existing employer;
75 through less than 90 ask about the candidate; below 75 ask about adding the
new name. Ties remain ambiguous. These thresholds implement the brief; they
are not measured speech/name accuracy. Small token-bound cue aliases are
supported. English/Roman Hindi number phrases remain unsupported and cannot be
accepted as employer-only answers. Name extraction remains a conservative
supported grammar, not arbitrary Hindi understanding.

## Accepted stage contract

1. Collect every missing field, one at a time, preserving statement and numeric
   clarification recordings and the original IST date context.
2. `Ledger.prepare` validates financial values and transcript replay. It
   canonicalizes employer names and returns a fresh batch in `IDENTITY` for a
   new/uncertain employer, or `FINAL` for a resolved existing employer.
3. `Ledger.confirm` on an identity yes atomically records acceptance and replaces
   the pending proposal with a fresh `FINAL` batch. It creates no employers or
   financial entries. The old batch cannot be replayed.
4. The full G5 read-back and a separate final yes precede every addition. No at
   either question discards the proposal. Existing VOID confirmation is separate.

Public state remains `AWAITING_CONFIRM` and `/api/confirm` keeps the existing
batch ID/yes/no body. The optional `confirmation_stage` response labels the
question; the current frontend handles successive questions without new code.
`main.proposal_reply` renders only deterministic templates from canonical pending
operations. The former inline numeric warning remains until Part 2 replaces it
with real staged financial questions.

## Authority, provenance and compatibility

Pending `identity_decision` contains status, employer ID/name and spoken name.
After identity yes, `identity_ack_id` identifies a worker-owned
`IDENTITY_ACKNOWLEDGED` audit row. Its exact JSON binding includes worker,
identity batch, final batch, ordered operations, sources, decision and input mode.
Final confirmation rederives transcript-backed resolution/ownership and checks
that exact server record. A supplied acceptance dictionary alone is insufficient.
This metadata remains outside the financial hash chain; it is not protection
against an administrator rewriting the database.

Spoken employer acceptance adds `IDENTITY_CONFIRMATION`; it is validated for
owner/hash/order/positive transcript but excluded from numeric replay. Final
spoken save consent remains `CONFIRMATION`. Numeric clarifications must precede
identity acknowledgement. Upload IDs remain distinct even for identical audio.
Retention, export, rejection and purge handle these sources through existing
metadata paths. Financial entry fields, historical hashes and schema are intact.

Old additions without an explicit accepted stage fail closed and must be
repeated; No can dismiss them. Source-free internal seed operations retain their
separate strictly validated FINAL path. New speech proposals have no fixture
or first-employer identity exemption. Current single-process profile locks,
profile deletion checks and generated speech retention are preserved.

Part 2 must extend the accepted stage handler and source-role validator, not
reuse the original response's `acknowledge_identity` API. Its extra batch
rotations must preserve authoritative identity acceptance through a validated
stage chain or equivalent exact binding; the current binding includes final
batch/sources, so blindly carrying it to a different batch fails validation.

## Verification and limits

- **369 backend tests pass**, five real symlink tests skipped by this host's
  Windows permissions. This includes 61 new pure resolver, ledger and API cases
  beyond the previous 308-test baseline.
- **Five browser checks pass**: desktop and Pixel 5-sized actual-backend worker
  flows plus desktop/393px/320px worker confirmation captures. The 393px final
  read-back image was inspected. No physical-phone claim is made.
- Ruff passes. The existing Starlette TestClient deprecation warning remains.
- Implementation agents contributed separate NLU, ledger and regression changes.
  The coordinator reviewed and integrated them. The final independent-review
  attempt hit a usage limit and returned no completed review; it is not claimed
  as successful review evidence.
- No live provider calls or credits were used. G3 plausibility/overpayment and
  G6 duplicates remain Part 2 work; employer matching does not establish G0
  speech accuracy. Previews need a restart to use this source.
