# Laptop-first acceptance walkthrough

Use this before the optional iPhone check. Human device checks remain unrun until
you perform them; browser emulation is separate evidence.

## 1. Open the integrated app

On the laptop, open http://127.0.0.1:8018/ in Chrome or Edge. Select Open Hisaab.
Use this integrated address rather than the historical 5184 design preview.
Choose English at the top if the browser previously remembered Hindi.

The banner should say Practice mode. The ordinary local environment remains
GNANI_MOCK=1 and CREDIT_CALL_BUDGET=0. Examples exercise real application and
ledger logic with synthetic speech results; they do not recognize your microphone.

For a clean run use a new private/incognito window. Keep it open during the test:
its profile identity is local to that window. Enter no demo code for this local
review server. Select Get started.

## 2. Record the fixed example

1. Select Work and payment example.
2. It should ask to add the employer. No wages should be saved yet.
3. Select Yes, confirm. This acknowledges employer identity only.
4. Check the next review: work 1 day, daily rate INR 500, earned INR 500,
   payment INR 200, and the actual date shown for the mock recording.
5. Select Yes, confirm only if those details match.
6. My ledger should show earned 500, received 200, remaining 300.
7. Select the employer row. Check the work/payment history.

Write down the date/device/browser and any unexpected behavior. Do not treat this
as evidence of live Hindi recognition or general transcription accuracy.

## 3. Check rejection and duplicate safety

Return to the home screen and select the work/payment example again. A duplicate
warning should appear. Choose No, start again. Remaining should still be 300.
If you choose Yes on a warning, that only acknowledges the warning: a separate
final read-back confirmation must precede a write.

## 4. Check language and keypad

1. Select Numeric entry example, then Enter amount using digits.
2. Enter 500. Change to Hindi and back to English: digits must remain 500.
3. Submit amount. It must still require all applicable acknowledgements and final
   confirmation. Reject if you do not intend to add this synthetic entry.
4. Refresh: the selected language should remain remembered.

## 5. Check an entry removal

Open the employer ledger and choose Remove entry for the INR 200 payment.
Review the exact employer/date/type/amount. Reject first and verify remaining 300.
Repeat and explicitly confirm if desired: remaining becomes 500, with the original
record retained as voided. Do not remove the work entry for this particular check.

## 6. Statements and privacy

Check Settings > Check record integrity. Download my data should produce JSON
without an API key. Delete all my data requires the separate permanent-delete
confirmation; cancel it unless you intend to clear this test profile.

This Windows host currently lacks the production WeasyPrint/Pango runtime, so a
statement request may correctly report unavailable. That is not a successful PDF
delivery test. You can inspect the standalone corrected review specimen:
data/statement-specimens/corrected-20261030/multipage-chromium.pdf.
Update 2026-10-31: the Linux packaged review image at
http://127.0.0.1:8025/app/ now passes actual native PDF download in Chrome. This
does not change the Windows-native server limitation above. Corrected native
specimens are in data/render-runtime-review/fresh-specimens/. Human PDF approval
and physical-phone sharing remain separate checks.

## 7. Real microphone test comes separately

A laptop can perform the full live recording/read-back/confirmation flow. Browser
microphone permission works on localhost without public deployment. Permission,
audio conversion, model requests and human listening must all be verified.
Current offline readiness: key present, mock enabled, live budget zero, existing
4.473-second WAV valid. This does not authorize calls or verify browser conversion.
The local conversion runtime is now prepared and checked on WebM, MP4 and OGG.
Use scripts/run_local_mock.py for the process-local runtime path; this launcher
intentionally keeps speech mocked. Prepare a strictly capped live process before testing.
Never switch the shared .env to unbounded live mode just to display the microphone.

Source for localhost microphone support:
https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia

## iPhone and Android are distinct

An iPhone running Safari can test real iOS layout, permission, recording format,
playback, downloads and sharing. It needs a reachable HTTPS review URL for remote
microphone access. The laptop's localhost address on the iPhone points to the
iPhone itself, so copying the laptop URL alone will not work. No public tunnel or
deployment has been opened in this task.

An iPhone check does not establish Android compatibility. The brief's target is
Android Chrome, so a borrowed Android phone remains a final device acceptance
item. Lack of Android does not stop laptop development or iPhone testing.

Record outcomes in private notes as PASS, FAIL or NOT TESTED, with actual device
and browser. Never convert an emulated screenshot into physical-device evidence.
