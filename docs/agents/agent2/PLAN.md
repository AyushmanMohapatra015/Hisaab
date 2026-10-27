# Agent 2 Implementation Plan: Hisaab Landing & App Experience

## 1. Executive Summary & Visual Hierarchy

In accordance with `docs/agents/agent2/ART_DIRECTION.md` and `docs/agents/AGENT2_PACKET.md`, this plan details the design and implementation of Hisaab's public landing page and restructured worker frontend.

### Visual Concept & Hierarchy
- **Core Concept**: *Spoken words become a verified wage record*.
- **Identity Palette**: Deep Navy (`#122c4d`, `#142d4b`), Warm Ivory paper (`#f5f2eb`, `#fff8e6`), Amber confirmation accent (`#e8a522`, `#ffd575`), and Ink Gray (`#52616b`).
- **Composition**: Centered on an editorial/product aesthetic with disciplined whitespace (max container width 1180px), generous typography, and high contrast.
- **Hero Object**: A bespoke, lightweight 3D wage slip/ledger constructed purely with CSS 3D transforms (`perspective`, `rotateY`, `rotateX`, and multi-layered paper cards in DOM/SVG) without bulky WebGL/canvas dependencies.
- **Section Flow** (strictly limited to 4 sections):
  1. **Hero**: Product identity, definitive Hindi headline (**बोल दो, हिसाब पक्का।**), concise English supporting sentence, primary CTA (`/app/`), secondary action (scroll/advance example), and the animated 3D ledger object.
  2. **How It Works**: A single connected 3-step sequence: Speak -> Check -> Save.
  3. **Trust & Privacy**: Three factual commitments (Explicit confirmation, Private by default, Visible corrections) and a clear disclaimer on supporting records.
  4. **Footer & Action**: Direct link to open the app, worker-oriented note, and minimal attribution.

### What Was Deliberately Removed & Excluded
- **No Generic AI Templates**: No glowing neon orbs, floating geometric shapes, spinning coins, or stock mobile mockups.
- **No Unverifiable Marketing Claims**: No fake user metrics, fabricated testimonials, partner logos, or claims of legal certification / bank-grade security.
- **No Invasive Motion**: No scroll hijacking, whole-page parallax, custom cursor trails, or magnetic buttons.
- **No SaaS Clutter**: Omitted pricing tiers, comparison matrices, blogs, and bloated FAQs.
- **Zero Landing Side-Effects**: The landing page never invokes `/api/profile`, never requests microphone access, and performs no real ledger mutations.

---

## 2. Routing, Server Compatibility & PWA Strategy

### Multi-Page Vite Configuration
The production backend serves static files via Starlette/FastAPI's `StaticFiles(directory="frontend/dist", html=True)` without an SPA rewrite fallback for arbitrary paths.
- **Landing Route (`/`)**: Served from `dist/index.html`.
- **Worker App Route (`/app/`)**: Served from `dist/app/index.html`.
- **Vite Rollup Input**:
  - `main: resolve(__dirname, 'index.html')`
  - `app: resolve(__dirname, 'app/index.html')`
- Both direct access and browser refreshes on `/app/` resolve directly to `dist/app/index.html` on the server.

### PWA Manifest & Workbox
- **Scope & Start URL**: Set strictly to `/app/` so the installed web app launches the worker experience directly.
- **Workbox Fallback**: `navigateFallback: '/app/index.html'`.
- **Exclusions**: `navigateFallbackDenylist` excludes `/api/.*`, `/media/.*`, and root `/`.
- **No Private Caching**: Bearer-authenticated API calls and media files are never cached by the service worker (`runtimeCaching: []`).

---

## 3. Component Architecture & Code Boundaries

```
frontend/
├── index.html                   # Landing HTML entry (lang="en")
├── app/
│   └── index.html               # Worker app HTML entry (lang="hi")
├── src/
│   ├── api.ts                   # Shared API client and mockAudio utility
│   ├── strings.hi.ts            # Worker app Hindi string catalog
│   ├── app/
│   │   └── main.tsx             # Worker app mount point
│   ├── worker/
│   │   ├── App.tsx              # Worker ledger UI & state machine
│   │   └── style.css            # Worker app styles (min 56px controls, 18px text)
│   └── landing/
│       ├── tokens.css           # Design tokens (colors, spacing, radii, motion)
│       ├── strings.ts           # Landing copy (English/Hindi, strictly <= 180 words)
│       ├── landing.css          # Landing layout, typography, 3D ledger styles
│       ├── useReveal.ts         # IntersectionObserver section reveal hook
│       ├── LedgerHero.tsx       # 3D interactive ledger paper object
│       ├── Landing.tsx          # Complete landing page component
│       └── main.tsx             # Landing mount point
```

---

## 4. Motion & Accessibility Specification

- **Ledger Sequence**: A self-contained 4–5 second 4-stage progression:
  1. *Stage 0*: Speech entry with animated waveform bars.
  2. *Stage 1*: Wage rows settle into the paper slip.
  3. *Stage 2*: Explicit confirmation buttons displayed.
  4. *Stage 3*: Verified "✓ हिसाब लिख लिया" seal displayed.
- **User Control**: Includes an explicit replay / step advance button.
- **Pointer Tilt**: Subtle 3D perspective response on fine pointers (`@media (pointer: fine)`), bounded strictly to the paper card without displacing CTAs.
- **Reduced Motion**: Under `@media (prefers-reduced-motion: reduce)`, all transforms and transitions are zeroed out; the ledger renders directly in its completed state (Stage 3) with full legibility and accessible controls.
- **Viewport Resilience**: Fluid typography and flex/grid layout tested across desktop (1280px), mobile (393px), and compact mobile (320px) without horizontal scrolling.

---

## 5. Test & Verification Plan

1. **Static Analysis & Typecheck**: `npx tsc --noEmit` and Vite production build.
2. **Bundle Size Checks**: Ensure landing JS <= 150 KB gzip and worker JS <= 250 KB gzip.
3. **Playwright E2E Suite**:
   - `worker confirms a batch, checks ledger, voids payment, exports and deletes` on `/app/`.
   - `landing loads and CTA links to worker app`.
   - `landing creates no profile, recording, or ledger mutation`.
   - `landing sections and navigation work`.
   - `direct /app/ load works against production build` and supports refresh.
4. **Visual & Responsive Verification**:
   - Automated screenshot generation across Desktop, Mobile (393px), Mobile (320px), and Reduced-Motion.
   - Manual visual inspection of captured artifacts.
