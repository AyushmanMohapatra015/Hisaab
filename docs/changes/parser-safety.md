# Parser safety fixes — 2026-10-26

P0.4/P0.5: fixed two independently reproduced amount-interpretation errors.

- Range punctuation and uncertainty markers are checked before numeric token extraction, including during field clarification. `दो-तीन सौ` must not lose its range token and become 100.
- Negated work/payment statements and negated clarification answers now fail conservatively. `पाँच सौ नहीं मिले` cannot become a positive receipt. Clause-level negation understanding remains future work: mixed statements containing negation ask the worker to repeat rather than silently storing a partial interpretation.
- Exact positive amounts and the existing number-parser vectors retain their behaviour.

Regression tests cover ranges in rate/payment/day clarification, negative values, negation, unchanged pending input and valid positive clarification. This does not complete the broader grounding, provenance or conversation assignment in the external Agent 1 snapshot. That snapshot predates these fixes; proposed patches must be reconciled with current source.
