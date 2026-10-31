# External pre-acceptance UI review — 2026-10-30

Reviewed the human-supplied external agent assessment against current source.
The agent saw only three Home screenshots; its unobserved-screen cautions are
valid. Some icon findings predate the latest action-icon pass. No backend safety
defect or unconfirmed financial write was established by the screenshots.

## Finding disposition

| Finding | Decision and implemented result |
| --- | --- |
| H1 scope | Applied. FINAL alone names the 1/N-entry scope and its save button. IDENTITY/PLAUSIBILITY/DUPLICATE explicitly state that they acknowledge only; their existing gates remain. Numbered entry headers expose kinds and amounts in both languages. No predicted closing balance invented. |
| H2 hierarchy | Applied. Amounts are 23px semibold; employer names prominent; supporting prose is smaller. Replaced-draft notice has its own treatment. Final English instruction is concise. Hindi retains the authoritative generated text plus structured fields. |
| H3 unsaved colour | Applied. Pending reviews are neutral paper with terracotta attention; green save action and true COMMITTED heading remain. Existing payment-category icons retain their semantic colour. |
| H4 practice clarity | Applied. Practice notice has a separate prominent line. Practice balance cards are explicitly labelled; language information is separate near the header, not merged into the tiny practice line. |
| H5 vocabulary | Applied to operation previews: Work done, Payment received and Advance received. Earned/Received remain aggregate quantity captions, distinct from entry kinds; receipt direction is explicit. Hindi uses fixed matching labels. |
| H6 dates | Applied. Review and ledger dates use locale-aware readable dates, UTC formatting of date-only values, and unchanged stored ISO values. Review time elements preserve exact datetime metadata. Invalid values are not silently normalized. |
| H7 action proximity | Adapted. Wider 16px action gap, scope-specific final label, same DOM review block, and pending-request text. No sticky footer: it could cover rows or make confirmation available before reading. Short-screen/real-user comprehension remains a human gate. |
| H8 audio naming | Applied. Disclosure says generated Hindi read-back text; replay says generated read-back and has a visible boundary. Original user recording remains a separately labelled ledger action. |
| H9 language discovery | Applied. Default English option visibly includes हिन्दी; compact screens arrange header controls on a deliberate separate row. |
| H10 readability | Applied to critical review labels, dates, playback, practice notes, employer metadata and footer help. Disclosures/actions retain 44px+ target heights. Selected contrast measurements below; this is not full accessibility certification. |
| H11 employer row | Applied. Bare employer count removed; directional cue changed from external-link arrow to chevron. Whole row remains a button with inset keyboard focus. |
| H12 copy/headings | Partly applied. Home eyebrow removed, main heading capped at 32px. Retained employer helper and truthful practice limitations for new users; no blanket copy removal. |
| H13 icon set | Already largely resolved by action-icon pass. Kept native disclosure semantics and familiar text confirmation symbols rather than adding a library or replacing working browser controls for decoration. |
| H14 rules/spacing | Applied to review entries: a single divider and no stacked dl borders; labels and fields align consistently. Removed negative amount tracking and prevented Latin heading tracking on Hindi. Balance composition retains intentionally different headline/stat levels. |
| H15 examples | Applied. Practice controls are a flat list and disabled during AWAITING_CONFIRM, with a visible reason. Static mic mark remains non-interactive. Live speech draft replacement behavior and backend provenance remain unchanged. |

Recently saved/Recent activity remains proposal-only. No filler or new model,
language, service, dependency or bottom-space feature was added.

## Answers to the reviewer's questions

1. Final confirmation saves the pending batch in one transaction, not one entry
   at a time (`Ledger.confirm` uses `self.transaction()`). Earlier acknowledgements
   advance stages without writing the wage batch. Existing actual-flow regressions
   still exercise this behavior; no backend code changed in this integration.
2. The current local mock launcher uses a different data directory/database from
   the earlier capped live laptop session. Do not generalize this into automatic
   profile separation on arbitrary deployments: switching GNANI_MOCK against the
   same database does not itself partition existing data.
3. “Original Hindi response” was the server's generated reply text, not the user's
   recording. The renamed disclosure and playback labels now state that clearly.
4. Negative balances retain the complete signed rupee amount. Voided originals
   and appended removal records remain in the ledger. No financial precision or
   append-only behavior changed.
5. External screenshot density is unknown. Current stylesheet values and actual
   local browser layouts were inspected instead of inferring physical pixels.

## Verification

- Production TypeScript/Vite/PWA build passes.
- 76 distinct desktop/phone browser cases passed in one run, including new 1/2/3
  entry English/Hindi scope checks, blocked pending-example replacement, existing
  identity/final/duplicate gates, keypad, void, microphone, session and export tests.
- After final prose/heading/secondary-text refinements, 16 relevant cases passed
  again (repeated cases, not additional distinct cases).
- Synthetic final-review screenshots inspected in ignored `data/ui-review/`;
  English/Hindi layouts checked at 320/390/768/1440px without horizontal overflow.
- Calculated selected stylesheet colour pairs: secondary text/paper 5.57:1,
  terracotta/paper 5.71:1, white/save green 7.73:1, practice label/charcoal 8.47:1.
  These measurements do not audit every rendered state, opacity or overlay.
- No provider calls, secrets, backend edits, commits or deployment. Existing
  Windows cancelled-connection diagnostics appeared without test failures.

Still pending: physical phones, actual browser 200% zoom and screen-reader review,
3–5 consenting users' comprehension, broader speech accuracy and native PDF runtime.
Screenshots and passing emulation do not close those acceptance gates.
