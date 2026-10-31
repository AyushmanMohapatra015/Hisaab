# Solo speech validation

Owner currently has no other speakers. Use self01 for the owner and describe all
results as single-speaker developer validation. This does not replace the brief's
independent 3–5-worker study, establish accent coverage or measure independent
wrong-read-back detection. No new live calls are authorized.

## Record first, spend nothing

Record each item separately using the laptop Sound Recorder or iPhone Voice
Memos. Keep the actual file extension (m4a/ogg/wav etc.); renaming is not conversion.
Aim for a complete short phrase under 25 seconds. Save originals in
data/live-check/solo/originals/. Leave pauses at the start/end short. Use fictional
employers and amounts only. Keep microphone distance reasonably consistent.

| File basename | Speak | Intended check |
| --- | --- | --- |
| solo01-clean | आज शर्मा जी के यहाँ एक दिन काम किया, पाँच सौ दिहाड़ी, दो सौ मिले। | Work 1 × 500; received 200; net change 300. |
| solo02-half | आज वर्मा जी के यहाँ आधा दिन काम किया, छह सौ दिहाड़ी, सौ मिले। | Work 0.5 × 600; received 100; net change 200. |
| solo03-colloquial | आज खान साहब के यहाँ डेढ़ दिन काम किया, चार सौ दिहाड़ी, ढाई सौ मिले। | Work 1.5 × 400; received 250; net change 350. |
| solo04-payment | आज शर्मा जी से तीन सौ रुपये मिले। | Payment 300, not additional earned work. |
| solo05-query | शर्मा जी से कितना पैसा बाकी है? | Balance question, no financial write. |
| solo06-missing | आज शर्मा जी के यहाँ एक दिन काम किया। | Missing rate must not be invented; clarification. |
| solo07-background | Repeat solo01 with ordinary fan/background sound. | Compare with clean recording; label noise descriptively, not an unmeasured dB value. |
| solo08-natural | Explain solo01's fictional situation in your own natural Hindi/Hinglish. | Unscripted phrasing of the same amounts; write down what you actually said afterwards. |

These are intended scenarios, not claims that the current parser or recognizer
passes them. Cumulative balances only make sense in a specified ledger sequence;
per-clip offline evaluation compares intent and proposed operations instead.

After recording, listen to every clip yourself. Write the actual spoken words,
recording date (IST), device, quiet/background label and whether the clip is cut
off. If you misspeak, preserve the original and label it or make a separate take;
do not silently change the transcript to the intended prompt. Confirm that you
agree to upload the selected audio to the speech provider before any live run.

The initial plan in data/live-check/solo/recording-plan.json deliberately records
recordings/review/consent as pending. It is a collection plan, not a valid human
reference file for the live CLI and not measured acceptance evidence.

## Coordinator work after files arrive

1. Inspect and hash originals; convert locally to mono 16 kHz PCM16 WAV without
   overwriting originals. Check actual duration, clipping/truncation diagnostics
   and filenames. No model request is needed for conversion.
2. Prepare per-clip reference JSON in the existing CLI schema using reviewed actual
   transcript/date and explicit truth. Leave any unsupported intended scenario
   as a finding; do not derive supposed ground truth from the model's output.
3. Run offline preflight only. Select a small first batch, ideally solo01–solo03,
   after the owner checks dashboard credits and gives a new explicit attempt cap.
4. Preserve the existing cumulative live usage.db count of six. New authorization
   must specify additional attempts and resulting cumulative cap; retries and TTS
   also consume attempts. Never use a fresh database to reset that count.
5. Compare exact names, dates, day fractions, rates, amounts, intent and operations.
   Record actual failures and refusals, not just successes. Do not write ledger
   entries in diagnostic evaluation. Hearing your own clip is self-review, not
   independent listening or worker usability evidence.
6. Report counts with denominators, e.g. N of M selected cases correct, alongside
   single-speaker/scripted limitations. Keep latency, transcription correctness,
   parser correctness and human TTS intelligibility as separate results.

Collection is free of provider requests; failed uploads may still be charged.
The previous reported INR 0.04 request cost is one observation, not a guaranteed
per-case price. Broader participants and physical-phone testing remain pending.
