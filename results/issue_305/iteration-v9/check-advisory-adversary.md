# Adversarial review: issue 305, iteration 9

`S` runs as `L <<< '<S>'`, as in the brief. Lines are from the patched target.

## Refuted

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/braces.py:20-21`, `:168-169`: **a range number with 19 or more digits hides the command, and the feed refusal is lost.** `_INTEGERS` and `_LETTERS` accept at most 18 digits. For a longer number `_range` returns `None`, which means "bash takes it for text". But bash 5.3.9 ignores the leading zeros and expands the list, so the gate fails open where it should raise `Unfollowed`.
  - `flock {a..Z..0000000000000000005}sudo ls` (19 digits) is `destructive`, not rejected and without `forbidden stdin feed`, for `typed` and `proposal`. The same script with 18 digits is refused.
  - In real bash the 19-digit list makes `asudo` and `sudo`. With a harmless stub named `sudo` on `PATH`, `bash --norc <<< "$S"` started the stub, and its fd 0 was the script's pipe.
  - The same hole reopens both range fixes that earlier sign-offs asked for. `flock run{+0000000000000000000..+0} $y ls` makes `run0` in bash and is not refused. Neither is `find . -name {a..Z..0000000000000000005}-exec sudo ls \;`, nor `setsid {a..Z..0000000000000000005}sudo ls`.
  - Suggested fix: ignore leading zeros when reading the number (keep them for the padding width), and raise `Unfollowed` for a body that has the shape of a range but a number the scan does not read. Pin the first two scripts for both origins.
- NEEDS-HUMAN [impl] — `tests/test_gate_bash_stdin.py:1056-1066`, `:1048-1053`: **the comparison with real bash cannot find the defect above.** The padding test uses at most two leading zeros and only the step `+02`. The random test builds its words from short fixed pieces. Add ends and steps with 18, 19 and more digits, for number and letter ranges.

## Notes, no action required

- `docs/design/specs/policy-gate/v1.md:269-271` and `.oss-scanner/threat_model.md:304` say that the gate makes the words bash makes and rejects a list it cannot follow. That is not true for the ranges above. It becomes true with the code fix, so no separate docs change is needed.
- The listed gaps name only *a variable* among the arguments of an unclassified command. A glob does the same: `flock f /usr/bin/sud? ls` stays `destructive` and is not refused. The base gives the same verdict, and both documents say their lists are not complete.

## Attempted to refute; could not

- **Red to green.** I reproduced it with the pinned `bashwalker` 0.2.1 and tree-sitter versions: 971 passed on the patch, 564 failed and 407 passed on the base. This matches `gate-logs/C4-verify.log`. The refusal and no-overreach tests go through the public `classify`.
- **The expected base verdicts in the test tables.** I ran all 402 table cases for both origins on the base (804 verdicts). All equal the recorded `Before` values, so these tests do check that base reasons survive.
- **"The feed only adds".** 15,000 random commands in both origins (30,000 verdicts), base against patch: no reason lost, no lower class, no rejection dropped, and no new reason except `forbidden stdin feed`.
- **Brace expansion.** About 18,400 random words from short pieces, compared with real bash. The mismatches I inspected came from my harness (`$$`, `$-`, and quoting the words a second time), not from the gate. The harness had no numbers of 19 or more digits.
- **Rule 1 redirects.** Copies through descriptor 4 (`exec 4<&0; cd /dev/fd; sudo ls <4`), `/proc` paths and quoted `stdin` are all rejected, some by an existing redirect rule instead of the feed rule.
- **Trust in names.** `BASH_CMDS`, `printf -v`, `read`, namerefs, `set -k`, `enable -f` and `LD_PRELOAD` built from parts: whenever the gate still saw `sudo`, the feed refusal was added.
- **Stalls.** 17 crafted inputs of 1 to 7 KB each finished in 0.1 s or less on the patch.

<!-- pdca:leaf-complete -->
