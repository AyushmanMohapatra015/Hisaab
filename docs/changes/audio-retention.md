# Recording retention — 2026-10-26

P0 privacy lifecycle: `AUDIO_RETENTION_DAYS` now controls automatic removal of original and converted utterance recordings. Cleanup runs on startup and hourly thereafter. Creation time, not mutable file modification time, determines expiry. A running server can retain a recording for up to one extra sweep interval.

The service only removes the exact original/converted filenames inside the recording's own profile audio directory. External paths, cross-profile paths and symbolic links are skipped. Missing files are handled idempotently. A failed filesystem/database sweep logs a generic event without paths or transcripts and is retried on a later sweep.

The utterance's audio path is cleared after deletion; hashes, transcripts, ledger entries and integrity history remain. Retry after expiry returns a Hindi request to speak again, with `audio_expired` and no provider call. Full-profile deletion continues to remove all profile data.

This change covers source/converted recordings. Generated TTS caches, transcript-retention policy and larger-scale/background-job tuning are separate follow-ups. Cleanup uses the supported single-server process and a SQLite write transaction; consider batching for larger deployments.
