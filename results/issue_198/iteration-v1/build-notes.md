# Build notes: issue 198, read-only allowlist assessment

Built on `2ea4d5e` (`main`). "Base" lines are from that commit, the others from the patched tree.
The brief names bashwalker 0.2.1, but this base already pins **0.3.0** (#337). I built and tested
on 0.3.0 and changed no pin.

## What changed

| Where | Change |
|---|---|
| `src/nl_shell/gate/__init__.py` (base `:150` `classify`, `:169` policy load, `:298` before `live.resolve`) | New optional `target` keyword beside `target_id`. §6 runs between the command layer and §7. `_Tally.raises` shows whether an earlier rule raised the command. |
| `src/nl_shell/gate/allowlist.py` (new) | `load` (`:92`) reads and validates the file. `assess` (`:169`) gives candidacy, the named denial, the terminal reason and the here-input reason. |
| `src/nl_shell/gate/rules.py` (base `:1601` `scan`) | `scan` can report which option does not fit. `read_shape` (`:1773`) runs that same scan on an allowlist entry, so there is no second argv parser. `starts_command` keeps wrappers out. |
| `src/nl_shell/gate/parse.py` (`shows_every_argument`) | Split in two, so the whole-source part runs once per line and not once per command. |
| `targets/ubuntu-26.04/gate-vectors.toml` | Rows 19 and 20. The vector test now passes the shipped target. |
| Spec §6, threat model, architecture 05 | What is assessed and what is not. |

No allowlist entry was added, and no CLI, REPL or confirm code changed. A match is still
`mutating`, through the §7 stub.

## Please decide at sign-off

1. **Here-input reason and commands with a `commands.toml` row.** §2 says "a command not on the
   allowlist". I do not add the reason for commands with their own row (`bash`, `sudo`, `env`,
   `rm`). The row already keeps them at least `mutating`, so no class changes. I first built the
   literal reading: 894 tests failed, mostly because `test_gate_bash_stdin.py` and others pin that
   a script on the clean launcher's stdin gets exactly the verdict of the script itself. If you
   want the literal reading, remove the `has_row` check in `_takes_here_input`
   (`allowlist.py:159`) and update those tests.
2. **Existing tests changed.** Callers that pass only `target_id` now get the here-input reason, as
   the brief's `foo <<<x` anchor requires. 25 existing commands (`cat <<E`, `which sudo <<< y`)
   gained that one reason in their exact expected lists. No class or rejection changed, and the
   assertions are still exact.
3. **Any argument that is not literal is no match**, including `~` and globs. Spec rows 2 and 41
   (`du -sh ~/*`, `grep -r token ~/src`) expect read-only, so #190/#192 or #12 must loosen this
   with session evidence. The gate cannot see the session's `HOME` or the file names here, and
   either can supply an option.
4. **#12 ownership**, as the brief asks: installed-policy ownership checks, the narrower shipped
   shapes, and whether to amend §2 for `cat f -`. The threat model still says "#12/#198 must
   verify this boundary"; I left that line for you.

## Other choices

- `target` without `target_id` also selects the command policy. If the two name different targets,
  the allowlist is empty and the command verdict stands.
- `load` calls `targets.load` again on the target's own folder, then checks containment as
  `rules.load` does. It refuses a relative folder (the cwd would choose the policy), anything that
  is not a regular file, and files over 256 KiB. One bad entry voids the whole file.
- An unknown stdin that the command's own redirects do not settle (`cat </dev/stdin`,
  `{ cat; } <f`) is no candidate and has its own reason. For `{ cat; } <f` this is stricter than
  needed.
- An entry with `subcommands` needs one, so bare `apt` is denied by its count.
- Not covered: file types of operands and redirects (#190), so `cat /dev/tty` and `cat <fifo` can
  match today. In the test-only `grep` entry a pattern counts as a file operand; shipped policy
  leaves `grep` out for that reason.

## Test evidence

- `engine/scripts/run-verify.sh`: PASS. With the fix 2913 of 2913 pass; with it reverted 182 fail,
  with no import or collection error.
- `engine/scripts/run-suite.sh`: 8605 passed, **5 failed**. The same 5 fail on the untouched base
  (`test_teacher_client.py` ×3, `test_teacher_endpoint.py` ×2). They use sockets and I ran inside a
  network sandbox, so that is the likely cause, but I could not confirm it. After that run I only
  reworded the operand-count reason and wrapped lines, then reran C4 and the gate, REPL,
  turn-pipeline and docs tests (all green), not the full suite.
- The repo configures no formatter. Its pre-commit hooks are secret checks: gitleaks finds nothing
  in the patch, and `git diff --check` is clean. I did not run the hooks through a real commit.

### Refuting the test

- **(a) Genuine red?** Yes. The verify script reverts the production hunks and reruns. `ls -la`
  then returns `mutating` / `not allowlisted` without the live-stub reason, `cat` lacks
  `reads the terminal`, and `foo <<<x` lacks the here-input reason. These are assertion failures on
  real verdicts, not Decision C. About two dozen other failures are `TypeError` for the missing
  `target` keyword (the explicit-API tests). They are not behaviour evidence, and the anchors do
  not rely on them. Rows 19 and 20 go away with the reverted vector file, so the red for them is
  `test_reading_the_terminal`.
- **(b) Production path?** Yes. Every assertion goes through `gate.classify`, with the real parser,
  the shipped `commands.toml` and `targets.load`. Nothing is mocked.
- **(c) Fixture includes the fault?** Yes. The fixture policy lists the wrappers `nice`, `xargs`
  and `bash`, which must still not match. The policy tests use real malformed files, an escaping
  symlink, a FIFO, a folder that is another target, and a cwd and environment that point at a valid
  policy.

No external dependency was missing.
