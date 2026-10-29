# Corpus format

No human audio has been recorded yet. Put one JSON label per situation/speaker/device alongside the audio. Do not commit recordings or personal data. Example:

```json
{
  "id": "card01-speakerA-phone1",
  "reference_date": "2026-10-26",
  "speaker_id": "spk01",
  "device_label": "phoneA",
  "speech_type": "worker",
  "consent_recorded": true,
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

## Ten-Recording HUMAN Collection Guide (Paired Prisma v2.5 vs v3.0 Probe)

Before any live comparison is authorized, collect **10 consented synthetic-ledger recordings** (no real personal data or real debt records):

1. **Consent & Anonymity:** Record explicit verbal/written consent in private notes. Use bounded anonymous IDs in labels (`"speaker_id": "spk01"`, `"device_label": "phoneA"`, `"consent_recorded": true`). Separate real worker speech (`"speech_type": "worker"`) from team/scripted speech (`"speech_type": "scripted"`).
2. **Speaker & Device Diversity:** Use at least **two phone labels** (`phoneA`, `phoneB`) and multiple speakers where available.
3. **Ten-Clip Synthetic Content Matrix:**
   - `clip01`–`clip03`: Single work entries with standard rates and integer/half days (`एक दिन`, `डेढ़ दिन`, `ढाई दिन`) for synthetic employers (`शर्मा जी`, `वर्मा कंस्ट्रक्शन`).
   - `clip04`–`clip05`: Colloquial fractions and compound amounts (`सवा सौ`, `साढ़े तीन सौ`, `पौने दो सौ`, `पंद्रह सौ पचास`).
   - `clip06`–`clip07`: Combined work + payment or advance (`आज काम किया पाँच सौ दिहाड़ी और दो सौ एडवांस मिले`) and relative dates (`कल`, `परसों`, weekday names).
   - `clip08`: Balance query for a specific synthetic employer (`शर्मा जी का कितना बाकी है`).
   - `clip09`: All-employer summary query (`सबका हिसाब बताओ`).
   - `clip10`: Confirmation/negation or undo command (`हाँ सही है` / `आखिरी वाला हटाओ`).
4. **Clean & Derived Variants:** Keep the original 16 kHz mono PCM WAV as `clean` and derive deterministic `noise10` (10 dB SNR), `noise5` (5 dB SNR), and `tel8k` (8 kHz telephone band-limited, resampled to 16 kHz WAV) while preserving the same `id`, `reference_date`, and `truth`.
5. **Independent Review:** Every clip must have a human-verified verbatim Devanagari transcript and checked `truth` (`intent`, `ops` with exact `date`, `days`, `rate_inr`, `amount_inr`, `employer`) before running STT.

### Offline & Cache-Only Commands (Zero Live Calls)

```powershell
# Single-model mock evaluation
.venv/Scripts/python.exe eval/run_eval.py --corpus eval/corpus --variants clean --out eval/report.md

# Paired prisma-v2.5 vs prisma-v3.0 mock comparison
.venv/Scripts/python.exe eval/compare_models.py --corpus eval/corpus --variants clean --out eval/comparison.md

# Read existing live caches offline without credentials or budget writes
.venv/Scripts/python.exe eval/compare_models.py --corpus eval/corpus --variants clean --cache-only --cache-source live --out eval/comparison_cached.md
```

### Acceptance Matrix for Model Comparison

| Dimension | Requirement before considering any default change |
|---|---|
| Complete pairs | 100% of planned `(clip, variant)` pairs accounted for in denominators; failures never dropped |
| Model provenance | `observed_model` and `model_provenance` recorded per clip; `stt_model_mismatch` is zero |
| Exact amounts & dates | `prisma-v3.0` matches or improves exact `amount_inr`/`rate_inr`/`days`/`date` on clean and noisy speech |
| Unflagged mismatches | Zero increase in unflagged parse mismatches (`unflagged_mismatch`) |
| Paired live latency | `p50`/`p95` compared on equivalent successful live pairs (`N` reported, mock excluded) |
| Credit burn | Dashboard credit delta measured before/after under approved `CREDIT_CALL_BUDGET` |

**Unresolved Human Prerequisites:** No human recordings have been collected yet, no live API credentials are configured in Git, and no live provider calls or accuracy/latency measurements have been made.
