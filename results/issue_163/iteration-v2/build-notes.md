# Build notes: issue 163 / filter-mirrored-output (iteration 2)

Built on `eb632a8` (main plus #164). "Base" lines are that commit; "new" lines are after the patch.

## What this iteration changes

The carry-forward asked for the missing UTF-8 C1 variants in the shared test cases.

- Every removed or kept sequence that has a C1 spelling is now written once, in its `ESC` form
  (`tests/test_session_terminal.py` new :1004, :1095). `_spelled` (new :1119) makes the C1
  spelling from it and asserts that no `ESC` is left. An entry in those tables can't be tested in
  one spelling only.
- Both spellings go through a real bash (new :1176) and through the filter in pieces of 1, 2, 3
  and 4096 bytes (new :1195).
- The 4096-byte bound, the full queue and the partly written sequence are also tested in both.
- **One production change against the previous attempt:** `settle` (new :640) now always ends the
  filter. Before, bytes it held stayed in memory if the terminal had gone away, and they can be the
  echo of typed input. Test: new :1581.

The rest of the production code and the docs are the previous attempt's, which passed its gates.

**Reading the previous attempt:** I could read the first 620 lines of its `patch.diff` (docs, source
and test tables). Reading the rest was denied by a permission rule, so I did not see its later
test bodies. I wrote all test bodies here myself.

## What changed

| Where | Change |
|---|---|
| `src/nl_shell/session_terminal.py` base :8, :46 | module docstring and `__all__` |
| base :136, new :140-403 | `OutputFilter`, its tables and the SGR rewrite, next to its peer `_AltScreen` (base :97) |
| base :199 | one `OutputFilter` per run |
| base :323-335, new :591-613 | `mirror` filters first; the new `_queue` takes a sequence whole or not at all |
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

- Extending `render.py`: it would destroy colours (brief).
- Dropping raw bytes at the queue limit and remembering a "cut" state: that needs a second parser
  state beside the filter's, while `_queue` is 14 lines.
- Writing CAN to a stalled terminal at the end of a run: it does not take bytes, and the brief
  accepts this limit.

## For the human at sign-off

The driver deferred these findings, so I left the behaviour as it was:

1. **SGR sequences that hold an 8 or a number over 999 are rewritten.** `58;5;8` is sent as
   `58:5:8`, because a terminal that doesn't know 58 would read blink and conceal. `1000;31`
   becomes `31`, because a parser that overflows could read 8.
2. **Private mode 2048 passes** (in-band resize reports). Terminals that have it may answer the set
   itself. The brief keeps private modes. If you want it removed, the threat model's "met" at new
   :535 depends on it.
3. **DECCARA (`CSI … $ r`) passes.** It may conceal text already on the screen on some terminals.
4. **More is removed than the brief lists:** `ESC k` titles, `ESC %` other than `ESC % G`, the rarer
   requests in §6.2, and CSI with parameters in no standard form. The list of requests is from my
   knowledge of xterm, VT and kitty, not from tests against them.
5. **Prefix after an earlier loss.** If the queue overflowed earlier in the run, a later stall leaves
   a prefix of what was queued, not of all filtered output. §6.2 does not say so.

An `ESC` that is byte 4096 of a string is dropped with it, whatever follows: the exact bound wins over
"an ESC starts a new sequence".

An invalid or unfinished character at the end of a read (`caf\xe9`) is shown only when the next byte
or the end of the run comes.

## Tests

- **`run-verify.sh` on the final patch: PASS.** Green 155 of 155; red 82 of 155 with the production
  hunks reverted.
- **`run-suite.sh`: 5 failed, 7910 passed, 2 skipped, so the gate printed T3 FAIL here.** The five are
  in `test_teacher_client.py` and `test_teacher_endpoint.py`. My sandbox refuses
  `socket(AF_UNIX)` with EPERM (a one-line Python call fails the same way), and the patch does not
  touch that code. Check's own T3 run must confirm. That run was before the last edit, which only
  changed how two tests print their failures.
- **Broken on purpose:** I removed each request, private marker and string introducer from the
  filter, one spelling at a time. The tables noticed every one.
- **Fuzz (throwaway):** 1.6 million random streams gave the same result whole and split, filtering
  twice changed nothing, and an independent pattern for the brief's strings, requests, window,
  print and conceal sequences found none left, also after dropping random units. The same script fails on a filter with `n`, conceal or the end
  of a run broken. It does not notice a missing 4096 bound; the bound tests cover that.
- **Speed for 1 MiB in 4096-byte reads:** text under 10 ms, colour-heavy 0.26 s, only `ESC` 0.74 s.
- `docs_links.py`, `adr_index.py`, `git diff --check` and gitleaks on the patch are clean. The
  repository configures no formatter. The commit hook itself was not run, as nothing was committed.

The test file takes about 54 s in total, much of it one command per case and spelling.

### Refuting the tests

- **(a) Genuine red? Yes.** On the base, with a real bash, all 72 `ESC` cases and all 59 C1 cases that
  must change arrive unfiltered; I checked this case by case in the red log. Of the 82 failures, 55
  are filter-only tests that fail on the missing class, so they are not independent evidence of
  the defect; the other 27 use existing API. The stall tests, and the full-queue tests with room for
  0 or a whole sequence, also pass on the base: they guard behaviour that must stay.
- **(b) Production path? Yes.** The end-to-end tests go through `Session.run(…, terminal=…)`. The
  queue tests drive the real `_Ownership` and stand in only for the session's loop.
- **(c) Fixture includes the fault? Yes.** The hostile sequences are really printed, the 1 MiB queue
  is really filled, and a one-page pipe forces a real short write inside a sequence. Each such
  test asserts that the cut happened where intended.

**Not tested:** a real terminal emulator, and `vim`, `less` or `htop` themselves. To check by hand, run
them through `Session.run(…, terminal=Terminal(0, 1))` in a real terminal and look for correct drawing
and any pause at start.
