# Action icon and export polish — 2026-10-30

P1 refinement requested by the human, following the announced change list. This
keeps the current app layout and does not add the proposed bottom-space feature.

- Original SVG file, image, download, share, playback and retry icons replace
  decorative text symbols for these actions. Labels remain visible and sourced
  from the typed English/Hindi dictionaries. SVGs are hidden from accessibility
  naming and do not receive focus independently.
- Brief download/share/playback/retry movements respond to hover or keyboard
  focus. The existing settings interaction and completion check remain. Icons
  give pressed feedback; none claim that a download or share succeeded merely
  because the button was pressed. Native share cancellation behavior is retained.
- Only the requested PDF or PNG action displays its preparation indicator and
  fixed preparation label. The export region exposes aria-busy. Request sequence,
  abort, session and object-URL safeguards remain unchanged.
- Desktop month/PDF/image controls share an aligned row, with tablet/phone stacking
  and wider phone download/share controls. Keyboard focus rings now include
  disclosure summaries and stay inside clipped employer rows.
- Reduced motion disables decorative transforms, transitions and spinner/check
  animations. Text remains available. The measured microphone halo is retained.

No new service, dependency, API field, backend write, provider call or landing-page
change. Original SVG code avoids remote icon scripts/fonts and animation bundles.

Verification: production TypeScript/Vite/PWA build and 62 desktop/phone browser
cases passed in one run. Coverage includes new request-specific image preparation
labels, financial confirmation, inline void review, settings/employer isolation,
microphone cleanup, session races, PNG/PDF downloads and native-share API doubles.
Existing Windows asyncio connection-reset diagnostics appeared during cancelled
connections; no test failed.

Actual synthetic export screenshots inspected in ignored `data/ui-review/`:
`actions-desktop.png`, `actions-phone.png`. Browser checks verified keyboard-visible
download-arrow motion, its suppression under reduced motion, and layouts at
320/390/768/1440px. The first ad hoc probe used programmatic focus while still in
pointer modality; corrected to exercise keyboard modality before asserting
focus-visible behavior. This required no application workaround.

Physical phone and consenting-worker usability checks remain pending. Visual
polish is not evidence of improved task success or a claim of "best possible UI."
