# Keypad external proposal review

P0 recovery flow; source reviewed: Agent_Keypad/KEYPAD_RESPONS.txt (33,975 bytes).
No keypad application code has been integrated or tested from this response.

The agent complied with the original stop-if-provenance-is-large instruction.
It supplied a useful contract analysis, pure validator and frontend proposal,
but omitted the backend tables, transactional submit, replay, stage binding,
status/purge/export changes and executable backend tests. Endpoint and App diffs
also contain descriptive placeholders rather than directly applicable patches.

Coordinator review found silent numeric sanitization (5.5 -> 55), missing session
checks on late 409 errors, potential cross-session busy-ref release, insufficient
bounds on direct typed-value calls, and unspecified mixed voice/keypad ordering.
The frontend must remain unintegrated until the real typed-provenance path exists.
Mocked UI tests cannot demonstrate ledger safety.

General additive C1-C5 design accepted within existing user authorization, with
corrections in docs/agents/KEYPAD_FOLLOWUP.md. Follow-up requests backend-first
implementation and corrected frontend diffs, with tests explicitly UNRUN. Plain
record SHA256 is not authentication. No financial hash/schema rewrite permitted.

Human step: send Agent_Keypad/FOLLOWUP.md in the SAME web-agent conversation;
retain original seven source attachments and the previous response as context.
Save continuation as Agent_Keypad/KEYPAD_FOLLOWUP_RESPONSE.txt. If using a new
conversation, attach the seven original uploads and KEYPAD_RESPONS.txt as well.
