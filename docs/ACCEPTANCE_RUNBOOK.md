# Acceptance sessions before submission

Deployment is last. Run the laptop steps now; do not mark phone, speech or user
sessions complete from automation or screenshots. All names and wage amounts below
are fictional. Save observations privately under data/acceptance/ (Git-ignored).

## 1. Laptop review: no paid requests

Open http://127.0.0.1:8025/app/ in a new private browser window. This is the local
Linux practice service, with native PDF support. The code for this isolated
synthetic service is `synthetic-fresh-image-review`; it is not the future cloud
access code. If the service has been stopped, ask to restart the existing practice
container rather than creating a replacement live environment.

Choose English, then repeat the visual checks in हिन्दी. Practice mode uses fixed
examples and beep audio; it does not validate microphone recognition or spoken
read-back quality.

| Check | Expected outcome |
| --- | --- |
| Home | Practice status is obvious; balance/employers belong to this browser profile. |
| Work and payment example | Review shows Sharma ji, today's date, work INR 500 and payment received INR 200. New employer acknowledgement is separate from the final save. |
| Reject the final draft | Nothing is saved. The employer list/balance must not change. |
| Repeat and confirm | Both entries save together; earned 500, received 200, remaining 300. |
| Employer page | Only that employer's balance, entries, removal review and exports; no generic recording panel. |
| Request removal of the INR 200 payment, then cancel | Exact entry is shown first; balance remains 300. |
| Settings | Only settings/data controls; no microphone or Record work panel. |
| PDF for current month | Download opens with correct Hindi name, date, earned 500, received 200 and remaining 300. |
| Image summary | Name, month and totals match the PDF; sharing is always an explicit choice. |
| JSON export | Opens as structured data and is labelled JSON, not a PDF. Keep it private. |

Use a second fresh private session for the numeric-entry example. Enter 500 for
the missing rate. Submitting digits must lead to review, not directly save. Reject
first and check that nothing was written. If repeated, acknowledge any displayed
identity/warning stages before the separate final save. Do not use deletion of an
existing personal ledger to obtain a clean test state.

For each language also inspect 200% browser zoom, long names and keyboard Tab
order. Record clipped text, horizontal scrolling, hidden focus, unclear buttons or
amounts. Do not report screen-reader acceptance without actually using one.

Keyboard cancellation: in Settings, focus Delete all my data and press Enter.
Cancel should receive focus. Press Escape: the review closes and focus returns
to Delete all my data. Reopen and press Enter while Cancel is focused: it closes
without deleting anything. Do not select the permanent-delete button for this test.

## 2. Physical phone: record actual device evidence

Use iPhone Safari, and a borrowed Android Chrome phone if available. Do not enter
127.0.0.1 on the phone: it points to the phone, not the laptop. A trusted, reachable
HTTPS environment is required for the real microphone flow. Since deployment is
deferred, a local trusted-HTTPS setup is a separate human-assisted option; no tunnel,
certificate installation or public exposure has been performed.

A practice HTTPS session can check navigation, downloads, sharing and install,
but cannot prove live recording/STT/TTS. LAN HTTP screenshots do not establish
microphone or secure-context sharing support.

| Check | Record |
| --- | --- |
| Identity | Device model, OS version, browser/version, date, practice/live. |
| Navigation | Home/employer/Settings in English and Hindi, portrait and landscape. |
| Exports | Open actual PDF/PNG, filename and totals, where saved, whether it reopens. |
| Sharing | Explicit share sheet; cancel first, then share fictional data only to your own destination. Mark unsupported if unavailable. |
| Installation | iPhone: Safari Share > Add to Home Screen, if available. Android: Chrome install/Add to Home screen when offered. Launch from the installed icon. Record actual behavior rather than assuming a prompt appears. |
| Live session, separately authorized | Permission allow/deny, actual recording, stop, Hindi read-back, reject/confirm, background/interruption and retry behavior. Further calls require a new explicit cap. |

Use PASS / FAIL / NOT TESTED / UNSUPPORTED for each row. UNSUPPORTED is an observed
capability limit, not a successful end-to-end result. Capture a screenshot only
with fictional data and no access codes, profile tokens or provider dashboard keys.

## 3. Consented usability: 3–5 adults

Follow [user-test.md](user-test.md). Give each participant a fresh synthetic
profile; use anonymous IDs P01–P05, not names or phone numbers. Offer their preferred
interface language. Explain practice versus live before measuring anything.

Participant-facing tasks (avoid telling them which button to press):

1. "Find how much Sharma ji still owes after one day at 500 and 200 received."
2. "Check this proposed record. If a detail is wrong, prevent it being saved."
3. "Find the original entries and begin removing a payment, then change your mind."
4. "Make a readable monthly statement you could keep on this device."
5. "Find the settings, change language and return to the ledger."

If a facilitator must select a fixed practice example, record that assistance.
Practice timing measures navigation/review, not natural voice task completion.
Do not call a guided task unaided. Tell participants they may stop at any time;
do not record faces or audio by default.

For deliberate wrong-detail detection, use a separate labelled simulation card:
scenario says rate 500, card shows rate 800. Ask whether they would save it and why.
Never alter real app values or create a false claim that the STT made this error.
Report card detection separately from actual speech read-back detection.

Record task ID, practice/live, result, unaided/assisted, retries, duration, mistake,
and a brief anonymous observation. Blank/unrun tasks remain NOT TESTED. Summarize
actual numerators/denominators and observed failure causes, not invented accuracy.

## 4. Broader speech: human and budget gates

Collect consenting speakers and fictional situations using
[situation cards](situation_cards.md). Keep clean/noisy variants and actual words,
names, dates and amounts reviewed by a Hindi speaker. Keep consent and recordings
private. No provider calls are authorized by preparing audio.

All six earlier authorized HTTP attempts are used. A new explicit cumulative cap
must precede further STT/TTS requests, including retries. Existing bounded tools
and [offline speech review](speech-human-review.md) remain the collection/review
path; never reset usage.db to obtain a new allowance.

## Evidence row template

Copy privately for each observation:

`date | anonymous session | device/browser | language | practice/live | task |
expected | actual | PASS/FAIL/NOT TESTED/UNSUPPORTED | assistance | duration |
retries | private evidence path`

The facilitator must explicitly record consent and session scope before collecting
results. No real participants or phone results have been recorded by this runbook.
