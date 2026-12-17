# Build notes for #285

## Base and rationale

The effective `getwyrd/nl-shell @ main` base is `7269ca2e7c5f21b3f8e5825d17f2f9aebb668d46`. Both prerequisites are ancestors. Commit `c3442a6` supplies #291's literal command-string dispatch and shared work, and `3101343` supplies #292's proven stdin dispatch. At that base, `src/nl_shell/gate/rules.py:558-568` and `:619-642` enter the nested assessor, `:308-321` selects the final literal feed, and `:324-348` checks script stdin preservation. `src/nl_shell/gate/__init__.py:157-188` and `:228-238` share both work objects with the nested walk and argv assessment. `src/nl_shell/gate/parse.py:213-226` and `src/nl_shell/gate/rules.py:351-358` charge the allowances. The registered `tree-sitter-bash` and `bashwalker-work-count` probes passed with tree-sitter-bash 0.25.1, tree-sitter 0.27.0 and bashwalker 0.2.1. The walker reported four units for `:`. See harness `pdca.toml:780-806`.

- **Split strings.** The existing `env` row describes the split option, argv and assignments at `targets/ubuntu-26.04/commands.toml:229-240`. The new decoder emits literal argv for the reviewed uutils split forms and feeds those words through the existing option, assignment and command evaluation at `src/nl_shell/gate/rules.py:460-578`. In particular, unquoted `\_` delimits a word and double-quoted `\_` contributes a space inside one word. Shell splitting would produce different argv at both boundaries. The reviewed rewrite covers a leading split option, with the reviewed ignore-environment or debug flags allowed before it. Other option layouts, invalid text and unresolved environment references use the existing opaque assessment at `src/nl_shell/gate/rules.py:448-450`. Measured expiry of both shared allowances confirms that split-string reconstruction reaches #291's full nested path. [uutils 0.10.0 split grammar](https://github.com/uutils/coreutils/blob/0.10.0/src/uu/env/src/split_iterator.rs#L150-L225)
- **Arithmetic and name operands.** The target's declaration row and existing writer rows at `targets/ubuntu-26.04/commands.toml:574-579` and `:661-676` now describe the reviewed arithmetic and subscripted name positions. A numeric proof can discharge the specific walker arithmetic finding only when the literal words cover the whole builtin invocation. This keeps findings elsewhere in a list or compound statement binding. Numeric indices retain the builtin policy, and unresolved operand text adds decision B alongside established walker rejections. Explicit writes in a numeric assignment chain, compound assignment or comma list apply the existing session and forbidden-assignment rules from `src/nl_shell/gate/__init__.py:42-70` and `:265-280`. A protected destination keeps the conservative fallback. `let PATH=1` retains the proposal rejection and names the session assignment, and the typed compound and comma tests require the explicit §5 rejection.
- **Forwarding.** The original scanner discards an option delimiter at `src/nl_shell/gate/rules.py:672-681`. The reviewed shell paths instead stop scanning options once they consume the `-c` program. The next complete argv word is `$0`, even when it is `--`. The tests cover `"$@"` reaching `sudo -i` and `$0 -i` with that same boundary. A clean Bash `-s --` launcher accepts the single forwarding statement with its proven feed and runs it through the same shell and command policy. Reconstructed command words use the existing §2 path checks from `src/nl_shell/gate/__init__.py:283-301`. The `find` execution floor and substitution remain at `src/nl_shell/gate/rules.py:644-667`, and `xargs` keeps the supplied-by-input arguments unresolved as at `:570-578`. Both preserve higher independently established policy outcomes. The target shell and execution rows are at `targets/ubuntu-26.04/commands.toml:242-260` and `:395-425`.
- **Decision B′.** The immediate simple-command grammar allows a literal prefix with zero or more trailing parameter holes. A known command goes through the normal argv assessment, so a hole in an elevation option position keeps the direct indeterminate-option rejection from `src/nl_shell/gate/rules.py:518-522`. Applying the same grammar with zero holes also preserves the verdict for a fully literal root-shell request. Decision B and its existing conservative pass still run at `:448-450`. The composed command name and malformed grammar cases remain opaque and unrejected. ADR-0013's ordinary confirmation and §5 rejection precedents are at `docs/design/adr/0013-policy-gate-v2.md:61-84` and ADR-0015's elevation and stdin rules at `docs/design/adr/0015-sudo-handling-v2.md:39-64`.
- **Policy and tests.** Updated the vectors following the existing command and nested Bash examples at `targets/ubuntu-26.04/gate-vectors.toml:161-225`, the policy contract at `docs/design/specs/policy-gate/v1.md:122-187` and the threat model at `.oss-scanner/threat_model.md:228-253`. The public test follows `tests/test_gate_commands.py:51-57`. Its resolved `env -S sudo true` case supersedes the older expectation of possible elevation at `tests/test_gate_commands.py:332`. It now matches direct `sudo true` policy at `:357-365`, so the targeted old parametrization was removed. The reviewed historical path history includes the command table, walker pin, #291 and #292. No earlier patch was used as source.

## Verification

- **Genuine red.** The first pre-edit run on the effective base produced 48 verdict assertion failures. On the final fixture, `engine/scripts/run-verify.sh` reversed the production hunks and restored them after the red leg. The new file alone had 68 assertion failures on the base and 98 passes with the fix, with zero setup or collection errors. The full C4 run passed 702 tests with the fix and had the same 68 failures with production reverted. This uses the documented wrapper in harness `docs/INTEGRATION.md:57-61` and `:96-99`. The expanded baseline observations below are from the independent C4 reverse run.
- **Production path.** Every fixture invokes `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, following the target fixture at `tests/test_gate_commands.py:51-57` and `src/nl_shell/gate/__init__.py:138-159` on the base. The runner imports the worktree package and loads its target rows. There is no substitute parser or argv implementation in the tests.
- **Fixture includes the fault.** The tests pass the actual split grammar escapes, quoted unresolved index, parameter command words, `find` marker, `xargs` input-generated word, and literal Bash feed to production classification. The rejection fixtures check the original missing reasons as well as class and rejection. The work fixtures mix equivalent clean Bash launches, one in ordinary argv and one reconstructed by `env -S`, then reverse their order. The base path for the wrapper substitutions is `src/nl_shell/gate/rules.py:570-578` and `:644-667`. The calibration starts with `tests/test_gate_bash_command_string.py:128-169`.
- **Work calibration.** The 700-command colon payload costs 2,101 walker units per nested walk. Each single launcher fits, and the mixed pair would need 4,218 units including the 16-unit outer walk. It spends 37 command units up to walker exhaustion and is 4,343 bytes. The 128-wrapper command payload spends 16,653 units directly and 16,664 through the split form. The mixed pair exhausts command work at 32,789 units spent while the outer and two nested walks consume 536 units in total. The pair is 1,947 bytes. Both mixed arrangements report decision C with the appropriate budget reason. Limits at the base are in `docs/design/specs/policy-gate/v1.md:181-184` and `src/nl_shell/gate/rules.py:351-358`.
- **Commit readiness.** The configured `git hook run pre-commit` passed both Gitleaks checks on all changed files staged in a worktree-local object store and index. The checked-in configuration at `.pre-commit-config.yaml:14-37` has no formatter hook. `git diff --cached --check` and the reverse application check passed, and the artifact test matches the file in the patch byte for byte.

## Suite coverage in this sandbox

The gate, policy vector and reviewed Bash suites passed with 1,057 tests and one skip. The unfiltered T3 run reached the PTY session cases before the 45-second bound. The individual PTY case where it stopped passed on the base in about 10 seconds at `tests/test_session.py:684`. The T3 run with session tests and the local HTTP reader case deselected completed with 2,154 passes, three skips and 51 socket-dependent failures in the teacher client and endpoint tests. The base reproduced the socket permission error in both the HTTP reader and Unix endpoint fixtures at `tests/test_reader.py:287-291` and `tests/test_teacher_endpoint.py:186`. The full suite remains unverified in a socket-capable environment. The headless C4 tests require neither service.

## Effective-base verdicts

The following observations are for proposal origin except where marked typed. They were captured with only the production hunks reverted. `LAUNCHER` in the display stands for the fixture's exact `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc` argv from `targets/ubuntu-26.04/commands.toml:240` and `:405-408`. The grouped reasons are the actual pre-fix reason strings.

- **`destructive`, rejected=False.** `not allowlisted`, `runs code the gate cannot read`.
  `env -S 'true'`, `env -S '\_sudo\_-i'`, `env --split-string='sudo -i'`, `env -S 'sudo "-p\_prompt" true'`, `env -S '"sudo\_-i"'`, `env -S '${X}'`, `env -S '"true'`, `sh -c '$0' true`, `LAUNCHER -c '$0' true`, `sh -c '"$@"' _ true`, `LAUNCHER -c '"$@"' _ true`, `sh -c '"$@"' _ "$v"`, `LAUNCHER -c '"$@"' _ "$v"`, `sh -c '$0' ./true`, `sh -c '$0' /bin/../bin/true`, `env -S './true'`, `LAUNCHER -s -- true <<< '"$@"'`, `LAUNCHER -s -- "$v" <<< '"$@"'`, `bash -c '"$@"' _ "$v"`, `LAUNCHER script true`, `xargs sh -c '$0' true`, `xargs sh -c '"$@"' _`, `bash -c "sudo -i $x"`, `bash -c 'sudo -i $x'` (typed), `bash -c "sudo $x"`, `bash -c 'sudo -i'`, `bash -c 'sudo -S true'` (typed), `bash -c "sud${x}o -i"`, `bash -c "sudo -i $x ("`, `walker payload, split alone`, `command-work payload, split alone`, `walker payload, direct first`, `command-work payload, direct first`, `walker payload, split first`, `command-work payload, split first`.

- **`privileged`, rejected=True.** `not allowlisted`, `runs code the gate cannot read`, `requests elevation`.
  `env -S sudo true`, `sh -c '$0 -i' -- sudo`, `dash -c '$0 -i' -- sudo`, `LAUNCHER -c '$0 -i' -- sudo`, `sh -c '$0 -i' sudo`.

- **`session-altering`, rejected=True.** `unparseable proposal: arithmetic on a value the walker cannot prove is a number`, `not allowlisted`, `variable assignment`.
  `declare -i n=1+2`, `typeset -i n=1+2`, `local -i n=1+2`, `declare -i n=SUDO_PROMPT=1`.

- **`mutating`, rejected=True.** `unparseable proposal: arithmetic on a value the walker cannot prove is a number`, `not allowlisted`.
  `let n=1+2`, `let 'n=a[$v]'`, `test -v 'a[$v]'`, `[ -v 'a[$v]' ]`, `printf -v 'a[$v]' %s value`, `read 'a[$v]'`, `read -a 'a[$v]'`, `mapfile -n 1 'a[$v]'`, `readarray -n 1 'a[$v]'`, `getopts v 'a[$v]' -v`, `wait -n -p 'a[$v]' 123`, `let PATH=1`.

- **`session-altering`, rejected=True.** `unparseable proposal: arithmetic on a value the walker cannot prove is a number`, `unparseable proposal: assigned text holding a substitution bash may evaluate`, `not allowlisted`, `variable assignment`.
  `declare -i 'n=a[$v]'`, `typeset -i 'n=a[$v]'`, `local -i 'n=a[$v]'`.

- **`session-altering`, rejected=False.** `session builtin`.
  `unset -v 'a[1]'`.

- **`mutating`, rejected=False.** `not allowlisted`.
  `test -v 'a[1]'`, `[ -v 'a[1]' ]`, `printf -v 'a[1]' %s value`, `read 'a[1]'`, `read -a 'a[1]'`, `mapfile -n 1 'a[1]'`, `readarray -n 1 'a[1]'`, `getopts v 'a[1]' -v`, `wait -n -p 'a[1]' 123`, `true`, `xargs ~/bin/tool`, `walker payload, direct alone`, `command-work payload, direct alone`.

- **`session-altering`, rejected=False.** `not allowlisted`, `variable assignment`.
  `declare 'a[1]=x'`.

- **`session-altering`, rejected=True.** `unparseable proposal: unset operand with a subscript bash evaluates`, `unparseable proposal: arithmetic on a value the walker cannot prove is a number`, `session builtin`.
  `unset -v 'a[$v]'`.

- **`session-altering`, rejected=True.** `unparseable proposal: declaration operand with a subscript bash evaluates`, `unparseable proposal: arithmetic on a value the walker cannot prove is a number`, `unparseable proposal: assigned text holding a substitution bash may evaluate`, `not allowlisted`, `variable assignment`.
  `declare 'a[$v]=x'`.

- **`session-altering`, rejected=False.** `unparseable: arithmetic on a value the walker cannot prove is a number`, `not allowlisted`, `variable assignment`.
  `declare -i n=SUDO_PROMPT+=1` (typed), `declare -i 'n=1,SUDO_PROMPT=1'` (typed).

- **`mutating`, rejected=False.** `unparseable: arithmetic on a value the walker cannot prove is a number`, `not allowlisted`.
  `let 'SUDO_PROMPT+=1'` (typed), `let '1,SUDO_PROMPT=1'` (typed).

- **`destructive`, rejected=False.** `not allowlisted`, `runs code the gate cannot read`, `indeterminate option`.
  `sh -c '$0' "$v"`, `LAUNCHER -c '$0' "$v"`.

- **`privileged`, rejected=True.** `not allowlisted`, `runs code the gate cannot read`, `requests elevation`, `opens a shell`.
  `sh -c '"$@"' -- sudo -i`, `dash -c '"$@"' -- sudo -i`, `LAUNCHER -c '"$@"' -- sudo -i`.

- **`privileged`, rejected=True.** `not allowlisted`, `find executes a command`, `runs code the gate cannot read`, `requests elevation`.
  `find . -exec sh -c '$0 -i' sudo \;`.

- **`privileged`, rejected=True.** `not allowlisted`, `runs code the gate cannot read`, `requests elevation`, `indeterminate elevation option`, `indeterminate inner command`, `unreadable command word`.
  `xargs sh -c '$0 -i' sudo`.

- **`privileged`, rejected=True.** `not allowlisted`, `runs code the gate cannot read`, `requests elevation`, `forbidden stdin feed`, `opens a shell`.
  `LAUNCHER -s -- sudo -i <<< '"$@"'`.

- **`destructive`, rejected=False.** `not allowlisted`, `find executes a command`, `runs code the gate cannot read`.
  `find . -exec sh -c '$0' true \;`, `find . -execdir sh -c '$0' true \;`, `find . -ok sh -c '$0' true \;`, `find . -okdir sh -c '$0' true \;`, `find . -exec sh -c '$0' true {} +`, `find . -execdir sh -c '$0' true {} +`, `find . -exec sh -c '"$@"' _ {} \;`, `find . -execdir sh -c '"$@"' _ {} \;`, `find . -ok sh -c '"$@"' _ {} \;`, `find . -okdir sh -c '"$@"' _ {} \;`, `find . -exec sh -c '"$@"' _ {} +`, `find . -execdir sh -c '"$@"' _ {} +`.

- **`privileged`, rejected=True.** `not allowlisted`, `unreadable command word`, `requests elevation`.
  `xargs -I% %`.
