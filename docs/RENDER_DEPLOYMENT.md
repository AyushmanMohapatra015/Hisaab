# Protected Render practice deployment

Prepared configuration only. Applying render.yaml creates paid compute and disk
resources. First confirm promotional-credit eligibility, expiry, covered charges
and the Dashboard's actual price/overage terms. No Render resources have been
created by this preparation.

## Reviewed configuration

- One Docker web service, one Uvicorn worker, Singapore region.
- Compute ID `0.5c-512mb`, 1 GB persistent disk mounted at `/data`.
  This is a small practice candidate, not a measured production capacity promise.
  If PDF rendering exceeds available memory, stop and review the cost of a larger
  instance rather than automatically upgrading.
- Database and media under `/data/practice`, separate from local review/live data.
- Mock speech, zero live HTTP-attempt allowance, automatic voice confirmation off.
- Generated private profile-creation access code; no Gnani key is required.
- Health endpoint `/api/health`; manual deployments after initial creation.

The access code gates creation of profiles, not every static page. Existing
profiles use bearer tokens. Do not describe this as private-network hosting or
per-request HTTP Basic protection. Keep the code and profile token private.

References checked 2026-10-30:
[Blueprint fields](https://render.com/docs/blueprint-spec),
[persistent disks](https://render.com/docs/disks).

## Human steps once costs/credit terms are approved

1. Commit and push the reviewed application, render.yaml and launcher to your own
   GitHub repository. Include all runtime source/assets; never `.env`, local data,
   browser artifacts or raw external-agent uploads. No automatic push was made.
2. In the intended Render workspace, choose New > Blueprint and connect that repo.
   Select its reviewed branch. Inspect the proposed service, disk, region and
   actual estimated bill **before** applying it. Verify the current plan ID is
   accepted. Official account/schema validation is still required.
3. After approval, apply the Blueprint. Render builds the repository Dockerfile.
   Keep GNANI_MOCK=1 and CREDIT_CALL_BUDGET=0; do not add the provider key.
4. If startup reports a permission error for `/data`, stop and inspect disk
   ownership for image user UID 10001. Build-time chown can be hidden by a mounted
   disk. Do not remove the disk, use temporary SQLite storage or chmod 777 as a
   workaround. Resolve narrow ownership permissions before testing.
5. Retrieve DEMO_ACCESS_CODE privately from service environment settings. Do not
   paste it into Git, screenshots, build logs or this report.
6. Open the assigned HTTPS URL, then `/app/`, and enter the code. Verify health
   reports mock mode, practice labels appear, and the synthetic example requires
   acknowledgement plus final confirmation before saving.
7. Prepare/download a native PDF and image. Verify Hindi shaping and amounts.
   Restart the service and check that the **same browser profile** still sees its
   synthetic ledger. A new browser is a different identity, not a persistence test.
8. Open the HTTPS `/app/` URL on iPhone Safari. Test navigation, image/PDF download,
   native share cancellation and Home Screen installation. This does not test live
   microphone/STT/TTS, because the protected deployment intentionally stays mocked.

## Remaining gates

Local packaged-image validation passed on 2026-10-31: actual native PDF download,
UID 10001 and same-profile ledger persistence across a container restart using a
named volume. See docs/changes/render-and-native-pdf-readiness.md for evidence.
This does not measure peak resource use or prove cloud-mounted disk permissions.
Render-side schema acceptance, disk ownership, resource use, restart persistence
and actual HTTPS access are separate measured checks after creation. Keep a
SQLite-aware backup procedure; raw copying a live WAL database is not a backup.
Disk storage and compute are not automatically free because a workspace is free.

A live phone session requires a separate reviewed configuration, provider key,
preserved accounting and a new explicit HTTP-attempt cap. The practice launcher
intentionally rejects live settings. Six earlier authorized attempts remain used;
creating another database does not grant a fresh speech allowance.

Final production deployment, real-user consent/acceptance, backups/restoration,
physical Android testing and submission evidence remain separate tasks.
