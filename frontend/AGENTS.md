# Frontend ownership and safety

Agent 2's current assignment is documented in `docs/agents/AGENT2_PACKET.md`.
Its mandatory visual specification is `docs/agents/agent2/ART_DIRECTION.md`:
minimal navigation/copy, an original purposeful 3D ledger hero, restrained motion,
and explicit rejection of generic AI templates and unsupported marketing claims.
The coordinator may review/integrate changes in the primary checkout. Agent 2
must perform implementation in its assigned worktree, not the coordinator copy.

For Agent 2:

- Verify checkout root `D:/Gnani.ai_Project/data/worktrees/agent2` and branch
  `agent2/frontend-experience` before writing. Report a mismatch; do not switch
  the primary checkout's branch or discard changes to get unstuck.
- Own `frontend/**` and `docs/agents/agent2/**` only. Backend, shared docs,
  infrastructure, API contracts and other agents' outputs are read-only.
- Preserve explicit confirmation, current batch IDs, captions, Hindi strings,
  mock labels and private API/media handling. Do not fake successful writes.
- Use only your own dependencies, data and server processes. Reserved ports:
  5174 frontend, 8110 dev backend, 8111 browser tests. Coordinator 8000/8001
  processes and databases must remain untouched.
- Do not read actual `.env` secrets or copy them into frontend variables.
  Keep all speech tests offline with mock mode and zero live-call allowance.
- No global installs/security changes, destructive Git cleanup, force pushes,
  automatic main merges, public deployment or unlicensed copied design assets.
- Keep CSS and UI changes scoped so landing motion cannot break worker flows.
  Honor reduced motion and keep API/media out of service-worker caches.
- Run and report actual build/browser checks. Stage only owned source/report
  paths; do not use broad `git add .` or commit ignored artifacts/dependencies.
- Return `docs/agents/agent2/HANDOFF.md`; the coordinator reviews and integrates.
