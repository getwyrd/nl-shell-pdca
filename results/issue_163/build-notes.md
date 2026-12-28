# Build notes: issue 163 / filter-mirrored-output (iteration 4)

Built on `eb632a8` (main plus #164). "Base" lines are that commit; "new" lines are after the patch.
This is iteration 3's patch plus the changes in the first table. I read that patch, its notes, its
reviews and `deferred-findings.json`, because the carry-forward asks to keep the rest of the patch.

## What this iteration changes

| Carry-forward item | Where |
|---|---|
| Remove DECCARA `CSI … $ r` and DECRARA `CSI … $ t`, whatever their parameters | `src/nl_shell/session_terminal.py` new :198-199 |
| Remove XTTITLEPOS `CSI # S` | new :204 |
| Take mode 2048 out of `CSI ? … h`, keep the other modes, drop the sequence if none is left | new :254-270, called next to the SGR rewrite (new :407-424) |
| Add them to the §6.2 lists | `docs/design/specs/pty-protocol/v1.md` new :502, :504-508, :516-517, :533 |
| Name 1004, mouse and `CSI ? … c` as known limits | §6.2 new :554-559; `.oss-scanner/threat_model.md` new :507-517 |
| Correct the stall limit | §6.2 new :551-553 |
| Is the statement on #78 "is met" true? | reworded, see below; threat model new :545 |
| Tests, both spellings | `tests/test_session_terminal.py` new :1047-1057, :1072-1075, :1124-1129, :1594 |

The tables' `ESC` cases are turned into the UTF-8 C1 spelling by the test itself, so each new entry
runs in both, through a real bash and through the filter whole and in pieces of 1, 2 and 3 bytes.

**#78's condition.** It asks that the filter "(OSC 52, terminal queries) is applied to the §6 mirror".
It is applied, so "is met" holds. A flat claim that no query gets through would not: `CSI ? … c` may
be one on some terminals. The sentence now says so and points at the limits.

**Three choices the carry-forward leaves open:**

- 2048 is also matched with leading zeros, in a colon group (`2048:1`), and as any number that is
  2048 modulo 65536 (`67584`), for parsers whose numbers wrap. I know of no mode with such a number.
- Because `CSI ? 2048 l` only switches the mode off, it is kept.
- The known limit also names the DEC locator controls (`CSI … ' z`, `' {`, `' w`). They report on
  pointer actions like the mouse modes, and the brief keeps what it does not list.

## What changed in total

| Where | Change |
|---|---|
| `src/nl_shell/session_terminal.py` base :8, :46 | module docstring and `__all__` |
| base :136, new :140-428 | `OutputFilter`, its tables and rewrites, next to its peer `_AltScreen` (base :97) |
| base :199, new :493 | one `OutputFilter` per run |
| base :323-335, new :618-639 | `mirror` filters first; `_queue` takes a sequence whole or not at all |
| base :365, new :671-673 | `settle` ends the filter, so an unfinished sequence is dropped with its command |
| `docs/design/specs/pty-protocol/v1.md` base :464, :487, :554 | §6.2 rule, both lists, limits, costs; conformance text |
| `docs/design/architecture/08-crosscutting-concepts.md` base :141 | full-screen programs run through the filter |
| `.oss-scanner/threat_model.md` base :172, :498-503, :525 | filter recorded; the gap is replaced by what stays open; the condition on #78 |
| `tests/test_session_terminal.py` base :981 | new tests only; no existing test changed |

`src/nl_shell/session.py` and `_AltScreen` are untouched, so the capture is the base's.

## Why this design

- The terminal gets only text and complete sequences. Otherwise `ESC [3`, a removed `ESC [6n` and the
  text `6n` would join into a query.
- `feed` returns units, not bytes, so a full queue can't cut inside a sequence. The class does not
  depend on a run, so background output (§6.6) can use it later.
- A string is a counter, not held bytes, so text after byte 4096 appears at once.

Ruled out:

- Removing DECCARA and DECRARA only when an attribute is 8: the carry-forward says always.
- A separate rewrite branch for `?h`: it would repeat the 7 lines that keep the control characters
  inside a rewritten sequence, so both rewrites share them.
- Extending `render.py`: it would destroy colours (brief).
- Writing CAN to a stalled terminal at the end of a run: it does not take bytes.

## For the human at sign-off

1. **Focus reports may come at once on some terminals.** You kept 1004 as reporting on a later user
   action. From memory, older tmux versions send the focus state as soon as 1004 is set, which is the
   reason 2048 was removed. tmux is not installed here, so I could not test it. §6.2 and the threat
   model say "may, not tested". 1004 is kept, as you decided.
2. **Accepted by you and unchanged:** `58;5;8` to `58:5:8`, dropping SGR numbers over 999, removing
   `ESC k` titles and the other extra requests.
3. An `ESC` that is byte 4096 of a string is dropped with it: the exact bound wins over "an ESC starts
   a new sequence". A control character inside an introducer is shown although it counts toward the
   4096 bytes (iteration 2's carry-forward; §6.2 says so).

## Tests

- **`run-verify.sh` on the final patch: PASS.** Green 161 of 161; red 86 of 161 with the production
  hunks reverted.
- **`run-suite.sh`: 5 failed, 7916 passed, 2 skipped, so the gate printed T3 FAIL here.** The five are
  in `test_teacher_client.py` and `test_teacher_endpoint.py` and end in
  `PermissionError: [Errno 1]`. My sandbox refuses `socket(AF_UNIX)` with that error (checked on its
  own). I did not rerun them with the patch reverted. **Check's own T3 run must confirm.** The run was
  before the last edits, which touched only docs and one kept test case.
- **List against xterm's documentation:** I ran every control sequence in the installed
  `ctlseqs.txt` through the filter. All that it describes as a request or report are removed, except
  the reports that follow a user action (limit above). It documents attribute 8 for both rectangle
  controls and an answer for `CSI # S`. This covers xterm only; for kitty, foot and others the list
  is from memory.
- **Fuzz (throwaway):** 5.0 million short random inputs, 1.3 million with something to remove, checked
  against a separate small parser. It knows the control strings, the main requests and this
  iteration's additions, not SGR. None of these was left, whole, split or with random units dropped.
  The model shares my reading of how terminals behave and does not reach the 4096 bound.
- `docs_checks.py`, `docs_links.py`, `adr_index.py`, `git diff --check` and gitleaks on every touched
  file are clean. The repository configures no formatter. The commit hook itself was not run, as
  nothing was committed.

### Refuting the tests

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks and 86 tests fail; the
  end-to-end ones use existing API and carry the red. Tests that use `OutputFilter` directly fail
  there because the class is missing, so they are not independent evidence. For this iteration's
  part, I ran the new tests on iteration 3's code first: 10 tests failed (the real-bash test and the
  four split sizes, each in both spellings), and each named all ten new removed cases.
  `test_a_stall_after_an_overflow…` passed there: it backs the corrected §6.2 text, not a code change.
- **(b) Production path? Yes.** The end-to-end tests go through `Session.run(…, terminal=…)`. The
  queue tests drive the real `_Ownership` and stand in only for the session's loop.
- **(c) Fixture includes the fault? Yes.** The sequences are really printed by bash, the 1 MiB queue is
  really filled, and a one-page pipe forces a real short write inside a sequence.

**Not tested:** a real terminal emulator, and `vim`, `less` or `htop` themselves. To check by hand, run
them through `Session.run(…, terminal=Terminal(0, 1))` in a real terminal and look for correct drawing
and any pause at start.
