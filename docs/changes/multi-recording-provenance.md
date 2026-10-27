# Multi-recording provenance

Implemented 2026-10-27, following balance-query clarification in `5bbad08`.

An entry completed through several voice turns now retains the first statement
as its primary recording and an ordered list of all accepted clarification
recordings. A spoken yes is attached as `CONFIRMATION`; button confirmation is
recorded in the audit log. Work and payment entries saved together share the
same source list. Voice undo has its own statement and confirmation sources.
No ledger entry is created before explicit confirmation.

## Storage and upgrade

- `utterances.original_filename` stores the basename independently of parser
  output, so transcript parsing no longer destroys retry metadata.
- `entry_sources` stores ordered entry/utterance links, roles and audio hashes.
  Source ownership, hash, order and uniqueness are validated before writes in
  the confirmation transaction. Failed validation rolls back the entire batch.
- Startup adds the nullable filename column to an older SQLite database and
  recovers a filename only when the old metadata still contains one. It links
  only the entry's actual existing utterance reference with role `LEGACY` when
  worker ownership and the audio hash match. Earlier clarification recordings
  cannot be reconstructed. Older incomplete clarification state asks the user
  to repeat instead of inventing its sources.
- Historical entry columns, canonical hash input and existing hashes are
  unchanged. This migration is additive and idempotent. Back up the database
  before upgrading a deployed instance; use the normal startup path to migrate.

## Lifecycle and privacy

Accepted sources become `COMMITTED` together. Rejected, replaced or expired
pending batches reject their contributing recordings; invalid clarification
answers are excluded. Existing committed sources are never downgraded by this
cleanup. An expired batch is cleaned when its state is next read.

Retry is limited to the latest uploaded failed recording for a profile. SQLite
insertion order handles equal timestamps, preventing an older retry from
replacing a newer conversation. Filenames normalize both Windows and Unix path
separators and are metadata, never storage paths.

The authenticated ledger response adds `sources` with signed playback links
when audio remains. JSON export adds owner-only utterance metadata and source
links, without storage paths or authentication secrets. Retention removes
recording files while retaining source hashes and transcripts. Full-profile
deletion also removes the new links.

## Verification and limits

238 backend tests pass, including 20 provenance cases covering independent
upload IDs, identical bytes, several field clarifications, voice yes/no/undo,
abandonment, restart, retention, purge, cross-profile isolation, invalid-source
rollback, retry ordering and upgrade from the previous schema. The migration
test compares every historical entry field and the chain head before/after and
checks a second startup.

The original primary audio hash remains part of the financial hash chain. The
new secondary source links, transcripts, filenames and audit metadata are not
cryptographically bound into that chain. Integrity `OK` verifies the existing
entry chain; it does not certify secondary-source authenticity or legal proof.
Full transcript-to-number grounding remains a separate implementation task.
The frontend still plays the primary clip; a full multi-clip UI is future work.
No live provider calls or real-device measurements were used for these tests.

The existing Docker preview needs `docker compose up -d --build` to load this
source change. The external frontend-agent checkout remains separate.
