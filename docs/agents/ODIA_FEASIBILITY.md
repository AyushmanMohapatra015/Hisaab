# Odia feasibility — research only, 2026-10-26

No application code, configured language or model has been changed for this investigation.

## What the linked model establishes

The [Gnani Evon v3.3 30B-A3B model card](https://huggingface.co/gnani/gnani-evon-v3.3-30B-A3B) lists Odia among its supported languages, but specifies **text input and text output**. It describes a roughly 30B-parameter MoE model and deployment on server GPUs. Odia text capability therefore does not establish Odia speech recognition or speech synthesis. Its general benchmarks are not a wage-amount accuracy evaluation.

## What the Hisaab voice path needs

| Layer | Current evidence | Implication |
|---|---|---|
| UI, templates, numeric/date/employer rules | Current implementation is Hindi-specific | Odia needs its own reviewed resources and tests; ledger arithmetic can be reused |
| Text understanding | Evon explicitly lists Odia | Potential optional text parser, subject to domain tests and strict validation; not a replacement for the speech layers |
| Speech recognition | [Prisma REST supported languages](https://docs.gnani.ai/api/STT/speech-to-text) do not list Odia in the published language enum/table checked today | No documented Odia STT contract established; do not invent a language code or assume auto-detection solves it |
| Speech synthesis | [Timbre REST language table](https://docs.gnani.ai/api/TTS/tts-inference) does not list Odia in the checked endpoint documentation | No documented Odia spoken read-back contract established |

Absence from these lists does not prove Gnani has no private/beta capability. It means this project's required public speech path is **unverified**, and the linked text model does not close that gap.

## Challenge compatibility and recommendation

The [challenge FAQ](https://www.gnani.ai/internship) says the API platform is the challenge platform and separately says Evon is not on that platform and can be run from requested open weights. The same page broadly mentions models or APIs. Confirm organizer interpretation before relying on a self-hosted Evon or mixed-provider architecture for eligibility; do not infer a blanket prohibition or guaranteed approval from the model card.

Technically, an Odia adaptation of this product is plausible if suitable Odia STT/TTS and native-speaker validation are available. The present all-Gnani API design does not yet have documented support established for that complete loop. Keep Hindi as the delivery path for now. If revisited, first verify both speech directions with Gnani, labelled Odia wage examples, exact number handling, noisy audio and read-back listeners. Then decide whether the quality, hosting cost, latency and contest fit justify a separate language implementation.

Self-hosting a large language model just to translate captions would add operational complexity while leaving the principal speech problem unresolved. No weights have been downloaded and no inference compute has been purchased.
