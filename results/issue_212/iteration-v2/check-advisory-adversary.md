# Adversarial review: issue 212, iteration 2

**Result:** I could not find a bypass that the patch leaves undisclosed. I did find one regression: a common here-document spelling makes the gate refuse a `sudo` that receives no feed.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:339-349`, used at `:394-396`: **a space in `<< E` anywhere on the line makes the gate reject an unrelated `sudo` as fed.**
  - **Failing case:** `cat << E | cat\nx\nE\nsudo ls </dev/stdin`. The base gives `privileged`, not rejected. The patched tree gives `privileged`, **rejected**, with `forbidden stdin feed`, for both typed input and proposals. The same line with `<<E` is not rejected. No pipe or here-document reaches that `sudo`.
  - **Also fails:** `cat << 'E' | cat\nx\nE\nsudo ls <&0`, `cat << E > /tmp/o\nx\nE\nls | cat; sudo ls </dev/stdin`, and `cat << E\nx\nE\nls | cat; exec sudo ls 2>/dev/null`.
  - **Cause:** bashwalker shows this redirect as `<<E`, without the space. `_span` compares that text with the source, finds no match and returns `None`. `piped_without_unproven` then returns `True` for every invocation, without doing the second walk.
  - **Why it matters:** it breaks the brief's invariant that a feed going to another command must not refuse this one. Typed input is refused outright, so the user cannot confirm it. The documents do not cover it either: `docs/design/specs/policy-gate/v1.md:707` and `.oss-scanner/threat_model.md:289` describe this fallback only for two walks that do not match.
  - **Fix direction:** here-documents are never moved, so a missing span for one need not discard the whole answer. Locate it by its start, or allow blanks after the operator.
  - **Test gap:** every here-document in the new tests is written `<<E`, so the suite cannot catch this. Add the spaced form both as a control (`sudo` not fed) and as a refusal (`cat << E | sudo ls </dev/stdin`). The second is refused today, but only through the fallback.

- `src/nl_shell/gate/parse.py:327-336` (minor, no action required): `_exec_of_command` treats `exec -a x </etc/hostname` as an `exec` that starts a command, because `exec` is not the last word. In bash that `exec` has no command, and its redirect stays on the shell. So `echo hi | (exec -a x </etc/hostname; sudo ls </dev/stdin)` is now rejected with `FEED`, although `sudo` would read the file (checked with `cat` in real bash). The plain form without `-a x` is not rejected. This fails closed and the spelling is rare.

## Attempted and not refuted

- **Red→green evidence:** reproduced in a fresh venv with the pinned parser versions. The patched tree gives 352 passed. The base with the new test file gives 99 failed, 253 passed. Both match `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy of the logic. I did not re-run the full suite; for T3 I read only the end of its log.
- **Bypass by redirect:** I compared `echo hi | CMD` with the same line plus `</dev/stdin`, `<&0`, `2>/dev/null <&0` or `<$f`, for 39 commands and wrappers in 13 surrounding constructs (two of these, `! true || CMD` and `[ $(CMD) ]`, do not parse for the gate after a pipe, so they show nothing). The `FEED` result never differed. Without the pipe, none of these redirects added `FEED`.
- **Round 1 findings:** the fd 2 here-document, the `|` in a comment and the `exec sudo` bypass are fixed, and each has a test.
- **Other spellings:** descriptor copies and moves through fd 1 and 2, `/proc/self/fd/0`, relative paths after `cd`, quoted targets, nested groups, non-ASCII text and `exec` used as an ordinary word gave no undisclosed miss.
- **Remaining misses are disclosed:** a lone `exec` with redirects, `eval`, an unreadable command word, function bodies, and a feed that a group keeps on fd 2 are all listed at `.oss-scanner/threat_model.md:292-299`.

<!-- pdca:leaf-complete -->
