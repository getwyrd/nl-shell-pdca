# Build notes — issue 163 / filter-mirrored-output

Built on `eb632a8` (main plus #164). "Base" lines are that commit; "new" lines are after the patch.

## What changed

| Where | Change |
|---|---|
| `src/nl_shell/session_terminal.py` base :136, new :140-401 | `OutputFilter`: the filter, its tables and the SGR rewrite, placed next to its peer `_AltScreen` |
| base :199 | one `OutputFilter` per run (`_Ownership.__init__`) |
| base :323-334, new :591-615 | `mirror` filters first; the new `_queue` takes a sequence whole or not at all |
| base :362, new :640-645 | `settle` ends the filter, so an unfinished sequence is dropped with its command |
| `docs/design/specs/pty-protocol/v1.md` base :465, :487, :553 | §6.2 rule, both lists, limits, costs; conformance text |
| `docs/design/architecture/08-crosscutting-concepts.md` base :139-144 | full-screen programs run through the filter |
| `.oss-scanner/threat_model.md` base :170-172, :498-503, :525 | filter recorded; the gap is replaced by what stays open; the condition on #78 is marked met |

`src/nl_shell/session.py` is untouched, and so is `_AltScreen`, so the capture is the base's.

## Why this design

- The terminal gets only text and complete sequences. A sequence cut short by another control is
  dropped rather than passed on: `ESC [` + a removed `ESC [6n` + the text `6n` would otherwise
  become a query. This one rule also covers most differences between terminal parsers.
- `feed` returns units, not bytes, so a full queue cannot cut inside a sequence. The filter can
  also be used for background output (§6.6), as the brief asks.
- Strings are a counter rather than held bytes, so text after byte 4096 appears at once.

## Decisions to check at sign-off

These go beyond the literal "Removed" list, or change something the "Kept" list covers. Each
follows from the invariant and is written in §6.2:

1. **`ESC % …` other than `ESC % G` is removed.** It leaves UTF-8, and then `Û6n` is a query.
2. **`ESC k … ESC \` is removed** (title string of tmux and screen).
3. **More requests are removed** under the brief's heading "Every request the terminal answers":
   `CSI ? … m`, `CSI ? … g`, `CSI ? … S`, `# R`, `# |`, `' |`, `" v`, `$ w`, `$ u`, `& u`, `+ x`,
   `+ p`, and `CSI > … SP q`. They come from my knowledge of xterm, VT and kitty; I did not
   test them against those terminals.
4. **`CSI ? … c` is kept**: on the Linux console it sets the cursor shape and gets no answer.
5. **SGR sequences that contain an 8:** an underline colour `58;5;8` is sent as `58:5:8`, since a
   terminal that doesn't know 58 would read blink and conceal. `38`, `48` and the colon forms are
   unchanged. From an incomplete or unknown colour on, the rest of the sequence is dropped.
   Parameters over 999 are dropped (a parser that overflows could read 8).
6. **CSI with parameters in no standard form is dropped**, and so is any CSI or escape sequence
   longer than 4096 bytes.
7. **An ESC that is byte 4096 of a string is dropped with it**, whatever follows. The brief's two
   rules (exact bound, ESC starts a new sequence) meet there; the bound wins.

An invalid or unfinished character at the end of the output (`caf\xe9`) reaches the terminal only
when the next byte or the end of the run comes.

## Ruled out

- Extending `render.py`: it would destroy colours (brief).
- Dropping raw bytes at the queue limit and remembering a "cut" state: the units already do it,
  at about 15 lines in `_queue`.
- Writing CAN to a stalled terminal at the end of a run: it does not take bytes, and the brief
  accepts this limit.

## Tests

- `run-verify.sh`: PASS. Green 76 of 76; red 20 of 76 with the production hunks reverted.
- `run-suite.sh`: **5 failed, 7831 passed, 2 skipped, so the gate printed T3 FAIL here.** The five
  are in `test_teacher_client.py` and `test_teacher_endpoint.py`. My sandbox refuses
  `socket(AF_UNIX)` with EPERM (a one-line Python call fails the same way), and the patch does
  not touch that code. I could not run them without the sandbox; Check's own T3 run must confirm.
  After that run only one line break in architecture §8.4 changed.
- An extra throwaway fuzz run: 400,000 random streams gave the same result whole and split,
  filtering twice changed nothing, and no listed sequence got through.
- Speed for 1 MB: plain text about 1 ms, colour-heavy output about 0.3 s, worst case tried 0.55 s.
- `docs_links.py`, `adr_index.py`, `git diff --check` and gitleaks on the patch are clean. The
  repository configures no formatter. The commit hook itself was not run, as nothing was committed.

### Refuting the tests

- **(a) Genuine red? Yes.** With the production hunks reverted, the brief's `printf` arrives
  unchanged, 60 of the listed cases arrive unfiltered end to end, and the full-queue tests show a
  joined `ESC [6n`. Those use existing API. The 7 filter-only tests fail on the missing class
  instead, so they are not independent evidence of the defect.
  The four stalled-terminal cases, and the full-queue cases with room for 0 or 5 bytes, also pass
  without the fix. They guard behaviour that must stay.
- **(b) Production path? Yes.** The end-to-end tests go through `Session.run(…, terminal=…)` with a
  real bash. The queue tests drive the real `_Ownership` and play only the session's loop.
- **(c) Fixture includes the fault? Yes.** The tests print the hostile sequences, really fill the
  1 MiB queue, and force a real short write inside a sequence through a one-page pipe. My first
  version of that last test did not: a pipe takes a write of up to 4096 bytes whole or not at
  all. It now queues the output behind a full pipe first.

Not tested: a real terminal emulator, and `vim`, `less` or `htop` themselves. To check by hand,
run them through `Session.run(…, terminal=Terminal(0, 1))` in a real terminal and look for correct
drawing and any pause at start.
