# Thursday local interview demo — Hisaab

Use this on the Windows laptop on Thursday, 5 November 2026. The app runs locally in Docker; Render, a public repository, a domain, and a payment card are unnecessary. Keep Docker Desktop open and use the laptop's microphone and speakers or headphones. The browser address is local to this laptop, so screen sharing works, but a phone cannot open that address.

## What is ready and what is authorized

- The earlier real-voice check used **6 Gnani HTTP attempts**. The owner authorized **up to 20 additional attempts total**, counting STT, TTS and retries. The cumulative ceiling is **26**. This is an attempt cap, not 20 guaranteed conversations. A conversation may use several attempts.
- The Thursday live setup keeps the existing `data/live-check/usage.db` mounted as `/data/usage.db`. A new fictional ledger database is used for the demo. **Never replace, reset, delete, or copy over `usage.db` to obtain more calls.** If the cap is reached, switch to practice mode.
- The practice setup uses mock speech, has a zero-call budget, and is entirely separate. It is the rehearsal and backup. Its audio is a beep, not a Gnani voice reply.
- No actual Gnani request is needed to build, start, check health, or open the app. Only the live speech flow can spend attempts. Provider credit balance is separate from the local attempt cap; verify your Gnani account if cost matters.
- Both services bind to `127.0.0.1`, not the hotspot or public internet. Keep `.env`, `data/`, recordings, screenshots with personal details, and API keys out of Git and screen share.

## One-time preparation, ideally the day before

Open **Docker Desktop** and wait until its engine is running. Open **PowerShell**, then run each line in order:

```powershell
Set-Location 'D:\Gnani.ai_Project'
docker version
.venv\Scripts\python.exe scripts\check_thursday_demo.py
```

The preflight must say `PASS_NO_PROVIDER_CALLS`, report the actual previous count, and show a positive `attempts_left_under_cap`. It checks the private `.env` key without printing it. If it says `STOP`, fix the stated condition or use practice mode. Do **not** run `docker compose config` directly: its output can contain the expanded API key. Do not paste `.env` or Docker inspection output into a chat.

Build and start the independent practice service:

```powershell
docker compose -f docker-compose.thursday-practice.yml up --build -d
docker compose -f docker-compose.thursday-practice.yml ps
Invoke-RestMethod 'http://127.0.0.1:8029/api/health' | Select-Object mock,call_budget_left,confirm_by_voice
Start-Process 'http://127.0.0.1:8029/app/'
```

Health should show mock mode and zero available paid calls. Use the on-screen **Work and payment** example. If asked for a demo access code, make sure the address is exactly `http://127.0.0.1:8029/app/`; this dedicated setup has no access code. A fresh fictional profile may need normal onboarding.

Rehearse this visible sequence: select the example, read both proposed entries, reject once and confirm that the ledger did not change; select it again, acknowledge the fictional employer if prompted, explicitly confirm the two entries, inspect the employer ledger and remaining balance (₹300 for ₹500 work and ₹200 payment), and download/open the PDF. Explain that practice data and the beep are simulated. Keep the PDF locally as a fallback artefact. A laptop browser works for this; no phone or deployment is required.

Stop practice after rehearsal:

```powershell
docker compose -f docker-compose.thursday-practice.yml stop
```

Optional live preparation, only if you want to spend part of the 20-attempt allowance before Thursday: run the preflight again, start live as below, make **one** bounded fictional recording, inspect the actual counter afterward, then stop. Do not promise that one recording costs one attempt. There is no automatic speech-call loop in these instructions.

## Thursday: 30–45 minutes before the interview

Connect to reliable internet, open Docker Desktop, and plug in/verify a microphone and an audio output. In PowerShell:

```powershell
Set-Location 'D:\Gnani.ai_Project'
.venv\Scripts\python.exe scripts\check_thursday_demo.py
docker compose -f docker-compose.thursday-live.yml up --build -d
docker compose -f docker-compose.thursday-live.yml ps
Invoke-RestMethod 'http://127.0.0.1:8030/api/health' | Select-Object mock,call_budget_left,confirm_by_voice
Start-Process 'http://127.0.0.1:8030/app/'
```

The health response should show `mock: False`, `confirm_by_voice: False`, and a positive `call_budget_left`. It **does not** prove STT or TTS availability; those are verified by the actual bounded voice flow. The first Docker build may take several minutes. If you already built the image and changed no code, `docker compose -f docker-compose.thursday-live.yml up -d` is enough. Do not run the ordinary `docker-compose.yml` for this demo: it uses different storage.

Keep the browser tab and Docker Desktop running throughout the interview. For a clean presentation, open the live address in a fresh browser profile or an Incognito window that stays open during the whole demo. Browser data can affect the visible ledger/profile. The live demo ledger uses `data/live-check/demo-thursday-20261105.db`; if you rehearse in it before Thursday, it will retain that fictional data. Prefer the practice service for repeated rehearsals.

Check microphone permission in the browser's site controls if recording is blocked. A localhost address can request microphone access. Choose the actual input device in Windows settings. Do a short local microphone check before the call; the app should show recording state. Headphones help prevent the generated reply entering the mic. If audio output is unavailable, show the visible transcription, explicit confirmation and updated ledger, and say plainly that playback is not being demonstrated.

## A concise live demo script

1. **Opening (15 seconds):** “Hisaab is a Hindi voice wage ledger for workers who need a clear record of work and payments. I built the financial write path so a misheard amount is shown for review before it is saved.”
2. **Show the ledger (15 seconds):** point to earned, received and remaining. Explain that this is a fictional demo profile.
3. **Record once:** say clearly in Hindi: **“आज शर्मा जी के यहाँ एक दिन काम किया, पाँच सौ दिहाड़ी, दो सौ मिले।”** Pause, then stop recording. Allow time for network speech processing. This exact sentence is an example, not a guarantee of recognition.
4. **Review the draft:** read out the employer, date, one work day, ₹500 earned and ₹200 payment. If the transcription or parsed amount is wrong, say what is wrong and **reject the draft**. Never confirm an incorrect amount for showmanship. If correct, use the on-screen explicit confirmation; voice confirmation is disabled for this setup.
5. **Show the result:** open the employer ledger and explain ₹500 − ₹200 = ₹300 remaining. Open or download the statement PDF if time allows. Distinguish a generated assistant read-back from the user's recording.
6. **Close (20 seconds):** “The system stores confirmed entries, tracks provenance, and lets a worker inspect a ledger or export a statement. Practice mode is available offline from the provider; live mode calls Gnani's speech services within an explicit budget.”

For a technical question, describe the path in plain language: browser microphone → backend speech-to-text → bounded Hindi statement parsing → draft with exact numbers and employer → human confirmation → SQLite ledger transaction → balance and templated Hindi read-back/PDF. Do not claim broad real-world accuracy or independent worker validation; the available live evidence is a small, owner-run check. The worker-facing wording is templated rather than free-form LLM output.

## Spending and fallback rules

- Check the cap before and after live demonstrations without making a provider request:

```powershell
.venv\Scripts\python.exe scripts\check_thursday_demo.py
Invoke-RestMethod 'http://127.0.0.1:8030/api/health' | Select-Object mock,call_budget_left,confirm_by_voice
```

- Each STT attempt, TTS attempt and retry counts. With a cumulative ceiling of 26 and 6 already used, stop if the remaining count reaches zero or the preflight says `STOP`. Do not increase `CREDIT_CALL_BUDGET`, recreate `usage.db`, move the service to a fresh volume, or use another untracked live setup to bypass the allowance. If Gnani reports insufficient provider credit or an error, stop live attempts and use practice mode.
- If live network, mic, API, or audio fails, state that the live service is unavailable, then start the already prepared mock backup:

```powershell
docker compose -f docker-compose.thursday-practice.yml up -d
Start-Process 'http://127.0.0.1:8029/app/'
```

  State that this is **practice mode** with synthetic data and a mock speech response. Show the reject/confirm flow, ledger and PDF. You can also show the saved fictional PDF from rehearsal. Never present the mock beep as a Gnani voice reply. If Docker or the laptop cannot run, use the saved local screen recording or screenshots and explain they were recorded during a prior test.
- Do not show `.env`, API keys, personal recordings or unredacted account screens while screen sharing. Sharing the browser app and a fictional PDF is enough.

## Stop and resume

After the interview, stop both services:

```powershell
Set-Location 'D:\Gnani.ai_Project'
docker compose -f docker-compose.thursday-live.yml stop
docker compose -f docker-compose.thursday-practice.yml stop
docker compose -f docker-compose.thursday-live.yml ps
docker compose -f docker-compose.thursday-practice.yml ps
```

The services have `restart: no`. Keep the Docker volumes and `data/live-check` intact. **Do not use `down -v`, `docker volume prune`, or delete either ledger or `usage.db`.** To resume, start Docker Desktop, rerun preflight, and use the relevant `up -d` command above. Stopping containers does not refund or reset provider attempts.

## After the demo

Record only truthful evidence: date, browser/OS, fictional utterance, whether the draft matched, whether you rejected/confirmed, ledger/PDF result, and the before/after attempt counts. Do not save a real person's voice or wage details without consent. Physical iPhone/Android testing, broader speaker evaluation, production deployment, and media publication rights remain separate work; this local interview demo does not complete them.
