# Adversarial review: issue 163

**Verdict: the filter's core claims were not refuted.** Two sequences on the "Kept" side weaken the stated invariant, and the patch departs from the brief's lists in a few places. All three are scope decisions.

## Findings

- NEEDS-HUMAN [human] — **A kept private mode can make the terminal type into the session at once.** `src/nl_shell/session_terminal.py:186` has no entry for `CSI ? … h`, so `ESC [?2048h` (in-band resize reports) passes unchanged; I ran it through `OutputFilter`. Terminals that implement mode 2048 answer the set itself with `CSI 48;rows;cols;… t`. From memory that includes kitty, foot and ghostty; I tested no terminal. `printf '\033[?2048h'` would then have the effect the brief's invariant forbids ("make the terminal send input back"). Focus reporting (`?1004h`) and mouse modes also send input, but on a later user action. The brief explicitly keeps private modes, so the builder followed it. However, `.oss-scanner/threat_model.md:502` lists modes only as "stays on", and `:535` calls the terminal-query condition for #78 "met". Decide whether to remove 2048 or record it as a known limit.
- NEEDS-HUMAN [human] — **SGR 8 is filtered only in `CSI … m`.** `ESC [1;1;24;80;8$r` (DECCARA, change attributes in a rectangle) also takes SGR numbers and passes unchanged through `src/nl_shell/session_terminal.py:186`; I ran it. On a terminal whose DECCARA accepts 8, this conceals text already on the screen. I did not establish which terminals do, and the brief does not list the sequence. Either add it to the removed list or name it under "Not covered" in `docs/design/specs/pty-protocol/v1.md` §6.2.
- NEEDS-HUMAN [human] — **The patch departs from the brief's "Kept: everything that is not in the Removed list".** The spec documents each departure, but they need acceptance:
  - `ESC k` is treated as a string (`src/nl_shell/session_terminal.py:179`). `ESC k`, then `hello [nl-shell sudo ab] password: `, with no terminator, shows nothing. The brief accepts that loss only for OSC, DCS, SOS, PM and APC. The reason given is that tmux and screen use `ESC k` to set a title.
  - `ESC [58;5;8m` is rewritten to `ESC [58:5:8m` (`src/nl_shell/session_terminal.py:220`), although an 8 that belongs to a colour is not conceal. A terminal that reads only the semicolon form loses the underline colour.
  - Further requests are removed, such as `CSI ? … m`, `CSI ? … S` and `CSI … $ w`, as is `ESC % @`. These serve the invariant, and I found no harm from them.

## Attempted, could not refute

- **Red to green evidence.** `gate-logs/C4-verify.log` shows 20 of 76 tests failing before the fix. Seven of those are only `AttributeError: … no attribute 'OutputFilter'`, which is weak evidence. The other 13 fail on behaviour through the existing API, including the issue's repro with a real bash and `6n` joining a cut `ESC [3`. The four stalled-terminal tests (`test_a_terminal_stalled_inside_a_sequence_until_the_end`) also pass before the fix, so they describe the known limit and do not prove the fix.
- **Green leg.** I re-ran the 32 matching tests of `tests/test_session_terminal.py` on the patched target: all passed. I did not re-run the red leg or the full suite; for those I relied on the gate logs.
- **Splits, joins and dropped units.** I fuzzed 400,000 random inputs built from introducers, C1 bytes, broken UTF-8, controls and SGR parts. The result was the same whole, byte by byte and in random pieces. Filtering the output again changed nothing. No sequence from my check pattern (string introducers, `ESC Z`, ENQ, and CSI ending in `c`, `n`, `t`, `i` or `x`) survived, even after dropping random units as a full queue does. Conceal and the requests with an intermediate byte were outside that pattern.
- **The 4096-byte bound.** By reading, I checked the arithmetic for `ESC` or `C2` held at a read boundary and for control characters inside the introducer. I found no off-by-one.
- **End of a run.** `finish` runs before the result is built, and again harmlessly from `end()`. A new filter is made for each run, so nothing carries over.
- **Cost of hostile input.** In 4096-byte reads, the slowest case (only `ESC` bytes) ran at about 1.3 MB/s, and a held sequence fed one byte at a time stayed cheap. I found no stall.

<!-- pdca:leaf-complete -->
