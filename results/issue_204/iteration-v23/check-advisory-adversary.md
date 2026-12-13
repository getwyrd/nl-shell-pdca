# Adversarial review — issue 204 / gate-command-table-engine (round 23)

**Result: I could not refute this fix.** I found no concrete failing case that needs a rebuild. Details below.

## What I attacked

- **Red→green evidence (C4).** I checked this against the frozen log `gate-logs/C4-verify.log`, because `bashwalker` is not installed in this sandbox. The red leg runs the real verdict assertion at `tests/test_gate_commands.py:47`, and all four `test_public_stub_verdicts` cases fail on it: `('mutating', False) == ('destructive', False)` (log :13709-13806, :43587-43590). They fail on the verdict, not on a `TypeError` or an import error. The test goes through the real `cli.main` with `--target`, so it uses the production path. The green leg ran 1394 tests with 0 skips. `test_reference_live_usage` really ran on this lane: in the red leg it fails with `AssertionError` (log :26855, :43987), not a skip at `tests/test_gate_commands.py:668-669`, so the reference check passed and the audit body executed. **Could not refute.**
- **The round-22 fix: a `find` match no longer ends the uncertain scan.** `src/nl_shell/gate/rules.py:305-318` still checks `find` rows (`row.mode == "find"` at :308), but `find` is no longer in the early-return set at :317. The loop now goes on to later words. I traced each brief case through `conservative` → `evaluate` → `find_actions` (:503-529):
  - `foo find sudo -S true`, `foo --opt find …`, `chpst -u find …`, `stdbuf -oL find …`, `ionice -c3 find …`, `taskset -c find …`: the outer loop reaches `sudo`, and its `feed` row applies the forbidden-option rejection.
  - `foo find su`: proposal is rejected.
  - `sudo foo find su`: the elevated flag carries through.
  - `foo find x rm -rf /`: the `rm` row matches through its recursive effect (:310).
  - Tricky spellings: `foo find -name sudo -S true` (the `-name` value skip at :527-528 no longer hides anything, because the outer loop still sees `sudo`), `foo find -exec$X sudo -S true \;` (:507-509), `foo find $'sudo' -S true` (ANSI-C is accepted at :294), and `sudo foo find sudo -S true` typed.
  
  All of these keep the raise. The regression table at `tests/test_gate_commands.py:924-944` tests typed and proposal for each case. It includes the controls `foo find x rm file` → mutating and `find . -name su` → mutating, so a blanket elevation would not pass. **Could not refute.**
- **Other rows that still return early** (`argv`/`replace-argv`/`text`/`interpreter`/`shell`, `rules.py:317-318`). I looked for an argv row where a misread option value would hide a later `sudo -S`. One example is `foo ssh-agent -t sudo -S true`. An unknown option sets `unknown`, and :419-420 then runs `conservative(words)` over the full argv. An argv row that reads cleanly passes its child to `command()` (:462), which does its own unknown-command `conservative` pass (:342). I found no input where returning early drops a raise that the unknown-command path would make. **Could not refute.**

## Observations (not NEEDS-HUMAN; they fail closed)

- `src/nl_shell/gate/rules.py:308,314` together with `:507-509`: because a `find` match no longer stops the scan, nested scans can now multiply. In `conservative`, every `find` word starts a `find_actions` pass over the rest of the argv. In that pass, every non-literal word starts a new `conservative` pass, which meets the later `find` words again. So a typed `foo find $a find $b find $c …` (about 15 or more pairs) costs exponentially more work. The work budget (:269, :278-281) caps it, and the result is decision C: `privileged`, rejected, “could not class.” Nothing gets through unchecked, and the brief treats an exhausted budget as decision C. The only cost is a false rejection on contrived input. Noted for the record; I don't think a rebuild is warranted.
- `gate-logs/T3-suite.log` reports `1 skipped` but does not say which test (no `-rs`). C4 green ran all of `tests/test_gate_commands.py` with 0 skips, and the live audit ran (see above). The skip is therefore most likely one of the existing host-dependent skips (`tests/test_teacher_client.py:598,689`, `tests/test_command_provider.py:302`, …), not the live audit. This does not affect the "no skips on the reference lane" requirement.

## Where the reviewer might have rationalized

- I could not find a claim in `check-gates.json` that the evidence does not support. Two notes:
  - The C4 headline "1116 of 1332 failed" is inflated by tests that fail only because they now pass `target_id=` and production lacks it (for example `tests/test_charsafety.py:71`, `TypeError`). That count is not evidence about the classifier. The evidence the brief requires, the named `test_public_stub_verdicts` failures on the verdict assertion, is present.
  - Overall the result rests on gate-log evidence plus my static trace. I could not run the classifier myself (no `bashwalker`). My probe inputs are traced statically, but the brief's named cases are all asserted in the C4 green run.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->
