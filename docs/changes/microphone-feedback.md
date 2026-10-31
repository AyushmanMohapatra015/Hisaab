# Measured microphone feedback and voice example — 2026-10-30

P1 human-authorized recording feedback. Replaced the unconditional CSS recording
pulse with a restrained halo driven by actual AnalyserNode time-domain RMS.
Uses the existing 150ms recorder/silence-detection sampling, clamps the visual
value and updates a CSS custom property through a button ref. No additional
audio stream, animation loop, React level state or provider call is introduced.
Existing silence thresholds and 25-second recording limit remain unchanged.

The halo is decorative sound-level feedback, not recognition confidence or proof
that speech has been understood. It appears only while recording; no mock example
pretends to open the microphone. If an analyser is unavailable, recording keeps its
static status indicator and existing duration limit. A suspended AudioContext is
resumed from the microphone action when supported.

Reset level on manual/automatic stop, error/cancellation, Settings entry and
session cleanup. Retain existing track disposal and capture-version safeguards.
Reduced motion makes halo scale/opacity static while the recording status text
and stop control remain available. Mobile expansion is bounded to fit the dock.

Second task: an expandable fixed-template Hindi phrase and English meaning in the
recording panel. Evaluators can access the actual sentence without interpreting
the English explanation as an English voice-input feature. Hidden on Settings
with the rest of the recording panel. No generated worker prose or backend change.

## Verification

- TypeScript, production build and worker PWA generation pass.
- 32 desktop/phone browser cases pass: bilingual review/confirmation, keypad,
  Settings isolation, deferred replies, microphone/session cleanup, level response
  and reduced motion.
- Added explicit rendered-halo transform assertions and reran the two normal-level
  cases successfully. These are repeat checks, not two additional distinct cases.
- Tests inject deterministic microphone/AudioContext doubles; louder/quiet samples
  change rendered scale, stopping releases tracks/resets level, and reduced motion
  keeps the halo static. These do not claim physical microphone or phone testing.
- Historical 5184 worker preview synchronized to avoid stale UI copies.

No live speech attempts, purchases, .env or financial/backend changes. The prior
live allowance remains exhausted at six cumulative attempts. Local mock app 8018
continues using beeps and fixed examples. Physical listening/visual ergonomics
under live capture remain a separate human check with a new bounded allowance.
