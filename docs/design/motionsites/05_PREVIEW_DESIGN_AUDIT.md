# Preview design audit — 2026-10-30

"AI slop" is an informal judgment, not a standardized accessibility or quality
score. This audit uses concrete criteria: relevant content, clear hierarchy,
consistent typography, restrained motion, truthful examples and useful controls.
Changes apply to data/landing-reference/preview-agent1/, not production frontend.

## Research and interpretation

- [NN/g: aesthetic and minimalist design](https://www.nngroup.com/articles/aesthetic-minimalist-design/):
  prioritize relevant information. Applied by removing duplicated money labels
  and shortening draft/saved status text. No claims of measured user preference.
- [NN/g: visual hierarchy](https://www.nngroup.com/articles/visual-hierarchy-ux-definition/):
  use scale and contrast to establish reading order. Applied through a deliberate
  two-line Hindi headline and consistent system typography for English UI.
- [NN/g: purposeful animation](https://www.nngroup.com/articles/animation-purpose-ux/):
  motion should support understanding rather than constantly demand attention.
  Existing opt-in phone playback, bounded desktop scrubbing and offscreen pause
  retained. No new reveal, parallax, typewriter, cursor or looping effects added.
- [web.dev: reduced motion](https://web.dev/articles/prefers-reduced-motion):
  retain static content for people requesting reduced motion.
- [web.dev: video performance](https://web.dev/learn/performance/video-performance):
  provide an efficient poster. Local browser Canvas encoding produced a 1280x720
  WebP delivery copy at quality 0.86: 12,390 bytes versus 4,659,809 bytes for the
  supplied PNG. Originals retained; this is lossy encoding, not lossless quality.

## Coordinator improvements

- Removed inconsistent Latin font fallback ordering; no third-party font CDN.
- Set explicit headline lines and verified they fit from 320px to 1440px.
- Money table now shows one label and one amount, avoiding "Earned / ₹500 earned".
- Example status says "Draft · not saved" or "Example confirmed".
- Sharing copy describes the actual Hindi statement download and user choice.
- Increased contrast for muted labels and the hero eyebrow.
- Reduced excess section padding while retaining clear separation.
- Kept the selected charcoal/terracotta scene and warm ivory lower page.

No invented logos, testimonials, user counts, pricing, accuracy claims, stock AI
icons, decorative graphs, gradient headlines or repeated feature-card grids were
found or introduced. These are contextual design judgments, not universal bans.

## Verification and remaining limits

TypeScript and Vite build pass. Thirty new browser assertions pass over 320, 393,
768, 961, 1280 and 1440px: no page errors, no horizontal overflow, headline bounds,
optimized poster loading and example reset. Desktop/phone screenshots inspected
under data/landing-reference/preview-review/polished-*.png. Earlier 36 motion and
fallback checks belong to the preceding review, not a new full rerun here.

The visual result is more consistent, but no claim of perfection or usability
study is made. Known video corner deformation, visible watermark, real-device
seeking performance and cross-platform Hindi font rendering remain. Preview /app/
links still target the future integrated worker route and are unresolved on this
isolated server. Current website and ledger source remain untouched.
