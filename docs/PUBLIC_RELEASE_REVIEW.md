# Public release review ? 2026-10-31

Status: NOT CLEARED for public release. Repository remains private. No remote
changes, commit, push or history rewrite performed.

Completed: reviewed tracked paths and GitHub metadata; scanned 509 historical
local Git blobs for selected private-key/token patterns without printing values.
Two candidates in test_eval_compare.py and test_gnani.py remain unclassified.
This custom scan is not a dedicated secret scanner or a complete audit.
Five raw agent uploads removed from index, preserving local files; historical
copies remain. Added ignore rules, read-only CI token permissions, Dependabot
configuration and SECURITY.md. No application code changed.

npm audit: 10 alerts (8 moderate, 2 low), through PWA build dependencies.
Compatible audit fix did not resolve them or modify the lockfile. Forced PWA
downgrade requires compatibility review. Python pip-audit was installed locally
but auditing failed because PyPI timed out. Neither audit establishes safety.

Remaining before publication:
- Dedicated full-history secret scan, classify candidates, rotate any real keys.
- Retry Python audit; resolve/assess PWA advisories and verify build/browser flows.
- Review historical uploads/docs for personal information and media rights.
- MIT code license added after owner delegated the choice; landing artwork and
  video are explicitly excluded. Confirm media rights before making public.
- Verify collaborators, deploy keys, webhooks, Actions secrets/artifacts and refs.
- Enable secret scanning, push protection, Dependabot alerts, private reporting
  and branch protections where available. Private branch protection query returned
  403 due to plan; security_and_analysis metadata was null, not verified enabled.

Removing tracked files does not remove their history. Do not force push blindly.
No penetration test or complete application security review completed this pass.

Guidance:
https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories
https://docs.github.com/en/code-security/getting-started/quickstart-for-securing-your-repository
