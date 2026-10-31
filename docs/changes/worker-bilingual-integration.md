# Redesigned bilingual worker interface — 2026-10-30

## Delivered

P1, explicitly requested by the human: integrated the reviewed workspace and
English/Hindi interface into frontend/src/worker, shared string modules and
review.en.tsx. Landing /app/ links now open the redesigned app rather than a
separate prototype. No new packages or dependency lockfile changes.

English is the default without a saved preference. Explicit language selection
is remembered independently of the profile token, including across deletion.
The welcome screen and all app screens expose the language selector. Existing
tests of Hindi flows now explicitly select Hindi; separate tests cover English.
Changing language preserves typed digits and pending confirmations.

English controls cover onboarding, employer balances/history, keypad, statements,
privacy, export/delete, errors and integrity checks. Fixed English review
templates cover every current clarification/recovery phrase, employer identity,
duplicate/plausibility acknowledgement, final save, rejection and committed totals.
Read-only response additions in backend/app/main.py expose identity status,
warning reasons, draft replacement and exact entry-removal details for both
spoken undo and explicit void-button requests. VOID is a response display stage,
not a new ledger authorization stage. Existing financial operations, batch IDs,
grounding rules, hashes and confirmation checks remain authoritative.

Warnings list actual rate/days/payment/overpayment reasons in English. Removal
confirmation shows the precise owned employer/date/kind/amount before consent.
Work amount display derives days times rate because preview work ops omit
amount_inr. Payment uses amount_inr. Nonfinite display values fail visibly.
English original-response disclosure preserves the Hindi wording. Unknown future
messages/reasons remain explicitly untranslated rather than guessed. No general
machine translation or generated worker prose was added.

Names are preserved as entered. Speech recognition, synthesized audio and PDF
statements remain Hindi; the interface says so explicitly. English UI is not
English voice or English PDF support.

## Verification

- New backend metadata regression failed before implementation and passes after:
  exact void details are returned without a financial write; identity and final
  confirmation remain distinct.
- Full backend: 735 passed, six Windows symlink skips; existing Starlette
  TestClient deprecation warning remains.
- 64 desktop/phone Playwright cases pass in one run: English default/persistence,
  identity/final/void, keypad state, warning reasons, existing Hindi worker flows,
  statements, session/privacy lifecycle, landing and worker PWA isolation.
- Two additional desktop/phone cases pass for all nine current fixed
  clarification/recovery phrases. 66 distinct cases in total, across two runs.
- TypeScript, Vite multi-entry production build, PWA generation, Ruff and
  whitespace checks pass. Manifest language/name/palette reflect English default;
  /app/ scope and static-only cache rules remain unchanged.
- Actual integrated 393/1440px landing-to-ledger flows checked and screenshots
  captured under data/worker-interface-preview/integrated/. Phone screenshot
  inspected. Both open English review with valid financial amounts.

All provider usage was mocked with a zero live-call budget and synthetic profiles.
Windows asyncio connection-reset messages appeared on cancelled browser media
requests without failing tests. No paid calls, API setting changes or .env edits.

## Local use and remaining acceptance

http://127.0.0.1:8018/ is the integrated mock app; /app/ opens the redesigned ledger.
The 5184 prototype is historical, not the source of truth. Mock server restarted
to load current response metadata; it uses data/landing-local-preview/ separately.
Restart commands remain in docs/changes/landing-integration.md.

Physical Android recording ergonomics/playback, real mobile network, screen-reader
checks, Hindi PDF visual review and broader capped live speech acceptance remain.
The landing video retains its documented watermark/deformation. No deployment,
commit, push or billing change was performed.

Credits: Agent 1 supplied the initial public landing proposal. The coordinator
implemented this worker redesign, bilingual templates, metadata and integration.
