# Warning policy configuration — 2026-10-29

Settings now construct and validate the same immutable `GatePolicy` used by the
pure warning evaluator. Invalid configuration fails at startup. Integer bounds
accept actual integers and signed ASCII decimal integer environment strings;
booleans, floats, fractional strings and scientific notation are rejected before
Pydantic can coerce them. Duration bounds reject booleans, non-finite values and
non-half-day values. Policy validation checks ordered minimum/maximum bounds and
SQLite integer limits for rupees and the duplicate window.

Defaults: rate 100–3000 rupees, duration 0.5–31 days, receipt ceiling 100000 rupees,
duplicate window 600 seconds. These are warning thresholds rather than new hard
limits on otherwise valid ledger amounts. The relevant environment names are in
`.env.example`.

This completes configuration validation only. Ledger confirmation-stage adapters
have not yet been integrated and do not consume the configured thresholds.
Existing employer acknowledgements, recording retry allowances and mock defaults
remain in place. Do not claim worker-facing G3/G6 enforcement from this task.

Tests were written first: 58 configuration cases failed before implementation;
all 58 pass afterward, alongside the 20 pure policy tests. Cases exercise actual
Settings inputs, environment strings, bounds ordering and unrepresentable values.
