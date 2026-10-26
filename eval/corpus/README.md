# Corpus format

No human audio has been recorded yet. Put one JSON label per situation/speaker/device alongside the audio. Do not commit recordings or personal data. Example:

```json
{
  "id": "card01-speakerA-phone1",
  "reference_date": "2026-10-26",
  "employers": ["शर्मा जी"],
  "variants": {"clean": "card01-clean.wav", "noise10": "card01-noise10.wav"},
  "truth": {
    "intent": "ADD_ENTRIES",
    "ops": [
      {"kind":"WORK", "employer":"शर्मा जी", "date":"2026-10-26", "days":1, "rate_inr":500},
      {"kind":"PAYMENT", "employer":"शर्मा जी", "date":"2026-10-26", "amount_inr":200}
    ],
    "query": null,
    "missing": [], "flags": [], "source": "rules"
  }
}
```

Truth is the situation's intended meaning, not a repaired STT transcript. Include speaker pseudonym, phone label and recording consent separately in private notes. Pending-turn confirmation and clarification scenarios need conversation fixtures; the initial evaluation harness measures isolated utterances only.

Run offline with `GNANI_MOCK=1` and an explicit SHA-keyed mock manifest. To evaluate real speech, use `--live --max-calls 75` after setting a nonzero persistent HTTP-attempt cap. The harness refuses network use without `--live`. The main application still refuses dual-pass configuration until G2 is implemented; compare independent runs with explicit language/boost settings.
