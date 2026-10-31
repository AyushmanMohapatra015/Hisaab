# Security

Hisaab is a prototype undergoing acceptance testing. Only the latest main branch
receives fixes; no security audit or production readiness certification is claimed.

Report suspected vulnerabilities through this repository's GitHub Security tab
using **Report a vulnerability**, when private reporting is enabled. If that
option is unavailable, open an issue requesting a private contact without
including exploit details, credentials, recordings, or personal information.

Use fictional data and mock speech for testing. Do not test other people's
profiles, exhaust provider credits, or test deployed services without permission.

Never commit environment files, provider keys, profile tokens, recordings,
databases, signed media URLs, or backup archives. Rotate any exposed credential
immediately: deleting a file does not remove it from Git history.

For hosted use, review authentication, HTTPS, rate limits, persistent storage,
backups, retention, and the single-worker constraint in the deployment guide.
The demo access code is not a replacement for production access controls.
