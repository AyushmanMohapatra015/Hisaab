# Generated speech retention and profile locks — 2026-10-28

Two P0 reliability tasks complete the local audio-retention and in-process lock
lifecycle follow-ups. No provider integration, live call or financial schema
change is included.

## Generated speech retention

`AUDIO_RETENTION_DAYS` now applies to generated speech as well as recordings.
Startup and hourly sweeps remove expired generated WAV/MP3 files and abandoned
atomic-write temporary files from profile TTS directories and the legacy
`data/tts` directory. Generated-file age uses generation mtime; cache hits do not
extend it. Source recording retention still uses stored utterance creation time.
Ledger rows, transcripts, hashes and provenance links are preserved.

Cleanup accepts only the filenames produced by the TTS adapter, does not recurse
into arbitrary directories, and skips symlinks and Windows reparse points. The
configured data directory is trusted; this is not a defense against an
administrator replacing filesystem paths during deletion. Existing cache files
must have more than five minutes left before expiry to be reused, preserving the
normal lifetime of a fresh signed link. Near-expiry content is regenerated only
when requested, under the existing provider-attempt cap. If speech fails,
existing caption/save-success behavior applies. Hourly cleanup and synthesis use
the same lock. Cleanup failures emit a generic warning without private paths.

## Profile lock lifecycle

`ProfileLocks` retains an identity only while a request holds its lock or waits
for it. Cancellation and exceptions release references; departing holders cannot
remove the shared lock while another request is queued. Different profiles can
continue concurrently. Balance speech now shares the profile lock with deletion,
so a suspended speech request cannot recreate private caches after purge.

Every request entering a profile lock rechecks profile existence after acquiring
it. A request authenticated before deletion but resumed afterward receives 401
before writing files or state. Coordination still requires a single process and
event loop; multiple Uvicorn workers remain unsupported.

## Verification

The full offline backend suite passes: **308 tests**, with five real symlink
tests skipped because this Windows host denies symlink creation. Five separate
portable Windows reparse-point cases pass. New coverage includes cancellation
at lock handoff, 1,000 sequential identities without retained locks, generation
TTL boundaries, startup cleanup, stale authentication after purge, and an hourly
sweep waiting for active synthesis. Ruff and whitespace checks pass. The existing
Starlette TestClient deprecation warning remains. No frontend code changed; no
browser or physical-device results are added by this task.

Two implementation agents had separate file ownership; an independent agent
reviewed the integration and reported no actionable findings. The coordinator
added the scheduled-sweep integration test after review. No live credits were
spent. Retry-rate refinements, PDFs and the other STATUS backlog items remain.
