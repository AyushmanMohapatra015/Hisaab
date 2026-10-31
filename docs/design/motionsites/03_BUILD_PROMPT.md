# Copy everything below into the website builder

## Supplied assets: use these exact files

The attached files are:
- gemini_generated_video_933a914b.mp4: chosen PREVIEW animation, 1280 x 720,
  approximately 10 seconds. This is a decorative prerecorded scene, not live AI.
- hisaab-hero-v2.png: front-view poster and fallback artwork.
- hisaab-hero-side-v1.png: optional visual reference only, not a second hero.

The subject is the supplied terracotta pocket notebook with two small inset eyes,
charcoal spine and ivory paper edges. Preserve these assets. Do not regenerate
the character or substitute a robot, receipt, dashboard or unrelated illustration.
Keep the original video watermark visible; do not erase or conceal it. The preview
video has some corner deformation; do not attempt to fix it with CSS overlays.
If attachments cannot be consumed as assets, state that clearly in your handoff,
implement the poster fallback and document the exact local import path required.
Never invent a hosted URL or claim an unavailable video is connected.

Build a standalone, reviewable landing-page prototype for Hisaab. Use the supplied
Mainframe / 3D Character Studio MotionSites reference as the composition and motion
reference: a cinematic full-screen scene, asymmetric text, spare navigation and
cursor-controlled character movement. Preserve that strong visual direction while
adapting its identity, content and interaction to Hisaab. Do not generate a generic
SaaS dashboard or a collection of repeated feature cards.

## Cost and runtime requirements

This is a static frontend prototype. It must run after export using npm install
and npm run dev/build, with no API key, server, database or paid runtime service.
Do not add @google/genai, Gemini API calls, Firebase, Cloud Run, authentication,
image generation, chat, analytics or cloud storage. All illustration interaction
is local React state. Use only the attached local assets, CSS and inline SVG.
Do not enable billing, deploy, purchase assets or ask for credentials. The builder's
own generation quota is separate from this requirement; never claim this prompt
can override an account paywall or make generation free.

## Product and boundaries

Hisaab is a Hindi voice wage ledger. Workers speak about work and payments, review
the interpreted details, and explicitly confirm before a ledger entry is saved.
They can query balances and prepare statements. This prototype is public marketing
only. Do not build or simulate a real worker account, backend, authentication,
microphone capture, live speech API, financial write or payment flow. All illustrated
financial data must be marked as an example. Never ask for API keys.

Use React, TypeScript, Vite and scoped plain CSS. The existing project uses React
19 and Vite; it does not use Tailwind. No new UI, animation, 3D or icon packages.
Use semantic HTML, CSS and inline SVG where appropriate. Provide complete source
files and asset instructions for export. Do not execute installation scripts from
remote websites or introduce telemetry, external embeds or trackers.

## Composition and visual direction

Deep charcoal cinematic hero, warm ivory type, one burnt-orange accent used sparingly.
Use the provided original terracotta notebook scene on the right, with generous
negative space for text on the left. Keep warm lighting and tactile paper detail.
The scene must feel intentional and composed. Avoid gradients behind every section,
glass panels, floating dashboard cards, random sparkles and stock robot imagery.

Use a warm charcoal hero (#151616), ivory type (#f5f0e7) and muted terracotta
accent (#b86d4e). Below the hero, switch decisively to warm ivory (#f6f2ea)
with charcoal text (#242520). The result should feel welcoming and useful, with
one cinematic opening followed by calm, readable content. No full-page dark theme.
Use spacing, fine rules and deliberate type hierarchy rather than a wall of cards.
Do not add decorative dashboard charts, floating coins, glowing orbs, gradient
headings, oversized empty sections or excessive marketing descriptions.

Desktop art direction: use a 1200px maximum content width with 40–64px horizontal
gutters. Header sits quietly over the hero with a thin bottom rule. Keep the hero
copy in the left 42%, aligned to the same grid as the sections below; leave the
notebook's eyes and cover unobstructed. Set the Hindi headline at approximately
64–80px on a wide screen and 36–44px on phones, with generous line height so
matras are never clipped. Use 18–20px supporting copy, limited to about 38ch.
Use one ivory primary button with dark text and one understated text link.
Do not turn every link into a pill. Small radii, restrained borders and generous
spacing should distinguish this from a generic rounded-card SaaS template.

On phones, stack readable copy above a separate artwork area. Do not squeeze text
over the tiny notebook or simply shrink the desktop hero. Use the supplied poster
without stretching it; preserve the character even if its surrounding empty space
must be cropped. Keep the primary CTA visible without waiting for media.

Desktop hero fills approximately the first viewport; text content is readable and
never cropped. Use min-height with modern viewport units, not a rigid height that
truncates mobile content. Typography and whitespace create hierarchy. Use a properly
licensed font already available locally if supplied; otherwise use strong system
font stacks with reliable Devanagari fallback. Do not use the reference's unverified
onlinewebfonts links. Keep all copy in a single typed strings module.

Header: Hisaab / हिसाब identity on the left. On the right, links “How it works” and
“Privacy”, plus “Open Hisaab”. Open-app links point to /app/. Brand points to /.
On narrow screens, prefer a compact header that fits without a menu; if a menu is
necessary, implement labelled toggle, Escape close, correct focus and aria-expanded.

Hero copy:
Eyebrow: “A Hindi voice wage ledger”
Headline, lang=hi: “बोल दो, हिसाब पक्का।”
Supporting sentence: “Record work and payments in Hindi. Review every entry before saving.”
Primary action: “Open Hisaab” linking to /app/.
Secondary action: “See an example” navigating to #example.
Do not delay these elements behind loading, a typewriter effect or intro animation.
Do not blur readable text. Navigation and buttons work without media loading.

## Character video interaction

Use the approved supplied hero video as a decorative background/scene, not a remote
video copied from the reference. Copy the attached MP4 to public/landing/hero-motion.mp4
and the attached front PNG to public/landing/hero-poster.png. Runtime paths are
/landing/hero-motion.mp4 and /landing/hero-poster.png. Preserve the supplied originals.
If video is absent, show the poster. If both are absent, keep the layout readable
with a charcoal background and document the missing assets in the developer handoff.
Do not show broken media or request a paid service. Never manufacture asset URLs.

Keep the video bounded within the hero, not fixed behind the entire page. Its
notebook is already composed on the right; do not duplicate it as a floating image.
Use object-fit: cover only where the notebook and generous margins survive the crop.
For shorter or narrower desktop layouts adjust composition instead of cropping the
character. Do not stretch the 16:9 footage. Place copy above the decorative scene.

For fine-pointer desktop devices only, pointer position within the hero maps to
a bounded target video time. Smooth target movement and serialize seeks with
seeked events; do not flood currentTime updates or re-render React on each move.
Wait for valid loaded metadata/duration. Avoid the exact end-of-file boundary,
detach listeners on cleanup and suspend work when the hero is offscreen or the
tab is hidden. Start from a sensible resting pose, never a black frame. The chosen
encoding may require later optimization for seeking; document this honestly.

Show a small desktop-only cue, “Move your pointer to turn the notebook”, without
covering the character. Scrub only from noninteractive hero background areas; links,
buttons and text selection must work normally. On leave, hold the current pose.
Never move the entire scene with parallax or replace the normal cursor. If seeking
fails or stalls, preserve the poster and working content instead of displaying a
spinner indefinitely. A React StrictMode remount must not duplicate listeners.

On touch/coarse-pointer devices use the poster by default, with an optional clearly
labelled “Play animation” control and stop control if motion plays. No touchmove
scrubbing, scroll hijacking or motion sensor permission. With reduced motion,
show the poster and disable nonessential motion regardless of pointer type.
Do not autoplay sound. Controls remain above the scene and fully clickable.
Use a contrast scrim where needed; visually crop only the artwork, never the copy.
Load the poster first, defer video bytes until appropriate, and handle media errors.

## Below the hero: concise and product specific

One example section, id=example. Label it “Illustrative example”. Show this fixed
Hindi phrase: “आज शर्मा जी के यहाँ काम किया, पाँच सौ दिहाड़ी, दो सौ मिले।”
Show three deliberate steps: “Speak”, “Review”, “Confirm”. Show the review amounts:
₹500 earned, ₹200 received, ₹300 remaining. The sample remains a draft until an
explicit example-only confirmation button is pressed. Only then show its saved
illustration; reset is available. This is local presentation state, with no network
call, real ledger write or assertion that anything was saved to a real account.
Include “Example only — no account data is changed.” Avoid pretending a prerecorded
animation is live speech recognition. No manufactured waveform accuracy indicators.

A compact section id=how explains the three steps in one sentence each. One section
id=trust says: “Entries require your confirmation.” and “Sharing is your choice.”
Do not promise legal proof, bank-grade security, offline speech recognition, perfect
accuracy, official financial certification or automated employer contact.
Simple footer with product identity and /app/ link. No invented social links,
copyright registrations, pricing plans, customer logos, stats or testimonials.

Use one editorial sequence instead of repeating the same content in several
sections: the #how section can contain the #example demonstration, with three
numbered steps arranged alongside one paper-like review panel on desktop and
stacked on phones. Then a compact #trust section and footer. Keep authored
marketing copy under approximately 200 words, excluding example speech and
functional state labels. Add this modest footer note: “A supporting personal
record, not an official legal document.”

## Finish and acceptance

Polish layouts at 360px phone, tablet and desktop widths with no horizontal overflow.
Touch controls about 44px or larger. Provide visible keyboard focus, a skip link,
real anchors, readable contrast and correct heading order. Decorative video is
aria-hidden. Announce example state changes concisely; do not repeatedly announce
animation frames. Animation is restrained; no flashing, constant bobbing or forced
smooth scrolling under reduced motion.

Keep all landing CSS scoped; no global overrides that could leak into /app/ when
integrated. Do not register service workers, cache API responses, change existing
PWA behavior or replace the real /app/ route. In the isolated preview that route
can be an unresolved external-to-preview link; document it rather than inventing
a replacement worker app. Never publish or configure a domain automatically.

Deliver the preview and exportable source with a small file inventory, assets needed,
and any unfinished items. Report checks actually performed; label others unrun.
The result must resemble the selected cinematic reference while clearly being Hisaab.

Keep the work focused: build this landing prototype only. Start with the finished
page rather than an essay about your plan. Return complete exportable files, not
partial snippets. Include a README with build commands, media mapping and known
limitations. Never claim that a screenshot, mobile check or test was performed
unless you actually performed it. Do not deploy or publish the preview automatically.
