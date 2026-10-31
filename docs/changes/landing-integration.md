# Notebook landing integration — 2026-10-30

## Changes

Integrated the human-reviewed Agent 1 notebook prototype and coordinator polish
into frontend/src/landing/ using the existing React/Vite multi-entry build.
Preserved root legacy-worker retirement, separate /app/ worker entry, its PWA
registration, dependencies and lockfile. Removed obsolete CSS-ledger hero,
reveal hook and token stylesheet; nothing imports them after the replacement.

Public assets: frontend/public/landing/hero-poster.webp (12,390 bytes) and
hero-motion.mp4 (1,675,225 bytes). Provenance is recorded in that folder's
ASSETS.md. Originals retained under ignored data/. Video watermark and known
corner deformation remain. No watermark removal or paid generation occurred.

External Agent 1 authored the initial standalone code; coordinator corrected
mobile/motion behavior and content, optimized the poster, integrated existing
entry points and updated safety tests. Original responses remain preserved.

## Verification

- npm run build passes: TypeScript, both HTML entries and worker PWA generation.
- 56 distinct desktop/phone Playwright cases pass across hisaab, landing safety,
  keypad, statements, session safety and staged warnings. Initial run: 54 pass,
  two fail due to a corrupted middle-dot in a new test label. Corrected label;
  both cases pass on focused rerun. No claim of one clean 56-case run.
- Includes real landing-to-worker navigation, no landing profile/API mutation,
  explicit illustrative confirmation, coarse-pointer opt-in playback, reduced
  motion, media failure, keyboard skip, narrow layout and service worker isolation.
- /app/ retains offline shell with no API/media response caching; former root
  Hisaab service worker is retired on landing visit.
- Captured actual integrated desktop/phone screenshots and inspected desktop
  composition. Additional direct navigation checks at 393/1440px reach the worker
  welcome screen, with API health confirming mock mode.
- Worker source, API helper, PWA helper/config and dependency lockfile have no diff.

Tests run on production build with isolated mock data and CREDIT_CALL_BUDGET=0.
Windows asyncio emitted connection-reset diagnostics when browser media requests
were cancelled; they did not fail the completed checks. One ad-hoc screenshot
check had a shell-encoding-corrupted Hindi selector; rerun using a locale-independent
selector passed. No application code change was needed for that diagnostic.

Physical Android, screen-reader testing, real mobile network and low-end seek
performance remain human validation tasks. These checks do not establish live
speech accuracy or final animation quality.

## Local review

Integrated app: http://127.0.0.1:8018/ ; worker: /app/ .
This process explicitly uses mock mode and separate data/landing-local-preview/.
To restart from D:\Gnani.ai_Project in PowerShell:

```powershell
$env:GNANI_MOCK='1'
$env:CREDIT_CALL_BUDGET='0'
$env:DEMO_ACCESS_CODE=''
$env:DATA_DIR='./data/landing-local-preview'
$env:DB_URL='sqlite:///./data/landing-local-preview/app.db'
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8018 --no-access-log
```

The prior isolated 5183 preview is no longer the authoritative integrated app.
No .env edits, production data access, live provider calls, deployment, commit,
push, billing setup or purchases were performed.
