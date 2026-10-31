# Worker interface coherence — 2026-10-30

P1 refinement of the actual `/app/` interface at the human's request. The landing
page is outside this change. Existing financial handlers and API contracts remain
in use; no provider calls, dependencies or paid services were added.

## Findings and design decisions

The previous worker screens accumulated features without a consistent hierarchy:
notices consumed the first part of the viewport, monthly export controls appeared
before entries, the assistant mixed examples with review, and Settings presented
three unrelated buttons. Random decorative glyphs also lacked a consistent style.

The revision keeps Hisaab's warm paper/charcoal/terracotta identity, with fewer
competing surfaces, consistent typography and deliberate grouping:

- A compact notice strip, single brand mark and aligned header controls.
- A more compact balance composition and clearly separated employer list.
- Ledger entries grouped into one chronological list before monthly exports.
  Work, payments and removal records have original outlined SVG icons. Original
  recording and removal actions retain visible labels and existing handlers.
- Recording/status, review, phrase help and practice examples follow the same
  order visually and in the DOM. Saved results have a completion heading rather
  than being labelled as an unconfirmed review. Idle mock mode hides the redundant
  microphone-ready footer; practice labels remain visible.
- Settings groups data, record-chain checks and deletion, with concise fixed
  Hindi/English help. Deletion retains the existing explicit second action.
- Long negative amounts use smaller type; large employer balances move below the
  name on narrow screens. Values are preserved; no truncation or abbreviation.

Original inline SVGs need no external icon service, font, animation library or
network requests. Motion is limited to a settings hover turn, a download hover
movement, a completion check stroke and an actual processing-state indicator.
The microphone retains its measured RMS halo. Reduced motion disables animation,
transitions and icon movement. Text labels remain present and SVGs are decorative.

Research informed the hierarchy and motion choices, not a claim that a checklist
can objectively certify a UI as free of "AI slop":

- [NN/g: visual design principles](https://www.nngroup.com/articles/principles-visual-design/)
  — hierarchy, proximity, balance and contrast.
- [Material: understanding motion](https://m2.material.io/design/motion/understanding-motion/)
  — use motion to explain status and interactions.
- [Material: animated icons](https://m2.material.io/design/iconography/animated-icons.html)
  — simple motion for functional icons.

## Verification and limits

Production TypeScript/Vite/PWA build passes. Seventy distinct desktop/phone browser
cases verified: 68 passed in the final broad run; two Hindi smoke cases passed in
a focused rerun after replacing their obsolete download-arrow text selector. The
PDF test setup also now uses the combined statement section's correct heading.
Checks cover identity/final confirmation, duplicate warnings, keypad, void, export,
session races, microphone cleanup, reduced motion and Settings isolation.

Manual synthetic browser inspection includes home, empty, review, ledger and
Settings; English/Hindi layouts at 320/390/768/1440px; long employer names and large
negative balances; and static icons under reduced motion. Screenshots are ignored
local artifacts under `data/ui-review/`. One screenshot harness initially reloaded
before profile creation completed; corrected by waiting for the workspace. This
was a harness race, not a new profile defect.

No backend changes in this refinement; the prior 739-pass backend result remains
historical evidence. Physical-phone, real-worker readability/usability and native
file-share acceptance still require human checks. Appearance remains a design
judgment; no claim of "best possible" or universal usability.
