# Landing page and worker-session integration

P0 frontend integration, 2026-10-27.

Reviewed and integrated external branch `agent2/frontend-experience` from base
`f041dde` through actual tip `dd061de`. Applied frontend changes and copied its
PLAN/HANDOFF reports. The separate worktree and newer backend were preserved.
The original handoff lists an older tip and baseline-only backend results; Git
history and the coordinator checks below are authoritative for this integration.

## Result and review fixes

- `/` serves the public ivory/navy/amber landing page and original CSS 3D wage
  slip. `/app/` serves the Hindi worker ledger. Both are real build entries, so
  direct links and reloads work with the existing FastAPI static server.
- The illustrative example advances to a confirmation choice and waits. Yes
  shows its saved state; No discards it. Replay, manual advance, reduced-motion
  review and visibility pause/resume work. It creates no profile and calls no
  API or microphone. The hero identifies daily-wage workers explicitly.
- The PWA registers only from the worker app, scoped to `/app/`. Either entry
  retires Hisaab's older root-scoped worker without unregistering unrelated
  workers. Only static assets are precached; API/media responses stay outside
  caches. The offline shell does not queue offline financial transactions.
- Coordinator ports remain 5173/8001 and browser data stays in `data/e2e`, with
  explicit overrides available. External Agent 2 keeps its isolated ports/data.

Review corrected automatic progression past confirmation, a dead No button,
offscreen timers that never resumed, reduced-motion scrolling, hidden example
controls, screenshot reveal/scroll artifacts and a mutation test that observed
requests only after page load.

A separate agent implemented worker lifecycle fixes; the coordinator reviewed
and verified them. Deletion, unmount and session expiry stop/discard capture,
microphone tracks, timers and playback; abort private requests; clear private
UI; and ignore stale replies. Permission granted after cancellation is released.
A late old-token 401 cannot clear a newer token. Worker-visible expiry text comes
from `strings.hi.ts`.

The previous provenance task's API wiring in `backend/app/main.py` was present
locally but omitted from commit `10a97d1`. It is preserved and needs its own
follow-up commit before committing this frontend integration.

## Verification

- Locked dependency installation and TypeScript/Vite/PWA production build pass.
- `npx playwright test`: **37 passed**: **30 functional cases** across desktop
  Chrome and Pixel 5-sized emulation, plus **7 screenshot capture cases** covering
  desktop, 393px, 320px and reduced motion. Capture success is not visual-diff
  approval; fresh desktop landing, 320px landing and worker confirmation images
  were inspected separately. Regenerate ignored `data/screenshots/` artifacts
  using `frontend/e2e/screenshots.spec.ts`.
- All **238 backend tests pass** against the latest coordinator source. Ruff
  passes for backend/scripts/evaluation. No live provider calls were made.
- Initial JavaScript: landing **73.00 KB gzip** (entry + shared chunk); worker
  **78.94 KB gzip** including dynamically loaded Workbox registration. Landing
  CSS is **3.70 KB gzip**; worker CSS is **1.81 KB gzip**.

These checks do not measure physical Android, 4G, live speech accuracy or user
impact. System-font, Android icon/install and final device/accessibility work
remain. npm reported a deprecation notice for locked build dependency `glob@11`;
a full dependency audit/upgrade was not part of this task.

## Preview

The integrated production build is also previewed locally at
`http://127.0.0.1:8002/` and `/app/` with separate `data/integration-preview`
storage, mock mode and zero live attempts. It does not replace the Docker preview.

`npm run dev` in `frontend` serves `/` and `/app/` on port 5173 and proxies the
backend at 8000 unless `HISAAB_BACKEND_URL` overrides it. The Docker preview needs
`docker compose up -d --build` to include these changes. Keep one server worker,
mock mode and zero live-attempt allowance. No public deployment, Git commit/push
or provider-credit spend was performed.
