# Temporary personal-hotspot iPhone review

Prepared 2026-10-31 for hotspot IPv4 172.20.10.3. This is not deployment. Stop these
services before leaving the personal hotspot; the address may change on reconnect.
No firewall/network-profile or Windows certificate-trust changes were made.

The app is bound only to 172.20.10.3:8443, with a new synthetic practice volume.
Public-certificate download is bound to 172.20.10.3:8041. Other devices on that
hotspot may be able to reach these ports; use a strong hotspot password and only
your own connected devices. No university network exposure is intended.

## On the iPhone

1. Keep the laptop connected to your personal hotspot. In Safari open
   http://172.20.10.3:8041/hisaab-phone-test-ca.cer.
2. Allow downloading the certificate. Open Settings > Profile Downloaded (or
   General > VPN & Device Management) and inspect it. The certificate must be
   named **Hisaab Local Phone Test CA**. It is only a local test CA, not MDM,
   remote management, VPN or account enrolment. Install only this expected item.
3. Trusting a CA is a device security change: this CA can authenticate certificates
   it signs. Its private key stays in ignored local test files, never in the public
   download directory or the application container. If iOS blocks installation
   through device-management policy or security protection, stop and report the
   message rather than weakening device protection.
4. To enable SSL trust, use Settings > General > About > Certificate Trust Settings
   and enable full trust only for **Hisaab Local Phone Test CA**. No trust has been
   installed automatically. Apple instructions:
   https://support.apple.com/en-gb/102390 and https://support.apple.com/en-in/102400.
5. Open https://172.20.10.3:8443/app/ in Safari. It should open without a certificate
   warning after trust is configured. Do not continue through an unexplained warning.
6. Demo access code: `hisaab-phone-test-2026`. This is a synthetic practice service;
   use fictional data only. It plays beep audio, not live speech recognition.
7. Follow the phone matrix in ACCEPTANCE_RUNBOOK.md: English/Hindi layout, work
   example, explicit confirmations, PDF/image download, share cancellation and
   optional sharing to your own destination, then Add to Home Screen if available.

Root CA SHA256 fingerprint:
2A:D3:30:A2:6F:80:F1:0D:E7:92:49:48:15:2C:68:69:BA:66:54:27:41:D3:BB:BC:76:A6:0D:46:6A:F5:84:97.
Root lifetime: three days; server certificate: two days. Expiry does not stop
containers or remove the installed profile automatically.

If either address does not load, report the exact Safari error. Laptop reachability
does not prove phone routing; no blanket firewall allowance or disabled protection
is an authorized workaround. No public tunnel was opened.

## Finish and clean up

After the certificate downloads, the certificate server can be stopped:

```powershell
docker stop hisaab-phone-cert-20261031
```

At the end, stop HTTPS before switching networks:

```powershell
docker stop hisaab-phone-https-20261031
```

On iPhone remove **Hisaab Local Phone Test CA** from General > VPN & Device
Management, confirming its trust is gone. Do not remove university or other device
profiles. No Windows root removal is needed because none was installed. Keep test
keys/archives out of Git; remove the retired test-key directory only after the
containers have stopped and their paths have been reviewed. Existing laptop app
at 127.0.0.1:8025 and its ledger are separate and remain available.

## Verified versus pending

Verified locally with normal CA validation: TLS chain, hotspot IP SAN, app page,
public certificate bytes, mock mode and zero allowance. The container health probe
verifies the CA chain over loopback without hostname matching; the external-IP
probe performs hostname/IP verification. Private files are Git-ignored. Physical
iPhone reachability, trust, downloads, sharing and installation remain human tests.
This does not authorize further STT/TTS calls or establish a live phone test.
