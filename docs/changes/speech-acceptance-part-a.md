# Speech acceptance Part A

Integrated from Agent 1's proposal with coordinator corrections. This adds developer
validation tooling, not worker features or a new provider request contract.

## Offline use (no provider calls)

From the repository root:

```powershell
.venv/Scripts/python.exe scripts/check_live_speech.py --service tts --specimen balance_500_200_300
.venv/Scripts/python.exe scripts/check_live_speech.py --service tts --specimen readback_half_day_500_200
```

Default mode prints a plan and key-presence boolean, creates no HTTP client or
usage database, and does not create folders. Optional --write-report explicitly
allows an offline report under a fresh run directory. No secrets are printed.
Ordinary .env remains mock mode with a zero budget; live settings are copied in
memory only. A plan is not an authorization or pronunciation acceptance result.

## Live inputs and caps

Live execution requires --live, --service stt OR tts, --max-attempts, and --total-cap.
Caps are positive integer HTTP-attempt counts, not rupees or provider credits.
Total-cap is the cumulative limit in data/live-check/usage.db; it is never reset.
The per-run cap is checked before each reservation, including retry attempts.
Review prior usage and obtain a human numeric allowance before raising the cap.
The real first checks already used two attempts (one STT and one TTS). No further
live attempt is authorized by this documentation or by an offline preflight.

Use a fresh --run-id for every explicitly approved run. The directory is claimed
exclusively before any call and cannot be reused, even if a previous run failed.
Never remove usage.db to obtain another allowance. Failed calls may still cost
money. Requests are restricted to https://api.vachana.ai and redirects disabled.

STT requires --clip plus --reference, both beneath data/live-check, with a valid
mono 16 kHz PCM16 WAV of 0.4 to 25 seconds, maximum 8 MiB. The JSON reference schema
is a separate human-reviewed file, for example:

```json
{
  "id": "synthetic-query",
  "reference_date": "2026-10-30",
  "human_transcript": "शर्मा जी से कितना पैसा बाकी है?",
  "employers": ["शर्मा जी"],
  "speaker_id": "self01",
  "device_label": "phoneA",
  "speech_type": "scripted",
  "consent_recorded": true,
  "truth": {"intent": "QUERY_BALANCE", "ops": [], "query": "शर्मा जी"}
}
```

This is a schema example, not a claim that a file has been created or reviewed.
Dates, reference text and intended operations must match the actual recording.
The diagnostic reports speech output and parse equality separately; no ledger
writes occur, and one sample cannot establish general accuracy.

## TTS and WAV diagnostics

Named specimens reuse existing Hindi templates; arbitrary generated worker prose
is not accepted. Originals and hashes are retained. Binary TTS never proves model
or voice identity, and successful synthesis does not prove correct pronunciation.
Per-run caches are isolated inside the exclusively claimed directory; they do not
trust a preexisting shared cache. Repeated runs are not a free-cache playback API.

WAV inspection handles extra chunks, known streaming length sentinels, actual PCM
frame durations and alignment. Ordinary truncation, duplicate fmt/data chunks,
unparsed trailing bytes and malformed PCM fail validation. Known sentinel files
are compatibility diagnostics, not proof that a provider finished speaking.
Sentinel data is treated as PCM through EOF; metadata after an unknown-length data
chunk cannot be unambiguously separated and is not inferred.

Optional --remux-wav requires local ffmpeg before any paid call and uses a bounded,
cancellation-safe subprocess with a distinct non-overwriting output. Host Windows
currently lacks ffmpeg; the existing Docker image provides it. MP3 diagnostics
preserve bytes/hash without claiming decoded duration or WAV validation.

Reports are atomic JSON. Cancellation retains attempt accounting and propagates.
If the filesystem cannot save the final report, the returned/terminal failure report
retains known attempt counts. Generic setup failures use unknown network/count
fields rather than falsely claiming zero calls. Filesystem permission failures can
prevent saving any artifact. Local run directories and databases are trusted;
this is not protection from an adversary modifying files during execution.

## Verification and next work

All automated checks use synthetic fixtures and mocked HTTP. No actual provider
requests are needed to verify Part A. Part B will add offline human review evidence
and reporting after its exact integrated source snapshot is refreshed.

Agent credit: Agent 1 supplied the initial script, specimens, tests and docs proposal.
Coordinator fixed syntax, origin/cap handling, filesystem guards, WAV classification,
run collisions, cancellation and failure reporting, and added regression coverage.
