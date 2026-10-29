# Speech review and next handoff

P0 evaluation reliability and live-readiness work. No new product scope from the
Agent 2 expansion proposal has been adopted. Original build brief remains the
source of truth.

## Verified

Full backend suite: 566 passed, 5 Windows symlink cases skipped, existing Starlette
TestClient warning. Command: `.venv/Scripts/python.exe -m pytest backend/tests -q
--basetemp=data/pytest-speech-full-review`. This validates offline regressions; it
does not measure provider recognition, physical phones or deployment.

## Outstanding evaluation gaps

- Cache-only currently forces mock source identity and cannot replay live caches.
- New STT context is checked per clip rather than for the whole plan before calls.
- Failure/cancellation does not yet finalize resumable run metadata.
- Local clip cache-miss cap differs from a retry-aware per-run HTTP attempt cap.
- STT request timing includes HTTP transfer and retries; current metadata wording
  excludes upload and needs correction before reporting provider timings.

These are explicit B1 deliverables. Do not use the current single-run harness for
unattended live model comparisons. Development remains mock mode and zero budget.

## Agent 1

Send only `Agent1/Speech/PART_B1_*.md` together. Instructions are embedded in the
first attachment, from docs/agents/AGENT1_SPEECH_PART_B1.md. Builder:
`.venv/Scripts/python.exe scripts/prepare_agent1_speech.py --part B1`.
Source includes current config/STT contract/transport/budget, corpus/eval and tests,
parser dependencies as read-only context, API findings and live-readiness notes.
Every attached source has its original-byte SHA256 and complete-file fences.
No actual environment secrets or recordings are packaged.

Save response as Responses_Agent1/SPEECH_PART_B1_RESPONSE.txt. Tests returned by
the web agent remain UNRUN until coordinator executes them. B2 will package real
app APIs and conversation state only after B1 integration; do not send the roadmap
as a simultaneous implementation assignment.

## Human blockers

Provider credentials/credit verification, consented synthetic-content recordings,
Hindi amount review, actual Android/4G checks and HTTPS deployment remain pending.
No accuracy or latency performance claims are established.
