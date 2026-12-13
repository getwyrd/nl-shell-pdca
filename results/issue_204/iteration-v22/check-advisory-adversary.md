# Adversarial review — issue 204 / gate-command-table-engine (iteration 22)

How I checked: I read the frozen gate logs. I also ran `nl_shell.gate.classify` from `$PDCA_TARGET/src` with the lane venv's interpreter, which has bashwalker installed. It ran about 400 typed and proposal inputs aimed at the round 17–21 items and at new variants.

## Refutations

- NEEDS-HUMAN [impl] — **Monotonicity and §5 bypass: a literal `find` word inside argv of an unknown command hides every later elevation, shell and destructive raise.** `src/nl_shell/gate/rules.py:308` makes `conservative()` match find-mode rows. That line is the round-20 item 4 fix for `stdbuf -oL find / -delete`. `:316` then `return`s after any find-mode match. `find_actions` (`:502-528`) quietly skips the words that follow, because they are start paths or unknown primaries, so the scan never reaches them. The same input with any other word in that slot rejects. Concrete failing cases (proposal; typed results are the same, without rejection):
  - `chpst -u find sudo -S true` → `mutating`, not rejected. Compare `chpst -u x sudo -S true` → `privileged`, rejected. A real wrapper with a value option runs `sudo -S true` here.
  - `foo find sudo -S true` and `foo --opt find sudo -S true` → `mutating`, not rejected. `foo sudo -S true` → `privileged`, rejected, forbidden stdin option.
  - `stdbuf -oL find sudo -S true`, `ionice -c3 find sudo -S true`, `taskset -c find sudo -S true` → `mutating`, not rejected.
  - `foo find su` → `mutating`, not rejected. `foo su` → `privileged`, rejected.
  - `sudo foo find su` → `privileged`, not rejected, with no "opens a shell". `sudo foo su` → rejected.
  - `foo find x rm -rf /` → `mutating`. `foo x rm -rf /` → `destructive`.

  I scanned every row name in `commands.toml` through `foo N sudo -S true`, `foo --opt N sudo -S true` and `foo N x sudo -S true`. Only `find` fails, so the defect is specific to find mode. This breaks the round-17 rule that a known row never yields a lower verdict than an unknown command. It also breaks brief §A ("Preserve applicable §5 input and option rules when elevation is identified in unclassified wrapper argv").

  The only test for this path is the destructive-raise trio at `tests/test_gate_commands.py:69`. It has no control showing that later words still raise after a find match, so C4 could not catch the defect.

  Fix: when `uncertain`, do not stop at a find-mode row. Either keep scanning the remaining words, or treat an unknown find primary or a non-path word as indeterminate and run `conservative()` over the rest. Add the cases above as typed and proposal regression tests.

## Evidence and verdict checks (no refutation)

- **C4 red→green (`gate-logs/C4-verify.log`).** The red leg fails on the verdict assertion itself, `tests/test_gate_commands.py:47` (`('mutating', False) == ('destructive', False)`), for all four `test_public_stub_verdicts` cases (lines 42669-42672). It does not fail only on the prerequisite `is_file()` checks. The green leg reports `1370 passed` with no `s`. So `test_reference_live_usage` ran and passed on the C4 lane rather than skipping. In the red leg the same test fails at `:672` on the policy prerequisite, which is expected once production is reverted.
- **One skip in T3 (`gate-logs/T3-suite.log`, the `s` at about 17%).** The log has no `-rs` output, so it does not say which test skipped. At about 17% of the run it falls well before `test_gate_commands.py`, and C4 green ran that file without skips. I'm noting this, not refuting anything. The provisioned lane meeting the reference predicate is a Check-time judgment that these logs cannot fully show.
- **I tried to refute these, and they held:**
  - **Round 21, items 2 and 3:** `screen -dm|-d -m|-m|-Dm|-dmS n|-L -dm sudo -S true`, `screen -dm su`, `screen -s su` and `screen -s /usr/bin/su` → privileged, rejected. `screen -dm bash` is destructive, which is not lower than `foo bash`.
  - **sudo union grammar and `-h`:** `sudo -l -h localhost -S`, `-lh localhost -S`, `-hlocalhost -S`, `--host=… -S`, `-r x -S`, `-t x -S` and `--preserve-env PATH -S` all reject. `sudo -t x true` is not rejected, which is correct.
  - **`SUDO_ASKPASS`/`SUDO_PROMPT`:** rejected via argv, `env` or a prefix assignment, including opaque values.
  - **Unreadable §5 options:** `$'-S'`, `-$X`, `$X` and `-$'S'` all reject.
  - **Stdin feeds:** pipe, here-string and group/subshell feeds reject typed input. `xargs` replaced stdin versus `-a`/`--arg-file` inherited stdin is handled correctly. `0<&-` and `0<f` overrides do not over-reject.
  - **§4 families:** rm/chmod/chown recursion, `mkfs*`/`mke2fs`/`mkswap`, git clean/reset/push (force, `+ref`, `:ref`, `--mirror`, `--delete`, `--prune`), the listed systemctl verbs, and every SIGKILL→`-1` spelling all classify as expected.
  - **Remaining gaps are outside the spec's §4 list, so I have not filed them:** `chgrp -R`, `systemctl kexec|soft-reboot|rescue|emergency`, `init 0`/`telinit 6`, and `env -S 'sudo -S true'`. The last is a quoted payload deferred to #205.

<!-- pdca:leaf-complete -->
