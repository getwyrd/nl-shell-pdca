# Build notes: issue 163 / filter-mirrored-output (iteration 3)

Built on `eb632a8` (main plus #164). "Base" lines are that commit; "new" lines are after the patch.

## What this iteration changes

The carry-forward: a carriage return between `ESC` and `]` was lost, and the test expected the loss.

- **Cause:** the string branch of `OutputFilter._sequence` returned before the step that keeps
  control characters from inside a removed sequence.
- **Fix:** `src/nl_shell/session_terminal.py` new :372. The branch now marks the introducer as
  removed and goes on to that common step (new :396-400). One line changed. It covers OSC, DCS,
  SOS, PM, APC and the tmux title alike. Controls inside the string itself still go with it.
- **Tests:** the wrong vector is corrected and four are added (`tests/test_session_terminal.py` new
  :1085-1092), run through a real bash and through the filter in pieces. A new test (new :1286)
  covers the 4096 bound and the end of a run with a control in the introducer.
- **Spec:** `docs/design/specs/pty-protocol/v1.md` new :519-522 states the rule for string
  introducers too.

The kept control still counts toward the 4096 bytes. The brief says "exactly the first 4096 bytes are
dropped"; for a control inside the introducer I followed the carry-forward instead, and the spec says so
(new :531-533).

Everything else is iteration 2's patch, applied unchanged. I read that patch, its build notes and its
review, because the carry-forward points at them. I did not open `deferred-findings.json`.

## What changed in total

| Where | Change |
|---|---|
| `src/nl_shell/session_terminal.py` base :8, :46 | module docstring and `__all__` |
| base :136, new :140-401 | `OutputFilter`, its tables and the SGR rewrite, next to its peer `_AltScreen` (base :97) |
| base :199, new :466 | one `OutputFilter` per run |
| base :323-335, new :591-612 | `mirror` filters first; the new `_queue` takes a sequence whole or not at all |
| base :365, new :644-646 | `settle` ends the filter, so an unfinished sequence is dropped with its command |
| `docs/design/specs/pty-protocol/v1.md` base :464, :487, :554 | §6.2 rule, both lists, limits, costs; conformance text |
| `docs/design/architecture/08-crosscutting-concepts.md` base :141 | full-screen programs run through the filter |
| `.oss-scanner/threat_model.md` base :172, :498-503, :525 | filter recorded; the gap is replaced by what stays open; the condition on #78 is marked met |
| `tests/test_session_terminal.py` base :981 | new tests only; no existing test changed |

`src/nl_shell/session.py` and `_AltScreen` are untouched, so the capture is the base's.

## Why this design

- The terminal gets only text and complete sequences. A sequence cut short by another control is
  dropped: `ESC [3` + a removed `ESC [6n` + the text `6n` would otherwise become a query.
- `feed` returns units, not bytes, so a full queue can't cut inside a sequence. The class does not
  depend on a run, so background output (§6.6) can use it later.
- A string is a counter, not held bytes, so text after byte 4096 appears at once.

Ruled out:

- Copying the "keep the controls" step into the string branch: 3 more lines and a second place for
  the same rule, which is how the CR got lost.
- Extending `render.py`: it would destroy colours (brief).
- Dropping raw bytes at the queue limit and remembering a "cut" state: that needs a second parser
  state beside the filter's, while `_queue` is 13 lines.
- Writing CAN to a stalled terminal at the end of a run: it does not take bytes, and the brief
  accepts this limit.

## For the human at sign-off

Unchanged from iteration 2, because the driver deferred the judgment findings:

1. **SGR sequences that hold an 8 or a number over 999 are rewritten.** `58;5;8` is sent as
   `58:5:8`, because a terminal that doesn't know 58 would read blink and conceal. `1000;31`
   becomes `31`, because a parser that overflows could read 8.
2. **Private mode 2048 passes** (in-band resize reports). Terminals that have it may answer the set
   itself. The brief keeps private modes. If you want it removed, the threat model's "met" at new
   :535 depends on it.
3. **DECCARA (`CSI … $ r`) passes.** It may conceal text already on the screen on some terminals.
4. **More is removed than the brief lists:** `ESC k` titles, `ESC %` other than `ESC % G`, the rarer
   requests in §6.2, and CSI with parameters in no standard form. The list of requests is from
   knowledge of xterm, VT and kitty, not from tests against them.
5. **Prefix after an earlier loss.** If the queue overflowed earlier in the run, a later stall leaves
   a prefix of what was queued, not of all filtered output. §6.2 does not say so.

An `ESC` that is byte 4096 of a string is dropped with it, whatever follows: the exact bound wins over
"an ESC starts a new sequence". An invalid or unfinished character at the end of a read (`caf\xe9`) is
shown only when the next byte or the end of the run comes.

## Tests

- **`run-verify.sh` on the final patch: PASS.** Green 159 of 159; red 86 of 159 with the production
  hunks reverted.
- **`run-suite.sh`: 5 failed, 7914 passed, 2 skipped, so the gate printed T3 FAIL here.** The five are
  in `test_teacher_client.py` and `test_teacher_endpoint.py`. My sandbox refuses
  `socket(AF_UNIX)` with EPERM. The same five fail the same way with the patch reverted. Check's own
  T3 run must confirm.
- **Only this iteration's line undone:** 9 of the 14 table and introducer tests fail, among them the real-bash test, which names all
  five introducer vectors. With the line back they pass.
- **Search for siblings of the lost CR (throwaway):** I wrote a separate model of a terminal's parser
  and compared what it does with the raw and with the filtered stream, for 3.5 million random
  streams, whole and byte by byte. No control, character or kept sequence was lost or added, and
  no removed sequence was left. SGR is left out of that comparison (it is rewritten on purpose; the
  tables cover it), and the streams are too short to reach the 4096 bound. With the fix undone the
  model reports the loss at once. The model shares my reading of how terminals behave.
- `docs_links.py`, `adr_index.py`, `git diff --check` and gitleaks (patch and every touched file) are
  clean. The repository configures no formatter. The commit hook itself was not run, as nothing was
  committed.

The fuzz script is still in the worktree as the untracked file `.pdca-fuzz.tmp.py`. It is not in the
patch.

### Refuting the tests

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks and 86 tests fail; the
  end-to-end ones use existing API and carry the red. Tests that use `OutputFilter` directly fail
  there because the class is missing, so they are not independent evidence of the defect. This
  iteration's line was also undone alone (above). The stall tests, and the full-queue tests with room
  for 0 or a whole sequence, also pass on the base: they guard behaviour that must stay.
- **(b) Production path? Yes.** The end-to-end tests go through `Session.run(…, terminal=…)`. The
  queue tests drive the real `_Ownership` and stand in only for the session's loop.
- **(c) Fixture includes the fault? Yes.** The hostile sequences are really printed, the 1 MiB queue
  is really filled, and a one-page pipe forces a real short write inside a sequence. Each such
  test asserts that the cut happened where intended.

**Not tested:** a real terminal emulator, and `vim`, `less` or `htop` themselves. To check by hand, run
them through `Session.run(…, terminal=Terminal(0, 1))` in a real terminal and look for correct drawing
and any pause at start.
