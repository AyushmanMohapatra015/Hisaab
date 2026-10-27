# Hisaab frontend art direction — revised 2026-10-27

This is the user's specific visual brief, not optional inspiration. Read it before
designing. It takes precedence over earlier vague aesthetic language in the packet;
the packet's filesystem, privacy, API and testing boundaries still apply.

## Design objective

Deliver a professional, minimal, easy-to-navigate website with a distinctive animated
3D treatment. The user explicitly rejects generic AI-generated design, unnecessary
descriptions and choosing an ordinary template merely because it is easy to build.

Restraint must come from deliberate hierarchy and craftsmanship, not missing content
or unfinished interactions. Aim for a recognizable Hisaab visual system rather than
a page that could become any SaaS company by changing its logo.

## References and what to study

The coordinator reviewed current official pages and captured desktop references:

- [Stripe](https://stripe.com/): a clear headline/action relationship and a coherent
  composition, including controlled use of a large background visual. Study the
  hierarchy; do not import its rainbow/purple identity, enterprise navigation, logos
  or density into Hisaab.
- [Apple AirPods Pro](https://www.apple.com/airpods-pro/): the product object gets
  substantial space, supported by a decisive headline and a clear action. Study
  focus, object lighting/material and whitespace; do not copy its product renders,
  sales claims or media-heavy delivery.
- [Linear](https://linear.app/): compact primary navigation, direct product headline
  and product-interface content. Study page hierarchy through the actual site;
  the coordinator's early-load screenshot did not capture the fully rendered hero,
  so it is not evidence of the final composition or animation quality.
- [MotionSites](https://motionsites.ai/): motion/composition inspiration only, with
  original code and licensed assets. This research refresh timed out; the prior
  session reviewed the gallery. Do not pretend to have watched an unavailable demo.

These are observations and design interpretations, not objective rankings or a
requirement to imitate the references. Inspect any reference you rely on yourself.
Screenshots alone cannot establish performance or motion accessibility.

## Chosen direction: a voice becomes a wage slip

Use a warm editorial/product aesthetic: ivory paper, navy ink, amber confirmation
accent, generous whitespace and precise typesetting. This is the default direction;
do not present five competing visual themes and wait for the user to choose.

Build **one custom 3D ledger/wage-slip object** in the hero. It should belong to this
product: paper layers, ruled wage rows, the worker's example, a clear confirmation
and an outstanding amount. Speech enters as a small waveform/transcript; verified
fields settle into the record; only the confirmation step reveals the saved state.

Start with CSS 3D perspective, layered DOM/SVG, restrained shadows and appropriate
surface lighting. This provides actual spatial depth without a required WebGL engine.
Do not substitute a random floating sphere, glowing microphone, spinning coin or
stock tilted phone. If a richer real-time 3D renderer demonstrably improves the
story, lazy-load it only for the hero and document its cost; the worker app must
never inherit that dependency. The CSS/static version must remain complete.

Show original, legible product UI inside the object. The artwork must not obscure
the amount or distort Hindi text beyond readability. Flatten it on small screens
or reduced-motion mode where necessary; keep the same information and actions.

## Page structure and navigation

Use a short page with no more than four main content sections:

1. **Hero:** brand, decisive headline, one short explanatory sentence, primary app
   action, secondary example action, and the custom animated ledger object.
2. **How it works:** one connected Speak -> Check -> Save sequence. Prefer enhancing
   the same product story to repeating another wall of feature cards.
3. **Trust:** three concise, factual points about confirmation, private sharing
   behaviour and visible corrections. A compact limitation sentence is sufficient.
4. **Closing action/footer:** open the app and concise project/model attribution.

The navigation has the Hisaab identity, at most two section links (for example How
it works and Privacy) and one Open Hisaab action. Use anchor links where appropriate.
On mobile, simplify the nav; do not add a hamburger panel for two links unless it
actually improves usability. Preserve browser back/forward and normal scrolling.

Every CTA must lead to a working route/action. The primary route is `/app/`.
The secondary action opens/advances the local illustrative example, not an empty
video modal. Visitors should understand the purpose and next step within a quick
scan; opening the worker app should take one obvious action.

Do not add pricing, a blog, a giant FAQ, comparison grids, partner logos, testimonials,
fake statistics or empty results/video sections merely because SaaS templates have
them. Real evaluated results or demo video can be added later when supplied.

## Copy rules: remove unnecessary explanation

Use the existing Hindi headline **बोल दो, हिसाब पक्का।** and a short English support
line such as: **Speak your work and payments. Check the details. Keep your own wage record.**
Refine this wording if needed for clarity; do not replace it with inflated AI copy.

- Target no more than **180 English words** of authored landing prose, excluding
  navigation, concise legal/source notes and text inside the synthetic example.
  Count it and report the total. This is a limit, not a quota to fill.
- One headline and one supporting sentence in the hero. Step explanations get
  at most one short sentence each; avoid repeating the headline in paragraph form.
- No "revolutionize", "supercharge", "unlock your potential", "seamless ecosystem",
  "next-generation AI-powered platform", or vague claims about transforming lives.
- No implementation instructions, database terminology, request IDs or developer
  debugging details in the public product flow. Put technical notes in the handoff.
- No claims of legal proof, wage recovery, perfect accuracy, bank-grade security,
  universal offline operation or data never leaving the phone. All would exceed
  what this implementation establishes.
- Label the scripted demonstration **Illustrative example**. The actual app must
  retain its visible mock-mode label when mock mode is enabled.

The visitor should see a useful product, not read the build brief on the homepage.

## Visual system and finishing details

- Define and reuse spacing, colour, type, border, shadow and motion tokens.
- Warm ivory base, deep navy text and amber accent. Use a small tonal range; do
  not introduce multiple unrelated gradients or accent colours to fill space.
- Choose at most two compatible font families, with proper Devanagari shaping,
  locally served licensed files if needed. Do not tighten Hindi letter spacing
  or clip matras to imitate an English headline treatment.
- Use optical alignment, consistent radii and purposeful dividers. Do not place
  every sentence in a rounded card. Avoid identical three-column card sections.
- Display financial amounts clearly with tabular figures where appropriate.
  Amounts in the actual app remain stable; do not animate them through fabricated
  intermediate values after a real save.
- Icons must use one coherent style. No emoji as product icons, decorative sparkles,
  random stars, oversized quotation marks or meaningless badges.
- Build a disciplined desktop composition around roughly 1120–1240 CSS px of
  content width, then genuinely recompose for phone screens. Do not just shrink
  the desktop layout or bury the app action below oversized decoration.
- Ensure essential hero content and the app CTA render immediately; no preloader,
  mandatory introduction or invisible text waiting for an animation to finish.

## Animation specification

One focal motion sequence is enough. The design should still look intentional in
a static screenshot and with all motion disabled.

- Hero narrative: a single approximately **4–5 second** sequence that settles into
  its final readable state; provide a labelled replay/advance control. No endless
  autoplay spectacle. A user-controlled example can advance through stages instead.
- Controls: roughly **120–180 ms** response transitions. Section reveals: roughly
  **300–500 ms**, small travel distance, once per section; no words flying across
  the viewport. Use a consistent easing curve rather than arbitrary bouncy springs.
- Optional restrained pointer tilt applies only to the 3D artwork on devices with
  a fine pointer. It must not move the CTA, amount confirmation or reading target.
- No scroll hijacking, cursor replacement/trails, magnetic buttons, marquees,
  typing effects, flashing balances or whole-page parallax layers.
- Prefer transform/opacity, avoid per-frame layout measurement/React rerenders,
  pause offscreen/hidden work, clean up listeners/timers, and respect reduced motion.
- Reduced motion presents the completed static object with all labels/controls
  available. It must not hide the example, freeze mid-transition or block the app.

## Meaning of "no AI slop" for acceptance

Reject and revise the design if any of these are true:

- The product's identity depends only on changing a logo and headline in a generic
  SaaS layout; the central illustration could advertise almost any AI tool.
- A visitor cannot quickly say who it helps, what it records and where to start.
- It uses gradients/glass cards/stock orbs in place of clear composition.
- Several sections repeat the same benefits in different wording.
- It shows unsupported customer numbers, testimonials, model accuracy or partnerships.
- Animation creates a delay, readability problem, accidental click or phone slowdown.
- The desktop screenshot is polished but 320/393 px layouts, Hindi typography,
  loading/errors or worker confirmation are visibly neglected.
- Controls look interactive but have no useful action, or empty UI is presented
  as a working feature.

This is a review standard, not a claim that visual taste can be proven by a test.
The coordinator will review screenshots and the actual interaction.

## Required design review deliverables

In your PLAN, briefly explain the visual hierarchy, hero object, navigation and
what you deliberately removed. Then implement without stopping at the plan.

In your HANDOFF, include:

- Desktop and 320/393 px captures of hero, lower page and actual worker confirmation.
- A reduced-motion capture and short recording or equivalent inspectable artifact
  demonstrating the hero sequence. Do not claim screenshots prove animation quality.
- The authored landing prose word count and route-specific initial JS gzip totals.
- Actual browser/build checks; no new backend calls or storage changes on landing.
- A short self-review against the rejection checklist and issues you corrected.

Keep all existing packet requirements for functionality, performance, isolated
ports, API compatibility and file ownership. A polished landing page is incomplete
if the working ledger journey or production routes break.
