# First real speech check

Update: the first STT and TTS requests have now been completed. Historical setup
instructions below describe their original gates. Use the integrated bounded CLI
and current usage information in [Speech acceptance Part A](changes/speech-acceptance-part-a.md)
for subsequent planning. Do not run another live request without a new allowance.

This is a human-gated, one-recording check. No live calls have been made.
The new scripts/check_live_readiness.py is offline only: it never constructs an
HTTP client, changes provider budgets, switches mock defaults or prints credentials.

## Human prerequisites

1. Put your real recording in data/live-check/recordings/first.m4a (or keep its
   actual wav/webm/mp3 extension). Instructions: data/live-check/RECORD_FIRST.txt.
   Spoken example: आज शर्मा जी के यहाँ काम किया, पाँच सौ दिहाड़ी, दो सौ मिले।
   Expected one day at INR 500, INR 200 received, INR 300 remaining. Personally
   check the recording/amounts and note its IST date. Use synthetic names and
   amounts and a speaker who understands/agrees to the provider processing.
2. Open the Gnani dashboard and check your available credits and API access.
   Record the balance before/after each approved call. HTTP attempt limits are
   not monetary credit balances; failed HTTP calls may also have costs.
3. Set GNANI_API_KEY privately in your ignored local .env using a text editor.
   Keep GNANI_MOCK=1 and CREDIT_CALL_BUDGET=0. Do not paste the key into chat,
   terminal commands, frontend config or Git. Confirm only that it is configured.
4. Explicitly authorize ONE STT HTTP attempt for this recording, after these
   prerequisites. Authorization for this does not include retries, TTS or a corpus
   run. Those require a subsequent explicit allowance after reviewing the result.

Run the no-network check from repository root:

```powershell
.venv/Scripts/python.exe scripts/check_live_readiness.py
.venv/Scripts/python.exe scripts/check_live_readiness.py --clip data/live-check/recordings/first.m4a
```

It reports key presence only, configuration validity and whether conversion is
needed. A non-WAV recording still needs local conversion and duration verification;
ffmpeg is available in our Docker image, but host availability must be checked.
Do not change file extensions as a conversion step. The coordinator will perform
conversion after the real recording is available. No audio has been invented here.

## Coordinator execution after prerequisites and allowance

- Re-read official STT docs; freeze a one-label corpus with reviewed expected
  operations and the recording's reference IST date. Store it under ignored
  data/live-check/. Preserve original and converted audio hashes, device and
  anonymous speaker metadata. No invented timings or model identity.
- Use the existing eval/run_eval.py with --live, --variants clean, --model
  prisma-v2.5, --max-calls 1 and --max-attempts 1. Override mock/budget/data dir
  only for that process. Persistent usage must be isolated under data/live-check
  and remain monotonic across later checks. Explicitly review the current attempt
  count before granting any higher total cap. Do not reset usage to get more calls.
- The ordinary development .env remains mock with budget zero. Refuse missing
  credentials, unsafe endpoint/config, invalid corpus/audio or model mismatch.
  No background retry, no v3 comparison and no automatic TTS follow-on.
- Review the returned transcript, exact rate/payment/date/employer and requested
  versus observed model. Preserve unknown response identity honestly. Record
  sanitized status/request latency, failures and dashboard credit difference.
- Only after an independently approved TTS attempt: synthesize the deterministic
  confirmation template for the reviewed fixture, not arbitrary model prose.
  Ask a Hindi listener to check that five hundred/two hundred are spoken correctly.
  Existing production STT/TTS clients and attempt-budget transport must be used.
- Then decide whether to expand to the ten-recording guide in eval/corpus/README.md
  and physical Android recording/readback/confirmation tests. A one-clip check is
  compatibility evidence, not a general accuracy result or a passed quality gate.

## Documentation checked 2026-10-30

- https://docs.gnani.ai/api/STT/speech-to-text: /stt/v3, X-API-Key-ID,
  multipart audio_file, explicit Hindi verbatim; omitted model selects v2.5.
  Provider limit 30 seconds; app/conversion limit remains 25 seconds.
- https://docs.gnani.ai/api/TTS/tts-inference: JSON REST inference. Intro examples
  still show v2.5; current app is Timbre v3.0/Shivani and needs measured verification.

Measured behavior remains separate in docs/api-findings.md. No key values or
private recordings should be copied into documentation or commits.
