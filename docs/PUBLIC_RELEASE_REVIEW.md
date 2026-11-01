# Public repository review ? 2026-11-02

Decision: keep private for now. No history rewrite, dependency merge, or
visibility change was performed.

History and access
==================

- Gitleaks 8.30.1 from its official release was SHA-256 verified and scanned
  47 reachable commits (~2.81 MB) with redaction: no leaks found.
- A separate pattern/path scan covered 535 reachable blobs including PR branches.
  No private-key block, GitHub/AWS/OpenAI token format, committed database,
  recording or private .env file was found.
- The earlier gnani_api_key hits are assignments in test modules, not a
  recognized provider token format. Literal lengths were 0?21 characters;
  some explicitly say test/mock. This does not prove all strings harmless.
- Old raw agent responses remain in historical commits. Other matches were
  code decorator lookalikes, a public package maintainer email, one local
  Windows path example and a signed-URL test fixture. Pattern scans do not
  replace a full manual privacy review.
- GitHub metadata: one collaborator (owner), zero webhooks, deploy keys,
  Actions secrets, variables or artifacts; main plus eight Dependabot branches.
- Dependabot vulnerability alerts were enabled; after GitHub indexed the lockfile,
  three alerts opened: minimatch (medium), glob (medium), deepmerge (low).
  GitHub rejected secret scanning/push protection on this private plan (422).
  Branch protection likewise needs eligible plan or visibility.

Dependencies
============

- pip-audit against OSV checked 62 installed Python distributions: zero known
  vulnerabilities. Native WeasyPrint is absent locally; deployed dependency
  resolution must be checked separately.
- npm audit: 10 findings (8 moderate, 2 low) in the PWA/Workbox build chain.
  Production-only audit found zero findings. Build tooling still needs care.
- Compatible npm audit fix made no changes. Read-only audit of PR #5's PWA 2.0
  lockfile still found the same 10. Do not force a breaking 1.1 downgrade.

Dependabot PRs reviewed individually
====================================

| PR | Change | Disposition |
| --- | --- | --- |
| #1 | setup-node 4 to 7 | CI green; optional after release-note review. |
| #2 | setup-python 5 to 7 | CI green; optional after release-note review. |
| #3 | checkout 4 to 7 | CI green; optional after release-note review. |
| #4 | WeasyPrint allowed <70 to <71 | CI green; defer until native PDF rendering/download passes. |
| #5 | vite-plugin-pwa 1.3 to 2.0 | CI green; 10 audit findings remain; defer for service-worker/browser review. |
| #6 | Vite 7 to 8 | CI green; defer for browser/PWA checks and coordinated #7 review. |
| #7 | React Vite plugin 5 to 6 | Frontend CI fails: plugin 6 requires Vite 8; do not merge alone. |
| #8 | TypeScript 5 to 7 | CI green; optional major compiler update after type/browser checks. |

No PR was merged, approved or closed. CI green does not establish native PDF
or physical-phone behavior.

Media and remaining gates
=========================

The poster is a delivery copy of owner-supplied notebook artwork. The video is
an owner-supplied Gemini export with visible watermark. Both are excluded from
the MIT code license. Google's general terms say it does not claim ownership
of original generated content; that does not establish a transferable license
for these exact files. Owner must confirm the artwork source and generation
service/account terms before publication; preserve watermark and provenance.

Before making public: confirm media rights; assess 10 build advisories; manually
check old uploads/docs for private content beyond pattern matches; verify GitHub
security settings and branch protection when eligible; complete app, speech,
phone and deployment acceptance in docs/REMAINING_HUMAN_TASKS.md. Rotate any
real exposed credential before considering history changes. Do not force-push
merely to hide old agent files.

Sources:
https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories
https://docs.github.com/en/code-security/getting-started/quickstart-for-securing-your-repository
https://policies.google.com/terms
https://support.google.com/gemini/answer/17405358
