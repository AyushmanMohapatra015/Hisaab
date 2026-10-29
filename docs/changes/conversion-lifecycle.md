# Audio conversion lifecycle — 2026-10-29

P0 reliability: a cancelled conversion previously bypassed the timeout handler
and could leave ffmpeg running. Conversion now kills a still-running child and
waits for its exit on success, failure, timeout or cancellation. Cleanup retains
a shielded task through repeated cancellation, then preserves cancellation for
the caller. A child that exits just before kill is handled without a spurious
process-lookup error.

Failed or invalid converted output is removed after process cleanup. The saved
original remains available under its existing retention rules. In-place
conversion is rejected before reading/writing so cleanup cannot remove the input.
The existing valid-WAV copy path, 20-second conversion timeout, 25-second audio
duration cap and ffmpeg output settings remain in effect.

Eight focused tests exercise cancellation, repeated cancellation, timeout,
nonzero process exit, invalid output, successful conversion, valid-WAV copying
without ffmpeg and input-path preservation. These use controlled process doubles;
they do not establish real codec compatibility or live provider behavior.

No financial schema, worker templates, provider fields or statement contracts
changed. Agent 1's statement Part A packet remains suitable for its assigned
scope; integrate its response without replacing this newer conversion module.
