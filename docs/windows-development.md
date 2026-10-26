# Windows development notes

The supplied doctor output's main failure is real in this session: normal `exec_command` calls fail before PowerShell launches with `helper_unknown_error: setup refresh had errors`. Approved commands outside the sandbox work. No Codex reinstall, global Git exception, sandbox downgrade, Defender exclusion or machine-policy change was performed.

## Repair the Codex installation

The doctor's own recommendation is to repair/reinstall from an approved distribution. For your npm installation, run the configured update in your own terminal:

```powershell
npm install -g @openai/codex
```

Restart Codex, retry its elevated sandbox setup, approve the Windows administrator prompt if permitted, then rerun doctor. A 403 from the version probe does not prove the installed CLI is current or that npm itself is broken.

[Official Windows sandbox guidance](https://learn.chatgpt.com/docs/windows/windows-sandbox) recommends retrying elevated setup and collecting `C:\Users\ayush\.codex\.sandbox\sandbox.log` if failure persists. Do not share `.sandbox-secrets`. The unelevated fallback is weaker and policy-dependent; it has not been enabled here. A Dev Drive is a performance improvement, not evidence that this provisioning failure is fixed. No cause has been established for `helper_unknown_error`.

## Repository ownership

Git reports `.git` owned by `CodexSandboxOffline` when commands run as `ayush`. Session checks use a local, per-command trust declaration:

```powershell
git -c safe.directory=D:/Gnani.ai_Project status --short
```

This does not modify global Git configuration. Do not use `safe.directory=*`.

## Python temp files and audio

This host's existing `pytest-of-ayush` directory denies access. Use the README's disposable workspace-local `--basetemp=data/pytest-local` after creating `data`. The Python virtual environment is `.venv` and Git ignores it.

ffmpeg is absent from the host PATH in this session. Proper mono 16 kHz WAV fixtures work without it; browser WebM conversion requires installing ffmpeg through your approved source or running the provided Docker image.
