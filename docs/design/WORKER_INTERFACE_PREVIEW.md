# Worker interface redesign preview — 2026-10-30

P1: human reported the /app/ interface feels visually disconnected from the
accepted public landing and requested a substantial improvement. Coordinator
prepared a separate working UI for visual review before replacement.

Preview: http://127.0.0.1:5184/ . Source: ignored data/worker-interface-preview/.
Uses existing frontend node_modules through a junction, with /api and /media
proxied to the explicitly mock-only local backend at localhost:8018. A separate
origin means a separate browser localStorage profile; synthetic demo entries may
be saved to that mock backend. No PWA is registered by this preview.

## Direction and changes

- Warm ivory, charcoal and terracotta palette related to the accepted landing.
- Desktop workspace for balances/employers/entries with a separate recording and
  read-back panel; one-column phone layout.
- Clear remaining/earned/received summary using existing API employer balances;
  per-employer overview before entries and statement controls.
- Notebook-like brand mark, restrained borders, consistent controls and typography.
- Redesigned onboarding, empty state, employer rows, confirmation, keypad,
  statements, settings and delete-warning presentation.
- Compact persistent recording dock on phones in recording mode, with enough
  content padding; new turn prompts scroll into view on phones.
- Fixed new Hindi headings in the copied strings module; no generated worker prose.

Financial/session logic copied from production. No parser, backend, confirmation
policy, public landing source or production worker source changed. Added summary
display, layout containers and a UI-only scroll effect are confined to preview.
Mock mode still has clearly labelled examples instead of pretending the microphone
performs speech recognition.

## Checks and limits

TypeScript and Vite build pass with installed repository dependencies. Ten initial
browser assertions passed over desktop 1440px and phone 393px: no employer before
the two-stage confirmation, correct committed remaining balance, no page errors
and no horizontal overflow. Thirteen subsequent assertions passed across 320,
393 and 1440px for keypad draft preservation, settings layout, and compact phone
recording dock. Screenshots cover welcome, home, confirmation, employer ledger,
keypad, settings and recording layout under preview/screenshots/.

Recording-layout screenshots use an intercepted health response with mock=false
only to display the microphone control. The backend remained mock mode, microphone
was not activated, and no speech provider calls were made. These screenshots do
not establish successful real recording or live speech functionality.

Physical-phone ergonomics, all production worker regressions, screen reader,
recording lifecycle after new layout, and statement/PWA integration remain to be
checked when the human accepts the visual direction. This is a design preview,
not a claim that the backend is perfect or all final acceptance work is complete.

Restart from the repository root (mock backend 8018 must already be running):

```powershell
Set-Location D:\Gnani.ai_Project\data\worker-interface-preview
node ../../frontend/node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5184 --strictPort
```

The brand's root link currently returns to this isolated preview rather than the
public landing; it will point to the real landing during eventual integration.
