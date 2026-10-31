# Demo rehearsal and evidence

## Local rehearsal completed — 2026-10-31

Real Chrome against http://127.0.0.1:8025/app/, fresh synthetic profile, no API
response interception. Practice mode and zero live allowance checked first.

- Work/payment example: new-employer acknowledgement, then final review.
- Before final confirmation: zero entries.
- Reject final review: still zero entries.
- Repeat, acknowledge identity and explicitly confirm: two saved entries,
  INR 500 earned, INR 200 received, INR 300 remaining.
- Employer page prepares and downloads an actual native PDF (19,552 bytes).

Ignored local evidence: data/demo-rehearsal-20261031/ contains result.json,
01-unsaved-review.png, 02-saved.png, 03-employer-pdf-ready.png and statement.pdf.
These are practice evidence, not live speech, a video, physical-device acceptance
or a user study. No profile token/access-code screenshot was captured. No existing
user profile was altered and no paid calls were made.

## A 60-second practice walkthrough

Use a fresh private browser session, fictional names and wages. Keep the Practice
mode label visible. This is a rehearsal, not the final live-speech submission.

| Time | Show | Say/caption |
| --- | --- | --- |
| 0–5s | Home | A personal wage record for work and payments. Fictional data. |
| 5–15s | Fixed work/payment example and identity acknowledgement | This rehearsal uses practice examples. New employer names need acknowledgement. |
| 15–27s | Full draft: 500 earned, 200 received; reject first | Nothing is saved until the final confirmation. Wrong details can be rejected. |
| 27–40s | Repeat and confirm, then balance | Confirmed records give 300 remaining. |
| 40–52s | Employer entries, native PDF | Keep a readable monthly statement from the ledger. |
| 52–60s | Closing frame | English/Hindi interface; Hindi voice workflow. Physical-phone and broader speech checks pending. |

Do not substitute generated audio for actual app audio while presenting it as a
real-time voice interaction. Beep audio is expected in this practice rehearsal.
Do not use unverified problem statistics or invented participant/accuracy metrics.

## Final filming gates

The brief calls for vertical 1080×1920, Hindi/English subtitles, actual app audio,
fictional data and consenting people. Record the final flow after deployment and
physical-device validation; a new explicit attempt cap is required before any
additional live speech calls. Keep acknowledgements/clarifications in the footage.
Disclose edits made to shorten delays. Do not claim speech confirmation if the
recorded flow uses a button; automatic voice confirmation is currently disabled.

The earlier successful human-reviewed laptop flow remains evidence for that one
case only. Collect actual broader speech and 3–5 consenting-user outcomes before
using any corresponding numbers. Check the programme's current eligibility,
deadlines and submission requirements before publishing. No post or submission
has been made.

## Phone testing decision

Owner deferred iPhone testing to normal HTTPS deployment to avoid installing a
local root CA. Both temporary hotspot services are stopped. If the test root was
installed, remove only Hisaab Local Phone Test CA from the iPhone's profiles and
verify its trust is gone. Removal is human-only and not yet confirmed. No Windows
root certificate was installed; no firewall changes were made.
