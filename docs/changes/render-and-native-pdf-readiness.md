# Render preparation and native PDF recovery — 2026-10-30

## Prepared

`render.yaml` defines one Docker practice service, manual deploys, Singapore,
`0.5c-512mb` compute and a 1 GB disk. Reviewed current official Render Blueprint
fields and disk restrictions. YAML parses locally; no account/schema API call or
cloud deployment has been performed. Cost, promotional-credit eligibility and
Render-side disk ownership remain human/account gates. See RENDER_DEPLOYMENT.md.

The practice launcher rejects live speech, nonzero credits, automatic voice
confirmation, missing/short access code and non-persistent configuration. It
checks that the data path is writable, then execs one Uvicorn worker. Access-code
values never enter the process command line. Docker build context excludes local
credentials, raw external-agent folders and browser artifacts.

31 focused Python tests passed (eight new launcher cases plus existing mock
launcher and statement tests). Ruff passed. An additional eight launcher cases
passed after process replacement changed to exec. These are repeated cases.

## Native PDF evidence

Docker is now installed and running (engine reported 29.8.1). Earlier notes that
the executable was unavailable are historical. Windows-native Pango is still not
installed; the Linux container provides the native PDF path.

Using the existing `hisaab:dev` runtime with current backend/scripts bind-mounted
read-only, regenerated corrected fixtures with networking disabled. Outputs in
ignored `data/statement-specimens/native-20261030/`:

- conjunct_negative: one page, INR -1 closing.
- multipage: three pages, 44 days, INR 23,144 earned / 7,350 received / 16,894 closing.
- empty_month: one page, INR -450 closing.

Rendered and inspected all five actual pages. Hindi names/conjuncts, signed
balances, half-day arithmetic, repeated headers and page totals show no obvious
clipping. Verification JSON preserves native renderer/font versions and hashes;
its human visual-approval field remains pending, not fabricated.

Current backend inside the Linux runtime passed a network-disabled API flow:
wrong access code denied; synthetic recording required IDENTITY then FINAL;
balance INR 300; native statement response HTTP 200, 19,547 bytes. Recreated the
application against the same mounted database and retained the owned ledger.

Launched a separate localhost-only container `hisaab-native-review-20261030` on
127.0.0.1:8024 with current backend, scripts and frontend. Real Chrome preparation
and download returned HTTP 200 application/pdf and saved browser-native.pdf under
ignored data/render-runtime-review/. Mock mode and zero outbound allowance held.
The fixed access code used here is synthetic test data, not a cloud secret.

This closes the earlier local native-renderer and actual browser-download blocker.
Human PDF approval, physical-phone sharing and fresh cloud image/volume behavior
remain separate checks. No Render resources, paid speech requests or public URL.

## Fresh packaged-image verification — 2026-10-31

The previous turn stopped before build completion could be verified, because
automatic approval review hit a usage limit. Resumed through the normal approval
path; the local build now completes successfully. Image hisaab:phone-review
has config digest 404ceef247e09c036d80c5316422e577ef01a6835293e914e88d5391886ba50f.

Started hisaab-fresh-review-20261031 at 127.0.0.1:8025 using only packaged source
and a new named data volume, without source bind mounts. UID/GID 10001. Health
confirms mock=true, call_budget_left=0 and confirm_by_voice=false. Wrong profile
code rejected. Synthetic sample required IDENTITY then FINAL; the ledger remained
empty before each confirmation. After saving, remaining was INR 300. Native PDF
endpoint returned application/pdf with a valid signature. Restarted the complete
container, reused the same profile and verified the same balance plus another
successful PDF response.

Real Chrome then opened the packaged app, prepared the statement and downloaded
fresh-browser-native.pdf (19,541 bytes) to ignored data/render-runtime-review/.
No PDF response interception or fake renderer was used. The synthetic profile
token stays in ignored local test data and is never printed in this report.

Regenerated all three specimens with packaged scripts and WeasyPrint 69.0 / Noto
Sans Devanagari. All five pages rasterized and inspected; no obvious clipping,
broken table pagination or missing glyphs. Fresh artifacts are under ignored
data/render-runtime-review/fresh-specimens/. The human approval field remains
pending. A point-in-time memory snapshot was 85.41 MiB after the first export;
this is not a peak measurement or proof of a 512 MiB cloud capacity limit.

31 focused tests passed again; Ruff and git diff --check passed. No new source
changes required to make the fresh image work. Existing Windows-native rendering
limitations do not apply to this Linux review container.

The human currently has no information about the Render credit terms. No cloud
resource creation is authorized by the local checks: inspect Billing and the
original promotional email for eligibility, expiry and overage before applying
the Blueprint. Cloud volume ownership, HTTPS, backups/restoration and physical
devices remain separate acceptance items.
