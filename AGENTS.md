# Hisaab working agreement

The build brief is the source of truth. Read `docs/STATUS.md` before continuing.

1. Read the relevant docs.gnani.ai page before each integration. Never invent a field. Log documentation and measured behaviour separately in `docs/api-findings.md`.
2. No secrets in Git. Only `.env.example`. Use synthetic fixtures only.
3. Small commits; run tests before each commit. Write number-parser and ledger tests first.
4. Every worker-facing sentence comes from a template. No generated prose goes to workers.
5. Map work to P0/P1/P2; apply the brief's schedule cut lines when needed.
6. Keep `docs/DECISIONS.md` and `docs/STATUS.md` current, including human blockers, risks and credits.
7. Mock mode and caches in development. Never loop over live speech calls without a cap.
8. Never silently commit a misheard amount. Explicit confirmation precedes every ledger write, including voids.
9. Ask the human for HUMAN tasks or decision gates; continue independent implementation.
