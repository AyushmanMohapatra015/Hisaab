# Agent 1: bounded speech acceptance tools (web agent)

You are a web agent. You cannot inspect or modify the repository directly or run
its tests. Work ONLY against the complete embedded source files in these uploads.
Return implementation as unified diffs and complete NEW files. Label every test
UNRUN. Never claim execution, physical-device validation or native Hindi approval.

## Context and current evidence

Hisaab is a Hindi wage ledger PWA for workers. Read the embedded brief and status.
Every worker sentence is a fixed template; confirmation precedes financial writes.
Primary remaining work is validating real speech and physical phone behavior.
Keep this task in developer tools: no new worker UI, financial schema or ledger
changes. No external services, dependencies, credential handling UI or deployment.

One real phone query (4.473 s) succeeded with Prisma v2.5, 887 ms client STT time.
Human reports INR 0.04 charged. The parser gap for optional money nouns and plural
wording has been fixed and the backend has 669 passing tests, 5 Windows skips.
One subsequent TTS request using the balance template requested Timbre v3.0,
Shivani, hi-IN. It returned WAV audio; model identity is NOT independently verified
by binary audio. The provider used a streaming/sentinel WAV length that Python's
wave module reports as an absurd duration. Local ffmpeg remux made a listening copy;
the original is retained. Pronunciation and this call's cost await human review.
These observations are compatibility evidence for two requests, not accuracy rates.
Do not assume every provider WAV uses the same header or sample rate.

The coordinator runs code and paid tests locally. You get NO .env, real audio,
private caches, tokens or API responses containing identifiers. Synthetic fixtures
only. All future live attempts require a numeric allowance. No live calls by you.

## Delivery sequence

Implement PART A ONLY now. Stop after A and await a refreshed source packet for B.
Do not emit both implementations in one response. Attachments numbered SPEECH_A_*
together are ONE complete Part A source snapshot, not sequential task requests.
If a required file is absent or truncated, identify it; never guess its contents.
Keep the response focused: file inventory, diffs/new files, UNRUN verification
commands, risks. If output may be truncated, finish at a file boundary and list
exact remaining files so continuation does not repeat completed work.

## Part A — reproducible bounded first-speech CLI (P0)

Create scripts/check_live_speech.py and focused backend tests, plus a short usage
doc. Reuse Settings, production STT/TTS, CallBudget and bounded transport. Do not
duplicate request schemas, retry logic, template formatting or parser behavior.

1. Default is offline plan/preflight. No HTTP client construction, budget database
   creation or settings mutation on this path. Print sanitized key-presence bool,
   requested model/voice, planned operation, caps and readiness. No arbitrary text
   synthesis: choose named synthetic deterministic template specimens, including
   balance 500 earned / 200 received / 300 remaining and readback with half days.
2. Explicit --live, service selection and --max-attempts are required for live work.
   A shared cumulative usage.db is monotonic. Expose the prior used count and total
   cap separately from the per-run allowance. Never reset usage, silently increase
   the cumulative cap, run both services automatically, fall back to another model
   or retry beyond the per-run cap. Fail on incompatible inputs before any call.
   Reuse existing bounded transport. A CLI allowance records human intent; it does
   not imply money units. Keep ordinary .env in mock mode and budget zero.
3. Restrict private artifacts and inputs to a selected run directory underneath
   repository data/live-check. Reject symlink/path traversal escapes, oversize or
   invalid audio, unsafe URLs, existing output collisions and malformed CLI caps.
   Do not follow redirects to alternate origins or leak headers in error logs.
4. STT input is a valid local mono16kPCM16 WAV plus human reference; keep provider
   transcript and separate parser result, requested/observed identity, known/unknown
   provenance, timing boundaries and failures. Do not overwrite prior observations.
   Do not add financial writes or infer actual balances from the recording.
5. TTS uses existing fixed specimens, caches and real client. Preserve response
   bytes/hash and mark identity unverified unless evidence genuinely supports it.
   Handle WAV header/duration anomalies honestly: validate actual readable PCM
   bytes/chunk boundaries; do not report declared sentinel frames as duration.
   Never assume a 44-byte header, strip unknown chunks blindly, invoke a shell
   with string interpolation or discard the original. Remux is optional and local,
   bounded subprocess with cancellation/timeout and distinct original/listening
   paths. Prefer a small correct diagnostic over building an audio library.
6. Save an atomic sanitized machine-readable report even on expected provider
   failure. Include status, run/cumulative attempts, requested parameters, private
   artifact paths/hashes, actual audio validation facts, pending human checks.
   No raw errors containing secrets, auth headers, endpoint query secrets or keys.
   Rerunning must never implicitly make another paid call because a report exists.
7. Tests first for cap exhaustion, one failure with no extra HTTP attempt, offline
   zero-network/zero-budget-side-effect, path guards, missing key and malformed WAV
   including valid extra chunks versus sentinel lengths. Use fake HTTP and synthetic
   audio. Test meaningful behavior; no live tests or snapshotting implementation.
8. Keep reusable implementation small. If a shared change is needed, explain why
   and preserve existing application and evaluation callers. Do not expand scope
   to production TTS validation unless required, reviewed and regression covered.

## Part B — human review and acceptance report (P0, QUEUED)

After A is integrated, the coordinator will refresh relevant files. Then implement
an offline review manifest/report that associates human pronunciation decisions,
amount/date comprehension, clipping, playback on phone, manually observed money
deductions and consent with the exact artifact hash. No invented results, automatic
PASS from HTTP200, global accuracy claim from one sample, or forced paid regeneration.
Include a compact physical Android checklist and ten-recording collection matrix.
Only announce missing human evidence. No app redesign or generated worker prose.

## Constraints

No secrets or recordings in Git. No .env readout. No live calls. No CI network.
Do not modify ignored local evidence or historical reports. Source snapshots are
authoritative; preserve unrelated edits and send narrow diffs. Keep docs changes
as proposed snippets so the coordinator can merge current STATUS/DECISIONS safely.
