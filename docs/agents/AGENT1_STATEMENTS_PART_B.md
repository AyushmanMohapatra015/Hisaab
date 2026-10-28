# Agent 1: Hindi statements, Part B — worker UX, sharing and release checks

**PREVIEW: refresh after Part A is corrected, integrated and tested.** Use actual
accepted data/render/API source, not the original response's assumed signatures.
You are a web AI adviser; supplied code/tests/commands remain UNRUN until the
coordinator executes them. No provider calls, new subagents or deployment.

Complete the user-facing end of the statement feature as one substantial packet:

1. Add a concise Hindi `पर्ची` action in the employer ledger using current worker
   components and strings. Select month with sensible IST default, explicit
   employer context and accessible native controls. Preserve the minimal design,
   confirmation controls, mock labels and separate public landing. No ornamental
   animation, explanatory walls, new framework or marketing copy.
2. Fetch the authenticated PDF through the current cancellable session request
   pattern. Keep bearer tokens out of URLs, logs and downloaded file contents.
   Cancel/ignore stale profile responses; revoke Blob URLs on replacement,
   deletion/unmount. Prevent repeated taps spawning unbounded rendering jobs.
   Bind each prepared file to employer, selected month and profile generation.
   Changing employer/month must invalidate the old file and ignore late responses;
   the download/share action must never offer a previous selection's statement.
   Reject error/HTML responses before creating a PDF download or shareable File.
3. Offer explicit user-triggered file sharing via Web Share only when supported
   and `canShare` accepts the PDF. Provide a reliable download fallback. Respect
   browser user-activation requirements after async generation: a separate Share
   tap after preparation is acceptable. Cancellation is not a generation failure.
   No automatic recipient selection or messages. Do not introduce a wa.me summary
   unless its exact deterministic text/data scope is reviewed; a download alone
   is an acceptable initial fallback without sending private totals externally.
4. Handle empty month, expired auth, unavailable renderer, oversize statement,
   generation failure and download retry with existing template/strings patterns.
   Never change a saved financial turn to failure because PDF generation failed.
5. Verify offline/service-worker rules exclude API, signed artifacts and private
   PDF responses. Keep backend artifact expiry, purge and session invariants.
6. Provide precise Docker/native font checks and a printable visual specimen
   set: conjuncts, nukta, long names, negative/opening balances, no-period rows,
   A4 multi-page rows and totals. Actual coordinator inspection is required;
   extracting text or detecting `%PDF` cannot certify Devanagari shaping.
7. Follow the brief cut line: if native PDF stack cannot be made to work within
   two hours of coordinator investigation, provide a minimal authenticated styled
   statement view with print support using the same authoritative DTO. Never
   present an HTML download as a valid PDF. Do not build multiple renderer stacks
   preemptively. No complaint letters or unverified official/legal wording.

Return complete focused frontend diffs and any minimal backend adjustments,
plus proposed Playwright tests for desktop/phone, month selection, correct
authenticated download, share-supported/unsupported/cancel cases, stale-session
response/deletion and offline no-cache behavior. Include a browser-checklist for
real Android share/download; do not claim device support from emulation alone.
Preserve Part A financial expected values in all UI/browser assertions.

Include one deterministic browser race test where month A finishes after month B
and prove only B can be downloaded/shared. Report a concise handoff with changed
files, specimen paths and exact verification commands marked UNRUN; separate
native shaping and physical-phone checks from mocked browser behavior.

Read frontend/AGENTS.md as well as the root agreement. Coordinator integration
in the primary checkout is authorized; the external Agent 2 worktree remains
untouched. Do not copy paths, dependencies or processes from that worktree.
No complete App.tsx/main.py replacement; exact narrow diffs against refreshed
source, complete imports, deterministic Hindi strings, all tests **UNRUN**.
