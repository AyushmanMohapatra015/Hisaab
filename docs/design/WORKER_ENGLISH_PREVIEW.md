# English interface preview — 2026-10-30

P1 human-authorized bilingual addition to the isolated worker redesign at
http://127.0.0.1:5184/. Production /app/ is not replaced yet.

## Implementation

- Header language selector available on welcome and all worker screens.
- English default (updated at human request); selection remembered under hisaab-ui-language, independent of
  the profile token. Document lang changes; storage-write failures do not prevent
  in-memory selection. Names/original recordings remain unchanged.
- English dictionary typed against every Hindi UI key, including keypad,
  statements/errors, deletion and record-integrity controls. Existing displayed
  UI errors are mapped through fixed templates on language changes.
- English review uses server ops_preview, confirmation_stage and balance_snapshot.
  Work preview ops do not contain amount_inr: earned display uses the supplied
  days times rate. Payment display uses amount_inr. This is presentation only;
  no translated label, display calculation or language state authorizes a write.
- Identity, plausibility, duplicate and final confirmation have separate fixed
  English explanations. Generic warnings retain the original Hindi details.
- Fixed clarification equivalents; original Hindi response remains expandable.
  Unknown/unmapped replies explicitly say an English equivalent is unavailable,
  rather than inventing or silently machine-translating worker messages.
- Selected-entry removal has a fixed English explanation; current API does not
  supply its structured target fields in the turn, so original Hindi is retained.
  Full structured void read-back and exhaustive server message localization remain
  integration follow-ups; do not claim every possible response is translated.
- Notice explicitly says voice input/audio and downloaded statements remain Hindi.

No English STT/TTS model change, LLM translation, paid API call, data migration or
financial logic change. Language change preserves the current pending batch and
typed keypad draft, and cannot bypass either acknowledgement or final confirmation.

## Verification

TypeScript and Vite build pass. 21 browser assertions pass at 320/393/1440px for
identity/final confirmation, correct committed balance, switching without a write,
keypad value preservation, preference reload and no overflow. Initial narrow-screen
overflow exposed English header width; fixed wrapping and rerun passed.
Screenshot inspection exposed NaN for WORK amount because API omits amount_inr;
corrected to days times rate. Three focused summary assertions pass for no NaN,
500 work amount and 200 payment amount. Latest screenshot:
data/worker-interface-preview/screenshots/english-review-corrected.png.

Remaining: physical phone/screen reader, exhaustive clarification/void/warning
message metadata and full production regression suite before integration.
All exercised financial operations used synthetic mock profiles. Real speech was
not attempted. Files remain isolated under data/worker-interface-preview/.
