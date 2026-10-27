# Agent 2: public landing page and dependable phone frontend

## Mission and working location

Build Hisaab's polished, animated public landing page and improve the structure, accessibility and interaction reliability of the existing worker frontend. Deliver functioning code and verified browser flows. Do not stop at mockups or a plan.

You are a filesystem-capable implementation agent. You have a dedicated checkout:

- **Working directory:** `D:/Gnani.ai_Project/data/worktrees/agent2`
- **Branch:** `agent2/frontend-experience`
- **Starting commit:** `f041dde` (`feat: expire stored recordings while preserving ledger history`)
- **Coordinator checkout:** `D:/Gnani.ai_Project` — read-only to you.

Open the dedicated directory as your project/workspace. Before editing, verify `git rev-parse --show-toplevel`, `git branch --show-current` and `git status --short`. The top-level path must resolve to the dedicated checkout and the branch must match. Stop dependent writes and report a mismatch rather than guessing or checking out branches in the coordinator's directory.

Read this packet, root `AGENTS.md`, `frontend/AGENTS.md`, the build brief, README and `docs/STATUS.md`. Current Git history is authoritative where old prose incorrectly says there have been no commits. Read frontend source/tests and backend API responses before refactoring the consumer.

**Mandatory visual brief:** read `docs/agents/agent2/ART_DIRECTION.md` before
planning or implementation. The user requires an original, animated, minimal,
easy-to-navigate professional site with concise copy and a purposeful 3D treatment.
The art-direction document supplies specific composition, motion, copy limits and
rejection criteria; it supersedes earlier vague aesthetic suggestions here.

## Non-negotiable boundaries

You may edit:

- `frontend/**`, including its package manifest/lockfile, Vite/PWA config, entry pages, assets, components, styles and focused tests.
- Your reports in `docs/agents/agent2/**`.
- Disposable artifacts inside **your checkout's** ignored `data/` directory.

You must not edit:

- `backend/**`, `eval/**`, `scripts/**`, Docker/Compose/CI, root dependencies or `.env.example`.
- Root working agreement, shared STATUS/DECISIONS/README, other agents' packets, responses or snapshots.
- The coordinator checkout, existing Docker volumes, other worktrees, real recordings or credentials.

If a backend or shared configuration change is needed, provide a narrow proposed patch under your handoff directory and explain why. Continue independent frontend work. The coordinator applies/reviews shared changes.

Do not reset, clean, stash, rebase or discard another person's work. Do not run recursive deletes, prune worktrees or change global Git/system security configuration. No force pushes, merging into main, public deployments or provider-credit spending. Commit only your owned paths after checks; do not use `git add .` or `git add -A`. Leave coordinator-provided task documents unmodified unless specifically owned by you.

Keep `GNANI_MOCK=1`, `CREDIT_CALL_BUDGET=0`, Hindi/Hinglish and the existing API endpoints. No Odia, Evon, external AI provider, replacement backend, authentication redesign or fabricated results.

## Product and design direction

Hisaab is a voice wage ledger for daily-wage workers. The defining interaction is speaking about work/payment, hearing the interpretation, checking it, then explicitly confirming. The public page explains this story; the app makes the actual task easy.

The user asked for a visually impressive, animated landing page inspired by `https://motionsites.ai/`. Use it as inspiration for composition and motion, not as a source of copied proprietary templates or assets. Create an original product-specific design. Start from the existing navy, amber and warm-ivory identity and improve typography, spacing and illustration deliberately.

The concept: **spoken words become a checked wage record**. Build one bespoke 3D ledger/wage-slip object, preferably with lightweight CSS perspective and layered DOM/SVG, to tell that story. Preserve a complete flat/static presentation for phones or reduced motion. Avoid a generic neon AI orb, fake logos/testimonials, invented usage counts, unsupported accuracy claims or heavy 3D effects that add little meaning.

The worker app remains Hindi-first, readable and usable on a budget Android phone. Make the public narrative understandable to judges and visitors with a thoughtful English/Hindi presentation, without implementing another app language. Centralize app strings in `strings.hi.ts`; keep landing copy in its own resource file.

## Milestone 1 — baseline and design contract

1. Record the exact base commit and pre-existing task-document files in your handoff notes. Do not claim they are your application changes.
2. Install dependencies in this checkout. Create your own `.venv` and editable backend install for local mock tests; never reuse the coordinator's editable install because it points at another source tree. Use `npm ci` for the existing frontend baseline.
3. Run the existing build and browser checks on isolated ports/data. Report environment blockers honestly; do not downgrade tests to get a green result.
4. Publish `docs/agents/agent2/PLAN.md` with the visual concept, page structure, routing/PWA approach, component boundaries, intended motion, dependencies and test plan. Then implement without waiting for aesthetic approval on routine choices.

## Milestone 2 — public landing page

Build a responsive, original landing page with:

- A strong hero with Hisaab branding, **बोल दो, हिसाब पक्का।**, a concise explanation and clear open-app/demo actions.
- A lightweight animated synthetic product demonstration: spoken sentence -> extracted work/payment -> user confirmation -> updated balance. It must be explicitly labelled illustrative/scripted; it is not a live speech accuracy claim.
- An engaging, readable explanation of the problem and the worker-controlled record.
- A three-step product walkthrough with actual-like UI, where no sample entry appears saved until its scripted confirmation step.
- Trust/privacy content: explicit confirmation, private records, visible corrections and honest supporting-record limitations.
- A closing call to open the app. Include a demo-video/results region only if real content is available; otherwise omit it or clearly label it as pending. Do not build a fake play button or fake metric tiles.

The landing page must be useful without animation and must not call `/api/profile`, request microphone access or spend credits just because a visitor opened it. A simulated demo should remain local and never silently write real ledger data.

Motion should explain state through one purposeful hero sequence and subtle control/section transitions, following ART_DIRECTION.md. Avoid scroll hijacking, whole-page parallax, hidden essential content, mandatory autoplay audio/video, flashing effects, permanent GPU loops and moving confirmation controls. Honor `prefers-reduced-motion` with an equivalent static presentation. Pause nonessential animation when hidden or offscreen.

## Milestone 3 — route separation compatible with the current server

Target these URLs:

- `/`: public landing page.
- `/app/`: worker application; a refresh/direct link must work after the production build.

**Important:** the current backend serves `frontend/dist` through FastAPI/Starlette `StaticFiles(html=True)`. It does not have a general SPA history fallback. Do not assume a client router alone will make `/app/` refresh work.

A suitable frontend-only approach is a Vite multi-page build with `frontend/index.html` and `frontend/app/index.html`, explicit build inputs, and a real `dist/app/index.html`. You may choose another frontend-only approach only if you prove it works with the unchanged backend. Avoid arbitrary nested history routes the server cannot serve.

Read Vite's official multi-page build documentation and the PWA plugin's official manifest/scope documentation before configuring. Ensure `/api/` and `/media/` requests never become cached HTML or a navigation fallback. Verify asset URLs from both entry pages.

The app's own brand/navigation should lead back into the app where appropriate. Configure the installed experience to open the worker application and examine manifest start URL/scope and service-worker update behaviour. No service worker may cache bearer-authenticated API responses or private media. The landing and worker pages must not create competing registrations or stale mixed entry points.

## Milestone 4 — worker app component structure and interactions

Refactor the current large `main.tsx` into readable boundaries where this improves maintenance: app bootstrap, worker screens, reply/confirmation sheet, recorder controller/hook, API/types and shared design tokens. Avoid a broad framework migration or unnecessary state-management library.

Preserve and verify:

- Profile/access-code onboarding, token persistence and the `hisaab-token` key.
- Employer balances, ledger entries, original recording replay, confirmed voids, export, integrity check and explicit full-data deletion.
- Captioned responses, retry, visible loading/error/offline states and strict mock-mode labelling.
- Existing request bodies and the meaning of `ANSWERED`, `NEEDS_CLARIFICATION`, `AWAITING_CONFIRM`, `COMMITTED`, `REJECTED` and `ERROR`.
- No apparent save success until the backend says `COMMITTED`.
- If future responses include optional `confirm_stage`/reason metadata, display an appropriate label defensively without requiring it. Submit only the current response's batch ID. The backend owns stage transitions and token rotation; do not implement financial gates in the browser.

Repair frontend lifecycle hazards encountered during refactoring with focused tests: stop/release microphone tracks and timers on errors/unmount/navigation; do not upload a recording just because a component was unmounted; prevent duplicate starts/submissions; and prevent delayed autoplay/mic callbacks from acting on a dismissed or newer turn. Recording stays capped at 25 seconds, with a four-second confirmation listen where enabled and appropriate. Keep visible buttons usable if autoplay/mic permission is denied. Tests of recorder mocks do not establish physical phone behaviour.

The landing demo must not import/initialize recorder services or worker-only functionality just to animate a waveform.

## Milestone 5 — accessibility, fonts, assets and performance

- App text at least 18 px and actionable controls at least 56 px in the primary worker flow; design phone layouts down to 320 CSS px without horizontal scrolling.
- Clear keyboard focus, semantic headings/landmarks, accessible labels, meaningful button names, caption/status announcements and appropriate focus management for sheets/dialogs.
- Sufficient text/control contrast; neither amount meaning nor success/error relies on colour alone. Ensure Hindi text and conjuncts render properly with the selected font.
- Prefer self-hosted licensed assets/fonts. Include font/asset licences and attribution where required. Do not add third-party trackers, external font/CDN requests or private/user-identifying imagery.
- Keep the worker route's initial required JavaScript under the brief's 250 KB gzip budget, counting shared chunks once. Target landing initial JS at or below 150 KB gzip; report actual route totals rather than only the smallest entry chunk.
- Prefer CSS/SVG and native browser tools. A small justified motion dependency is allowed; pin it through the lockfile, use official docs, document its cost and avoid adding multiple animation/3D/UI libraries. No videos or large canvas backgrounds are required.
- Build target remains Chrome 100+. Graceful static behaviour is preferable to breaking an older phone for an optional visual effect.

## Milestone 6 — browser and production-route tests

Preserve the substance of the existing two desktop/phone worker tests. Update the entry URL to `/app/` and improve selectors if required; do not remove assertions around pre-confirmation absence of entries, balance changes, undo, export, integrity or deletion to accommodate a visual refactor.

Add meaningful checks for:

1. Landing loads on phone and desktop; its CTA opens the real worker route.
2. Opening the landing creates no profile, recording, microphone prompt or ledger mutation.
3. Direct `/app/` load and refresh work against the compiled production frontend served by the unchanged backend.
4. Reduced-motion mode retains all essential content and controls; keyboard users can reach the CTA and worker confirmation actions.
5. No horizontal overflow at 320, 393 and a desktop viewport. Confirm sheet/buttons remain visible and tappable when content is long.
6. Failed API/autoplay/mic cases have usable captions/buttons; a stale callback or repeated click cannot submit a different/old batch silently.
7. PWA assets/manifest resolve, app scope/start URL are intentional, and API/media remain outside service-worker caches/navigation fallbacks.

Mock speech/provider calls. Use isolated storage and data. Record screenshots of landing and worker confirmation at phone/desktop sizes, with synthetic content only, inside your ignored artifacts folder. Capture reduced-motion output too. Inspect them yourself; screenshot generation alone is not visual verification.

Run production build, appropriate frontend checks/browser tests and existing backend suite once integration is complete. A frontend-only change must not rewrite tests or backend policy just to preserve a convenient UI flow.

## Local environment and port reservation

Coordinator preview: port 8000. Coordinator browser checks: port 8001. Do not stop or reuse those processes.

Reserve for your own checkout:

- Frontend dev server: **5174**.
- Mock backend for dev: **8110**.
- Mock backend for browser checks: **8111**.

The current Vite proxy and Playwright config use coordinator ports. Introduce local configuration overrides within your owned frontend config (for example `HISAAB_BACKEND_URL` and `HISAAB_E2E_PORT`) or equivalent documented isolated settings before starting servers. Keep useful defaults for the coordinator; do not assume its port is free. Keep Playwright `reuseExistingServer` false for the isolated test instance and start it from your checkout root.

For dev backend, use environment variables pointing into your worktree's `data/agent2-dev/`; do not reuse the root preview database. Playwright gets another distinct local directory. Record processes/ports you start and shut down only your own helpers when finished. Do not start visible GUI windows for background services.

This host's Windows sandbox provisioning is currently broken. If your execution tool has the same failure, use its ordinary permission/escalation mechanism; do not disable security controls. An exact-path per-command Git trust declaration may be required for the assigned worktree. Never add a wildcard safe-directory exception.

## Completion and handoff

Deliver working source and small coherent commits on your assigned branch, after tests. Do not merge or push without a separate explicit instruction. Do not claim a command ran if it was blocked.

Write `docs/agents/agent2/HANDOFF.md` containing:

- Baseline and final commit IDs; files changed; concise resulting behaviour.
- Design decisions, references, dependencies, licences and component/routing/PWA structure.
- Exact commands and actual outcomes for build, browser checks and backend compatibility.
- Screenshots and their artifact paths; route-specific gzip totals; accessibility/reduced-motion observations.
- Any required coordinator/backend follow-up, unresolved risks and actual physical-device tests still pending.

Definition of done: the landing page is polished and original, both built entry routes work, the existing ledger journey remains safe and functional, added motion is optional, tests pass, and the coordinator can review/integrate the branch without recovering overwritten work.

If a shared-file change is indispensable, supply it as a proposal and clearly identify the blocker; finish independent work. Do not silently expand permissions or leave an impressive mockup disconnected from the working app.
