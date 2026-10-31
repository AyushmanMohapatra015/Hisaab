# Backup and recovery

Deployment is deferred at the owner's request. Local synthetic recovery has
passed; see [measured drill](changes/local-recovery-drill.md). Production backup
automation and off-device storage are still pending.

## What must be preserved

Back up the entire configured DATA_DIR together with the configured SQLite
database. The database may be outside DATA_DIR in a custom installation: verify
both locations first. Include usage.db, profile recordings, generated audio and
media-signing material. A database-only backup cannot recover its missing media.
Keep the same internal data path when restoring, because stored recording paths
can be absolute.

Settings JSON and monthly PDF/PNG are useful exports, not complete service
backups. Keep server configuration and secret recovery information separately
in private storage; never put a provider key, access code, bearer token or data
archive in Git. The database and backup already contain private profile data.

## Take a consistent offline snapshot

1. Record the application image/version, data mount and database location.
2. Stop every application worker and other writer using those files. Pause jobs
   that delete media. Verify they stopped before copying. Do not delete the volume.
3. With the source mounted read-only, copy the complete data tree to a new backup
   destination, including any SQLite WAL/journal files that still exist. Preserve
   file times so a restore does not make expired cached speech appear newly made.
   If any database is outside the data tree, snapshot it while writers remain
   stopped and include it in the same backup set.
4. Record per-file hashes, sizes, snapshot time and application version. Verify
   the copy before restarting the source service. Restrict archive access.
5. Maintain an encrypted copy outside the application's own disk. Choose storage
   and a deletion schedule before hosting; do not infer that a mounted disk is a
   backup. Copying an active SQLite main file alone can omit committed WAL data.

An online backup needs a different coordinated database/media strategy; this
runbook does not authorize an uncoordinated live file copy.

## Restore into isolation first

1. Leave the original volume intact. Create a separate empty restore destination.
2. Validate the archive and every hash before restoring. Refuse absolute/traversal
   paths, links and unexpected archive types. Do not extract an untrusted archive.
   Never restore over an existing directory as a shortcut.
3. Restore all data and original file times. Use the intended non-root application
   user and narrow permissions; do not apply blanket chmod 777.
4. Check SQLite integrity for the ledger and usage databases before app startup.
5. Start only in mock mode with CREDIT_CALL_BUDGET=0, without a provider key. Keep
   the app inaccessible publicly. Reconcile deleted profiles, expired recordings
   and deletion requests since the backup; startup retention is not a substitute
   for reconciling a full-profile deletion that occurred after the snapshot.
6. Verify the same synthetic profile can authenticate, exact balances and entry
   counts match, owned exports match, the chain check is OK, retained audio plays
   and a native PDF downloads. Check a confirmed VOID if that snapshot contains one.
7. Confirm cumulative usage did not decrease. Before any future live activation,
   preserve at least the highest known spent count across the old volume,
   surviving accounting and provider evidence. If the total is uncertain, keep
   live calls disabled until it is reconciled. A restore never authorizes calls.
8. Plan and approve cutover separately, while both copies are stopped. Keep a
   rollback path. Do not run two application workers against the same SQLite data.

Backups can resurrect deleted information. Their retention/deletion policy must
cover full-profile erasure and audio expiry, including encrypted off-device copies.
The local drill does not claim these production operational controls are automated.
