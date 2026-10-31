# Local recovery drill — 2026-10-31

P1: verify recoverability before deployment. Synthetic data only; no application
source, financial behavior, provider integration or paid calls changed.

## Measured results

Used the packaged hisaab:phone-review image and the isolated practice volume
hisaab-fresh-review-20261031. Stopped its application before copying the whole
volume, including the ledger, recordings, media-signing material and usage.db.
This was an offline full-volume copy, not a raw copy of an active WAL database.

Set a synthetic usage marker of seven in this isolated mock volume before backup.
This marker represents no actual requests. The real six-attempt accounting under
data/live-check was neither opened nor changed. All review services enforce mock
speech and zero live allowance.

- Archived 15 files with a per-file SHA256 manifest.
- Archive SHA256: d0e62e89cd53f56bb920ad9881a6bd0c079730a84384b7ca0b627d61a71ff888.
- Restored to a separate empty named volume, hisaab-restored-review-20261031.
- All 15 restored file hashes matched before application startup.
- Both SQLite databases returned integrity_check=ok.
- The usage marker remained seven after restoration and app startup.
- The same synthetic profile token authenticated on the restored application.
- Original/restored owned JSON exports matched; two entries, INR 300 remaining.
- The ledger's hash-chain integrity endpoint returned OK.
- Original recording URLs returned WAV audio after restoration.
- The restored application produced an actual native PDF.
- A deliberately modified archive failed checksum verification.
- Restoring over the populated destination was rejected before restore writes.

Original practice service was restarted. Recovery checks used localhost port
8026; that temporary restored service is stopped after the drill. No original
volume was overwritten or deleted. Private artifacts and helper scripts remain
Git-ignored under data/recovery-review-20261031/; never publish this archive or
profile tokens. The helper is a bounded local drill, not a production backup tool.

## Operational limits

This demonstrates local recovery of the tested snapshot. It does not establish
scheduled backups, off-device storage, encryption, disaster recovery duration,
Render snapshots, cloud permissions or recovery from every failure type.

Production operations must follow docs/BACKUP_RECOVERY.md. In particular, restoring
an older usage.db must never grant a new call allowance. Old snapshots may contain
previously deleted profiles or expired audio: do not reopen restored data to users
before reconciling deletion requests and running the retention sweep.
