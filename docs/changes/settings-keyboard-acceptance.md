# Settings keyboard acceptance — 2026-10-31

P1 accessibility correction during acceptance. RAG remains deferred at the owner's
choice; deployment still comes last. No backend or financial rules changed.

A regression test confirmed that opening the existing inline data-deletion review
left focus on the opener. The review now focuses Cancel, exposes its warning as
an accessible description, supports Escape to cancel while idle and returns focus
to the opener after cancellation. Enter on the initially focused Cancel closes
the review without any DELETE request. Navigating away closes the stale review.
Escape and Cancel do not cancel an already submitted purge request.

The review remains inline/nonmodal; no modal focus trap or aria-modal claim was
added. Permanent deletion still requires its existing explicit destructive button.

Verification:

- Initial English desktop regression failed on the expected Cancel focus check.
- Fixed build/type check and PWA generation pass.
- 40 desktop/phone-sized browser cases pass: English workflows, session safety and
  new English/Hindi keyboard cases. New cases verify accessible description, Escape,
  Enter cancellation, restored focus, zero DELETE requests and surviving access.
- Local image rebuilt and review service updated on port 8025 with its existing
  volume/code; previous container kept stopped for rollback.

These are Chrome automation results, not physical-phone, screen-reader or complete
WCAG certification. Human 200% zoom, assistive-technology, phone and usability
checks remain pending. No provider calls, cloud resources or Git commits.
