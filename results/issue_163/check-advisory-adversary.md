# Adversarial review: issue 163 / filter-mirrored-output

**Result: attempted to refute the evidence, the fix and the round-3 carry-forward; could not.** No finding needs a human or another build round. Two small documentation notes are at the end.

## Refutation attempts that failed

- **Red→green evidence** (`target/tests/test_session_terminal.py:979` on). I re-ran 53 of the 161 tests (selected with `-k`), with a real bash. Patched tree: 53 passed. Pre-fix source with the new test file: 20 failed, 33 passed. I did not re-run the other 108; for those I rely on `gate-logs/C4-verify.log` (86 of 161 red, no setup or collection errors).
- **"Red only because `OutputFilter` does not exist."** This is true of many of the 86, for example the 45 string-bound cases, which call the new class directly. It does not carry the proof: the issue's own example, both spellings of the end-to-end table, the split-write test and the partly-written-sequence tests use the existing API and fail on the bytes the terminal received.
- **Filter bypass** (`target/src/nl_shell/session_terminal.py:273-428`). I ran about 1.07 million random inputs through the filter and read the result with a separately written UTF-8 terminal parser. Each input was fed whole and in random 1 to 3 byte pieces, and again with random units dropped, as a full queue does. There were no whole/split differences, no string or CSI left open at the end, and no sequence from the "Removed" list. The 13 printed hits are my checker being too broad: they are forms such as `CSI > $ q` and `CSI > # q`, which are not the listed `CSI > q`.
- **Round-3 carry-forward.** `$r`, `$t`, `#S` and mode 2048 are in the code (`session_terminal.py:186-214`, `:254-270`), in spec §6.2 and in the tests in both spellings, including 2048 combined with other modes. The stall limit now says "a prefix of what was queued". The threat model's "is met" sentence (`target/.oss-scanner/threat_model.md:545`) names its remaining exception, `CSI ? … c`.
- **Queue cuts and stalls** (`session_terminal.py:627-639`). Sequences are queued whole or not at all, and later overflow never removes the rest of a partly written one. The leftover after a stall through teardown is the limit the brief accepts, and it is documented.
- **Slow input.** 1 MiB of random bytes takes about 0.15 s, 1 MiB of bare `ESC` about 0.7 s, and 150,000 conceal sequences about 0.3 s. I found no blow-up.

## Notes (no action required for sign-off)

- `target/docs/design/specs/pty-protocol/v1.md:512-516` says parameters over 999 and the tail after an unknown colour go "in a sequence with an 8". The code also does this when there is no 8, because `_conceals` counts any number over 999 (`session_terminal.py:221`): `ESC [31;1000m` becomes `ESC [31m`, and `ESC [1000;38;3;31m` is dropped whole. The behaviour was accepted at the last sign-off; only the wording is narrower than the code.
- `target/docs/design/specs/pty-protocol/v1.md:554` lists the kept sequences that can make a terminal send input as focus, mouse, locator and `CSI ? … c`. The list is not complete: `ESC [?2031h` (colour-scheme change reports) also passes unchanged. From my knowledge of that mode, not tested on a terminal, it reports on a later theme change, so it is the same kind of accepted limit as 1004.

## Not checked

- No real terminal emulator was used. What a terminal does with a kept sequence is judged from my parser model and general knowledge.

<!-- pdca:leaf-complete -->
