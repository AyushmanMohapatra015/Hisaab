# Minimal-effort deployment

Double-click `Prepare-Deployment.cmd` from the repository root, or run:

```powershell
.venv/Scripts/python.exe scripts/prepare_deployment.py
```

This uses installed local tools, runs backend tests, lint, mock smoke and frontend
build, and stops on the first failure. It never creates cloud resources, pushes
Git commits, changes credentials, or authorizes speech requests. It uses a fresh
disposable test directory under ignored data/. Install project dependencies first
using README if this is a fresh checkout.

## Final human steps

1. Confirm you may publish the landing artwork and Gemini video and review the
   outstanding build-tool advisories in PUBLIC_RELEASE_REVIEW.md. The repository
   can remain private when connected to Render.
2. In Render, connect the private GitHub repository through New > Blueprint.
   Select main and review render.yaml. Confirm the displayed compute/disk cost
   and promotional-credit eligibility before applying. This is paid hosting;
   unknown promotional-credit terms are not approval to incur charges.
3. Apply only after that review. The prepared configuration creates protected
   practice mode with a persistent disk, no provider key and zero speech budget.
4. Retrieve the generated DEMO_ACCESS_CODE privately in Render. Open the assigned
   HTTPS URL plus /app/. Save one fictional example, download its PDF/image,
   restart the service, and verify the same browser still sees its ledger.
5. On iPhone Safari, test downloads, sharing, layout and Home Screen installation.
   Follow RENDER_DEPLOYMENT.md if mounted-disk permissions or memory fail.

This is a practice deployment: mock audio is a beep. A live speech deployment
requires separate reviewed settings and a new explicit paid-attempt cap.
The working launcher intentionally rejects live settings. Passing local checks
does not establish physical-device or production acceptance.
