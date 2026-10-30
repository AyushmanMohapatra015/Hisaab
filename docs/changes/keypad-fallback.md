# Numeric keypad fallback

Completed directly by the coordinator after the external keypad responses were
interrupted. This includes backend Part A and the worker UI; no further keypad
agent continuation or frontend packet is needed.

## Worker behavior

A missing daily rate or payment/advance amount offers an optional keypad. It accepts
whole positive ASCII rupees, 1..999999999. Invalid text is shown unchanged and cannot
submit: no punctuation stripping, leading-zero removal or silent truncation. Cancel
clears the local draft. Submitted values pass through existing employer identity,
plausibility and duplicate acknowledgements, then full readback and final yes.
No keypad submission itself writes financial entries or creates an employer.

Typed evidence appears separately on ledger entries. Original playback stays real
audio; no fake utterance or synthesized recording is presented as typed evidence.
Mock mode includes a clearly labelled keypad example using a synthetic transcript
and beep. Worker copy comes from strings.hi.ts; spoken readbacks use existing
backend templates. All provider defaults remain mock/zero budget.

## Backend contract

Eligible NEEDS_CLARIFICATION replies include keypad:{field,revision}. POST
/api/clarification/keypad accepts JSON revision, field (rate/amount), value (digit
string), authenticated with the current bearer profile. Unknown/malformed fields
receive sanitized 422 without echoing amounts. Stale/expired/foreign/wrong-field
requests fail with 409. These error responses never authorize a write.

Revision issuance and typed acceptance are durable audit events bound to worker,
primary speech source, field, numeric value and ordered step. Submit consumes the
revision and creates typed evidence plus next state/proposal in one transaction.
Grounding replays actual audio and typed steps at prepare and every acknowledgement
and final confirm. Typed evidence is included in stage bindings. Legacy voice-only
clarification order is upgraded when first offering typed input. Coordinator fixed
mixed voice/keypad step indexing and malformed-container validation.

Additive keypad_inputs and entry_keypad_inputs tables preserve the original
financial hash canonicalization. SHA256 binds record consistency; it is not
cryptographic authentication against a database compromise. Lifecycle handles
replacement, rejection, expiry, final commit, export, restart and profile deletion.
Rollback leaves the original revision usable and no partial typed acceptance.

## UI request lifecycle

Digit drafts are component-local and tied to profile/revision. Session change,
new turn and navigation clear them. Keypad requests use a separate abort controller
linked to the session; stale results/errors/finally cannot modify newer state.
A synchronous operation ref prevents double submits. Navigation controls are held
while a keypad response is pending so an accepted proposal is not silently hidden.
API responses remain no-store and private media/API paths stay outside PWA caches.

## Verification and limits

Focused backend tests cover strict types, exact saved money, mixed input ordering,
midnight source date, identity/G3/G6, No/expiry/replay/tampering, atomic rollback,
restart/export/purge/isolation and old-database hash preservation. Browser checks
use the real backend for typed values and confirmations; HTTP interception only
replaces the sample upload with a synthetic missing-field recording. Separate race
tests exercise double-submit and a late old-session error. Phone screenshot was
inspected; no horizontal overflow. Native Hindi review and physical Android are
still pending. Speech recognition/pronunciation quality is not measured here.

Reproduce browser checks from PowerShell at repo root:

```powershell
npm --prefix frontend run build
$env:HISAAB_E2E_PORT='8023'
$env:HISAAB_E2E_DATA_DIR='./data/e2e-keypad-new'
$env:MOCK_MANIFEST='D:/Gnani.ai_Project/backend/tests/fixtures/stt.json'
Push-Location frontend
npx playwright test e2e/keypad.spec.ts e2e/session-safety.spec.ts e2e/hisaab.spec.ts e2e/statement.spec.ts --reporter=line
Pop-Location
```

Use a fresh data directory/port for a new independent run. Final verification: 657 backend tests passed, 5 skipped; 40 desktop/phone browser
checks passed; production build, Ruff and whitespace checks passed. Counts are
also recorded in STATUS.md; generated artifacts stay under ignored data/
and frontend/test-results/. No live calls or public deployment occurred.
