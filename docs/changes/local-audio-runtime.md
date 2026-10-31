# Local laptop audio runtime — 2026-10-30

## Why the app beeps

GNANI_MOCK=1 intentionally substitutes fixed speech fixtures and beep audio.
It does not exercise real Prisma transcription or Timbre speech synthesis.
Changed English/Hindi mockDetail templates to explain both limitations explicitly.
The earlier real TTS listening check remains separate evidence, not something
the practice-mode UI automatically reuses for unrelated statements.

## Runtime prepared

Host FFmpeg was absent. Installed imageio-ffmpeg 0.7.0 from its PyPI binary wheel
under ignored data/audio-review-tools/, copied its bundled FFmpeg 7.1 executable
to data/runtime/bin/ffmpeg.exe, and recorded source/version/SHA256 in
data/runtime/ffmpeg-provenance.json. No application requirements/lockfile or
global PATH changes. Bundled licence files remain with the installed package.

scripts/run_local_mock.py prepends that directory to the child process PATH,
forces GNANI_MOCK=1 and CREDIT_CALL_BUDGET=0, binds localhost only and uses the
separate data/landing-local-preview/ review database. It cannot enable live speech.
Two tests verify inherited live settings are overridden and --check launches no
server. scripts/check_live_readiness.py now reports FFmpeg presence for WAV inputs
as well as recordings that need conversion. Ordinary terminals may still report
FFmpeg missing unless they use this process-specific PATH; global PATH is intact.

Start from repository root:

```powershell
.venv/Scripts/python.exe scripts/run_local_mock.py --check
.venv/Scripts/python.exe scripts/run_local_mock.py
```

Default port is 8018. If another server is already using it, stop that known
review server or use --port 8020. No global process termination is required.

## Measured offline checks

Generated WebM/Opus and MP4 audio through Chrome MediaRecorder using a synthetic
Web Audio oscillator, without getUserMedia or physical microphone access.
Ran the production convert_to_wav on those files and the existing consented OGG.

| Source | Converted duration | Output |
| --- | --- | --- |
| Browser synthetic WebM | 1020 ms | mono, 16000 Hz, 16-bit PCM |
| Browser synthetic MP4 | 1000 ms | mono, 16000 Hz, 16-bit PCM |
| Existing first.ogg | 4473 ms | mono, 16000 Hz, 16-bit PCM |

Verified source SHA256 values unchanged. Evidence under ignored data/audio-smoke/,
including conversion-report.json. These are codec compatibility checks, not
microphone, listening, speech accuracy, iPhone or Android acceptance results.

Ten converter/launcher tests pass; Ruff and production frontend build pass.
An initial test command used a nonexistent lifecycle-test filename and ran no
tests; corrected to backend/tests/test_conversion.py before recording results.

Local mock server restarted through the launcher at http://127.0.0.1:8018/.
No paid speech calls, credit spending, .env edits, transcript uploads or new live
allowance occurred. Readiness for live use still needs official API review,
explicit bounded allowance and human microphone/read-back checks. PDF native
runtime remains a separate unresolved local dependency.
