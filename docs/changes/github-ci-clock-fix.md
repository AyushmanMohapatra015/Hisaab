# GitHub backend CI timing failure — 2026-10-31

The push of f1fa6af succeeded. GitHub run 41195060806 failed its backend job;
frontend passed. Backend reported one failed test and 752 passes on Linux.

test_bilingual_metadata_preserves_confirmation_and_exposes_void_target compares
complete ledger responses before/after preparing removal. The financial records
matched, but expiring signed audio URLs were generated across a wall-clock second:
their expires/signature query values legitimately differed.

Freeze only app.api.media's clock reference inside this one test, using a local
SimpleNamespace patched by pytest. The full equality assertion remains intact,
including nested sources. The shared Python time module, application source,
signature checking, financial logic and other expiry tests remain unchanged.

The separate Windows focused-test failure uses an already known Temp directory
permission issue. All 31 focused tests pass with a workspace-local --basetemp.
Keep that flag on local focused runs as well as the full backend command.

Ruff, offline smoke and diff checks pass. A follow-up commit/push is required to
rerun GitHub against the test fix; no history rewrite or force push is needed.
Local full-suite result is recorded in docs/STATUS.md. No paid speech calls.
