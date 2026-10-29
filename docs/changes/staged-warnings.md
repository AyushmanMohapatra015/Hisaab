# Staged financial warnings — 2026-10-29

Integrated the corrected external Agent 1 proposal with coordinator adaptations
and additional regressions. Current sequence is employer identity when needed,
plausibility when needed, duplicate warning when needed, then a separate final
full-entry readback. Each acknowledgement rotates the batch ID. No intermediate
acknowledgement creates an employer or financial entry. No rejects the proposal.

Plausibility includes configurable rate/day/receipt thresholds and aggregate
PAYMENT plus ADVANCE against each employer's opening balance plus rounded batch
earnings. Zero and negative balances are preserved. Duplicates compare active
history within the inclusive configured time window and repeated batch rows.
Internal source-free seed operations retain their existing path; there is no
public arbitrary-operation endpoint. Application startup passes validated
Settings policy to the ledger.

Acknowledgements are stored in worker-scoped authoritative audit rows binding
operations, numeric sources, exact preceding/added sources, method, policy,
reasons, consumed ID and next ID/stage. Final confirmation checks the chain and
exact source tail. Spoken acknowledgements must be positive owned recordings in
chronological order. Additional acknowledgement roles remain excluded from
numeric replay. Entry/hash schema is unchanged; secondary provenance and audit
metadata remain outside the original financial integrity chain.

Policy or risk changes fail closed and require repetition. A duplicate already
acknowledged can age entirely out of its window before final confirmation; its
recorded acknowledgement remains valid. Expiry still applies to each pending
stage. Old pending proposals lacking the new policy envelope cannot be confirmed;
No/repetition remains available. A restart preserves new pending acknowledgements.

The external diff omitted one old-context line; integration restored the exact
context without deleting the identity-stage validation. Existing repeat-work,
large-total and legacy-migration tests now explicitly acknowledge warnings and
retain their original financial assertions.

Verification: 516 backend tests pass, five Windows symlink cases skipped. Four
actual-backend browser checks pass across desktop and Pixel 5 emulation: existing
worker ledger/void/export/delete and the new duplicate acknowledgement followed
by a separate final yes. Seven coordinator stage regressions cover No at each
stage, restart/old-ID replay, expiry and nonpositive spoken acknowledgement.
This is not physical-phone testing or live speech evaluation. No live calls or
provider credit measurement occurred. Existing TestClient warning remains.
