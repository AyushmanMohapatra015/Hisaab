# Current human checklist — 2026-10-31

Phone testing is now deferred to standard HTTPS deployment at the owner's choice.
Temporary hotspot services are stopped. If the local test CA was installed on the
iPhone, remove that profile; removal has not been confirmed. Local demo rehearsal
and evidence are prepared in docs/DEMO_REHEARSAL.md; this is not final filming.

Laptop visual review: human-reported PASS following the acceptance checklist
("all works"). No separate per-check evidence supplied. Next is physical iPhone
Safari acceptance; do not repeat laptop visual review as if it were unperformed.
This report does not close device, speech or consenting-user testing.

Deployment is deferred until the end at the owner's request. Complete local review,
speech/user acceptance and available physical-device checks first. Exact session
steps: docs/ACCEPTANCE_RUNBOOK.md. A local trusted-HTTPS phone setup would require
human configuration; it has not been installed or exposed automatically.

Local recovery now passes on an isolated synthetic snapshot, including owned
records, original audio, native PDF and accounting preservation. Production
off-device/encrypted backup operation remains separate: docs/BACKUP_RECOVERY.md.

This is the current checklist. Older chronological status notes may describe
already-completed work. The key is configured privately, keypad is integrated,
English/Hindi UI and image export are implemented, and one human-reviewed live
laptop flow succeeded. Those tasks do not need repeating as if still missing.

## Do now: review the integrated app

1. Open http://127.0.0.1:8025/app/ on the laptop and hard-refresh. Use a separate
   private window for synthetic practice so you do not delete an existing ledger.
2. Check Home, an employer ledger and Settings, in English and Hindi. Employer
   pages should contain the selected balance, entries and monthly exports only.
3. Try Remove entry, inspect the exact record, then reject it. Its balance must
   stay unchanged. A removal review is inline; it is not a recording panel.
4. Prepare/download a monthly image and inspect its name, month and amounts.
   Settings JSON is a data export; the image/PDF are the readable versions.
   This Linux review service supports native PDF. Its synthetic local access
   code is in docs/ACCEPTANCE_RUNBOOK.md; do not reuse it for deployment.
5. Report the screen, action, expected outcome and observed outcome for problems.
   Do not delete your actual data merely to test the permanent-delete button.

The bottom-space feature is review-only: no new feature has been implemented.
Recommendation: keep useful whitespace. If approved later, consider a compact
Recent activity list (last three saved work/payment records, date, employer and
amount, opening the relevant ledger). It would need owned data, confirmation-only
records, void handling and empty-state checks. Avoid redundant charts or a looping
mascot that distracts from recording/review. No approval has been given yet.

## Before calling it finished

| Task | Human contribution | Implementation/review work |
| --- | --- | --- |
| Real speech acceptance | Consenting Hindi speakers and clean/noisy synthetic wage recordings; review the actual words and spoken amounts. | Run the existing bounded acceptance tooling, investigate failures, report measured results. One successful laptop flow is already recorded; broader accuracy is unmeasured. |
| Paid requests | Check actual remaining dashboard credits and charges; authorize a new explicit attempt cap only when ready. | Preserve the existing cumulative usage count. All six previously authorized attempts are used. Current development stays mocked with zero new live allowance. |
| Physical phones | Use the available iPhone Safari; borrow an Android Chrome phone if possible. Test permission, recording, playback, narrow layout, downloads, share and PWA install. | Supply a reachable HTTPS review environment and repair observed defects. Emulation is not physical-device evidence. |
| PDF completion | Inspect Hindi names, conjuncts, amounts, negative balances, page breaks and a real downloaded/shared PDF. | Native Linux rendering is restored locally: three corrected specimens/five pages inspected and an actual Chrome PDF download passed. Windows-native rendering remains unavailable. Human approval, phone sharing and the eventual cloud runtime still need checking; see docs/changes/render-and-native-pdf-readiness.md. |
| Worker usability | Arrange 3–5 consenting adults using made-up names/wages. Follow docs/user-test.md; record real outcomes without identifying participants. | Prepare tasks and summarize actual completion, retries, misunderstandings and wrong-read-back detection. No invented success metrics. |
| Hosting | Choose an account/hosting option and an acceptable ongoing budget. Keep keys private. A laptop demo can precede hosting; public/mobile access needs HTTPS. | Prepare/review deployment with persistent storage, access protection, native PDF/audio dependencies, bounded speech, retention and a tested backup process. No public deployment is currently completed. |
| Demo/submission | Confirm registration/eligibility/deadline, record the demo and submit through the programme's actual requirements. | Prepare a concise demo script, reproducible synthetic scenario, accurate README and measured evidence/limitations. Public posting needs the human's instruction. |

Optional features, another model, additional language support and visual extras
are not prerequisites for these checks. Prioritize a reliable complete demo and
real acceptance evidence before expanding scope.
