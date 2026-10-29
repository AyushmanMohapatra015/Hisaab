# Corpus preflight — 2026-10-29

Evaluation validates all label files before opening its provider client or
processing any clip. Reject duplicate/empty IDs, invalid reference dates,
malformed employer/variant structures, missing/escaping/symlinked audio, oversized
labels/audio and malformed mono 16-kHz WAV input. Compressed audio still requires
the existing conversion validation later. Label count is capped at 1000, label
size 64 KiB and audio size 8 MiB. Intended complete financial operations are
validated with the strict ledger boundary using the label reference date.

This initial preflight expects complete ADD_ENTRIES truth; multi-turn partial
truth schemas remain the next external packet's work. It does not certify human
consent or annotation accuracy. Errors identify the label filename without
printing raw transcripts. Eight focused corpus/evaluation tests pass offline.
No live calls, model changes or speech-accuracy claims.
