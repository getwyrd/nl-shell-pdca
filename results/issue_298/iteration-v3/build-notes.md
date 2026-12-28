# Build notes: issue 298, Ubuntu `env` split strings (iteration 3)

Line numbers are on the patched worktree (base `a3bec96`).

## What this iteration changed

**Docs and tests only.** The hunks for `rules.py`, `uutils_env.py`, `commands.toml` and
`gate-vectors.toml` are identical to iteration 2 (compared file by file).

### 1. Loader variable inside the string: same as the direct form

- Spec §4.1 (`docs/design/specs/policy-gate/v1.md:339-345`): the floor is now stated for an
  `env` that may itself *start* with a loader variable. That is one the calling shell writes or
  exports, or one an outer `env` hands to a nested `env`. One set only for the command is classed
  as in the direct form.
- Spec `v1.md:347-350` names the `LD_LIBRARY_PATH` exception.
- Threat model (`.oss-scanner/threat_model.md:276-291`): same correction. It also lists as a
  residual gap that such a variable can load code into the command without raising the class.
- Architecture §8.3 (`08-crosscutting-concepts.md:89-93`): two sentences, so it agrees.
- Tests: `test_loader_variable_for_the_command_equals_the_direct_form` (:365) and
  `test_path_text_in_the_string_keeps_the_floor_for_a_bare_env` (:385).

The `PATH` exception is narrower than the sign-off note says: it holds only for a **bare** `env`.
`/usr/bin/env -S 'LD_LIBRARY_PATH=/x true'` is already `mutating`, like its direct form, because
an exact path needs no lookup (`parse.py:449-458`). The spec and the test say this.

### 2. Launcher script on stdin: behaviour kept

- Spec `v1.md:352-357` and the threat model now say that the reviewed literal script on fd 0
  qualifies too, and that a forwarding script is not followed in either form.
- `test_decoded_launcher_script_on_stdin_is_read` (:343) compares four feeds with the direct form:
  `:` as here-string and as here-doc, `rm -r x` (`recursive removal`), and
  `export SUDO_PROMPT=x` (rejected).
- `test_forwarding_script_on_stdin_is_not_followed_through_a_split` (:352) uses the direct
  `-s -- /usr/bin/true <<< '"$@"'` as control. That form is `mutating`; both split forms are not.
- Rows added elsewhere: the stdin launcher behind another `env`, from a bare `env`, and after
  `export LD_PRELOAD=/x`. All keep the floor.

### One addition you did not ask for

A single table row (:75) for the escapes `\r \f \v \# \$`. The spec lists them, and the
adversary review noted that no test failed when they were removed. Raw CR, VT and FF as blanks
still have no test. A missing one there would only change how words are split in a string that
holds such a control character.

## Ruled out

- Removing the `LD_LIBRARY_PATH` exception: the sign-off says not to widen the change.
- Keeping the floor for loader names assigned to the command: the sign-off chose parity.

## The change itself (from iteration 1, unchanged)

- `uutils_env.py`: `split` (:29) is the split grammar, `expand` (:88) the single pass over the
  arguments of `env`. Anything not proven gives None.
- `rules.py`: `split_string` (:875) decides whether the string may be read. If so, the resulting
  argv goes through the same `env` row, so options, assignments, stdin and the launcher proof use
  existing code. If not, the floor is set and the old path runs unchanged.
- `commands.toml:246-247`: the target row selects the grammar; shared code names no OS (ADR-0023).
- The old whole-word check still runs on the unsplit words. That keeps the proposal refusal of
  `env -S sudo true`.

## For sign-off

- This lowers what the gate says for some commands, so it needs your review (INTEGRATION §4).
- The patch builds on #313 (issue 300), which must merge first.
- Nothing checks the installed uutils version; version pins are out of scope in the brief.

## Evidence

- **C4** (`run-verify.sh`, with `PDCA_BUNDLE` pointed at my output directory): PASS. 255 passed
  with the fix; 145 of 255 failed without it, none on import or collection.
- **T3** (`run-suite.sh`): **red in my sandbox**. 5761 passed, 2 skipped, 5 failed. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`; the log shows `PermissionError` on
  opening sockets. The same five fail here on the unmodified base. The brief lists this listener
  requirement, so T3 has to be confirmed by the Check run.
- Host docs checks (immutability, links, ADR index) pass on the patch. gitleaks finds nothing. The
  repo configures no formatter; its hooks are gitleaks and a forbidden-file check.
- Not repeated, because the production code did not change: the earlier comparison with the real
  `env`.

## Refuting the test

- **(a) Genuine red? Yes.** See C4. Of the new tests, the stdin launcher, loader parity and `PATH`
  text tests fail without the fix. The forwarding-on-stdin test passes there too, because it pins
  a floor that must not drop, so I checked it by mutation instead.
- **(b) Production path? Yes.** Every verdict comes from `nl_shell.gate.classify` with the shipped
  target files. Nothing is mocked; the policy-validation test uses an edited copy of the shipped
  file.
- **(c) Fixture includes the fault? Yes.** The inputs are the failing strings themselves. I also
  made 11 single changes to the production code, and each one made a test fail. They include
  `forwarding=not expanded` (the surviving mutant), no stdin script through a split, a floor for
  loader names assigned to the command, no floor for the two outer loader cases, a `PATH` check
  that misses longer names, and each of the five escapes removed.

Two survivors named in iteration 2 (`not elevated` and `direct` in `split_string`) were not
retested; those notes describe them as second guards.

Scratch scripts, logs and two temporary git index files are in the sandbox's `$TMPDIR`
(`/tmp/claude-1000`), not in the worktree or the patch.
