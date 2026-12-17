# Build notes for #285

## Effective target and baseline

The target is main with #291 and #292 folded in at `7269ca2e7c5f21b3f8e5825d17f2f9aebb668d46`.
The effective history contains #291 at `c3442a6` and #292 at `3101343`. I checked the
relevant source, target policy, vector, spec and threat-model paths on that line.
The proof starts at the same public fixture boundary as
`tests/test_gate_commands.py:51-57`. The inputs below are classifier data.

I captured the proposal verdicts on the effective target before editing production.
The first run gave 73 assertion failures and 29 passing controls. The final C4 red
leg also measures the typed variants and the additional carry-forward assertions.
`src/nl_shell/gate/__init__.py:138-159,203-211,228-246`

| Input on the effective base | Class and rejection before the patch | Reasons before the patch |
| --- | --- | --- |
| Direct `true` | `mutating`, unrejected | `not allowlisted` |
| `env` split options `-S`, `--split-string` and `--split-string=` with `true`, `\_sudo\_-i`, `\${X}` or an unmatched quote | `destructive`, unrejected in each combination | `not allowlisted`, `runs code the gate cannot read` |
| `declare -i`, `typeset -i`, `local -i` with `n=1+2` or `n=a[$v]` | `session-altering`, rejected | `unparseable proposal: arithmetic on a value the walker cannot prove is a number`, `not allowlisted`, `variable assignment`. The unresolved value also reports `assigned text holding a substitution bash may evaluate`. |
| `let` with `n=1+2` or `n=a[$v]` | `mutating`, rejected | Arithmetic walker refusal and `not allowlisted` |
| `a[1]` in `unset -v`, `test -v`, `[ -v … ]`, later `-v` predicates, `printf -v`, `read`, `read -a`, `mapfile`, `readarray`, `getopts`, `wait -p`, and `declare` | `mutating`, unrejected for each except `unset -v` and the subscripted declaration assignment, which were `session-altering`, unrejected | `not allowlisted` for the mutating rows, `session builtin` for `unset`, `not allowlisted` and `variable assignment` for the declaration assignment |
| The same name positions with `a[$v]` | Same classes, all rejected | Same direct policy reasons plus the arithmetic walker refusal. `unset` also reports the evaluated subscript. The declaration assignment reports the evaluated subscript and assigned substitution text. |
| `declare -i n=SUDO_PROMPT=1` | `session-altering`, rejected | Arithmetic walker refusal, `not allowlisted`, `variable assignment` |
| Typed `let 'SUDO_PROMPT+=1'` and `let 'n=0,SUDO_ASKPASS=1'` | `mutating`, unrejected | `unparseable: arithmetic on a value the walker cannot prove is a number` and `not allowlisted` |
| Proposal `let 'PATH=1'` | `mutating`, rejected | Arithmetic walker refusal and `not allowlisted` |
| `sh -c` and the clean Bash launcher with `$0` or `"$@"` forwarding `true` or a path | `destructive`, unrejected | `not allowlisted`, `runs code the gate cannot read`. Forwarded path reasons were absent. |
| Both `-c` launchers with `'$0 -i' sudo`, `'"$@"' -- sudo -i`, or `'$0' -- sudo` | `privileged`, rejected | `not allowlisted`, `runs code the gate cannot read`, `requests elevation`. Only the `"$@"` form also gave `opens a shell`. |
| `sh -c '$v' true`, the bare and clean Bash `"$@"` forms with `"$v"`, the two clean `-s --` here-string fixtures, and the file-backed Bash script | `destructive`, unrejected | `not allowlisted`, `runs code the gate cannot read` |
| All four reviewed `find` actions with semicolon terminators and both supported plus actions, forwarding fixed `true` or `{}` | `destructive`, unrejected | `not allowlisted`, `find executes a command`, `runs code the gate cannot read` |
| `xargs` forwarding fixed `$0` or input-supplied `"$@"` | `destructive`, unrejected | `not allowlisted`, `runs code the gate cannot read` |
| `xargs -I% %` | `privileged`, rejected | `not allowlisted`, `unreadable command word`, `requests elevation` |
| Bare Bash with `sudo -i $x`, its literal counterpart, `sudo -S $x`, `sudo --unknown`, `sudo true $x`, `sud\${x}o -i` or `sudo -i $x (` | `destructive`, unrejected for each | `not allowlisted`, `runs code the gate cannot read` |
| Forwarded EXIT trap in `sh` and clean Bash | `destructive`, unrejected for each origin | `not allowlisted`, `runs code the gate cannot read` |
| Each #291 budget payload launched explicitly or through `env -S` | Explicit launcher `mutating`, unrejected. Split launcher `destructive`, unrejected. | Explicit launcher `not allowlisted`. Split launcher additionally reports `runs code the gate cannot read`. In C4 the mixed pair also retains the unreadable-code verdict with the split launcher unassessed. |

## Patch rationale and target anchors

- The split parser produces argv directly. Unquoted `\_` separates words even at
  the start of the split string. Double-quoted `\_` contributes a space inside an
  argument. The pre-pass preserves the original argument order and accepts one
  recognized split option, including the long alias. It uses the same command
  policy and clean-prefix test on the result. Variable-dependent text and unreviewed
  split forms retain the opaque path. Bash or Python shell splitting would give
  different argv for the required escape case. `src/nl_shell/gate/rules.py:448-450,498-501,542-578,672-681,749-752`,
  `targets/ubuntu-26.04/commands.toml:229-240`.
  [uutils 0.10.0 split grammar](https://raw.githubusercontent.com/uutils/coreutils/0.10.0/src/uu/env/src/split_iterator.rs#L128-L226) ·
  [uutils original-argv pre-pass](https://raw.githubusercontent.com/uutils/coreutils/0.10.0/src/uu/env/src/env.rs#L542-L665)
- Forwarding uses the raw post-script list so `--` in the `$0` slot stays in that
  slot. The reviewed forms pass argv to the ordinary command rules, with the §2
  command-word checks and child-shell semantics. This covers trailing slash and dot
  components, out-of-directory paths, and an EXIT trap that may run before the child
  exits. The existing `find` action floor and `find`/`xargs` replacement words
  carry through. Rebuilding shell source from argv would assign new syntactic roles
  to characters that the child receives as data. `src/nl_shell/gate/__init__.py:283-301`,
  `src/nl_shell/gate/rules.py:282-283,555-578,644-667,672-681`,
  `targets/ubuntu-26.04/commands.toml:242-260,396-425,559-565`.
- The clean launcher uses #291's recursive assessment and #292's final literal-stdin
  proof. The standalone `-s --` forwarding template ends the script and preserves
  established feed policy at the forwarded invocation. The classification creates
  the two budgets once, the nested callback shares both, and the split parser charges
  decoded words to the same command budget. The walker fixture needed 685 copies of
  `:` with the shorter split launcher, compared with #291's 679. The command fixture
  uses the original 128 nested `env -i` prefixes. Both individuals are the ordinary
  mutating verdict and each mixed pair reports the intended budget.
  `src/nl_shell/gate/__init__.py:152-201`, `src/nl_shell/gate/parse.py:213-226`,
  `src/nl_shell/gate/rules.py:308-348,351-358,463-465,619-642,756-775`,
  `targets/ubuntu-26.04/commands.toml:405-415`,
  `tests/test_gate_bash_command_string.py:128-169`.
- B′ keeps the opaque verdict, then runs the full option checks for established
  argv in one completely matched Bash command. Whole-parameter operands are unknown
  words in their original positions. Fully literal text takes the same B′ route.
  The fallback still accounts for separately established elevation, and malformed
  syntax or an unresolved command name supplies only the fallback in the named cases.
  `src/nl_shell/gate/rules.py:389-418,424-450,483-501,518-526`,
  `docs/design/specs/policy-gate/v1.md:147-154`.
- Target rows declare the relevant builtin name positions. The `test` and `[` scan
  keeps later `-v` predicates visible. The numeric proof clears the walker's generic
  arithmetic finding only when one complete reviewed invocation accounts for the
  source. For explicit arithmetic writes it reuses the §3 session-name policy and the
  target's §5 forbidden names. Tests cover a plain assignment chain, compound writes
  with an unresolved prior value, and comma-separated writes. A whole-source check
  avoids treating a generic finding as if the walker had attributed it to a particular
  operand. `src/nl_shell/gate/__init__.py:42-70,203-211,265-280`,
  `src/nl_shell/gate/rules.py:612-617`, `targets/ubuntu-26.04/commands.toml:574-579,661-676`.
- The vector additions follow the existing literal Bash vectors. The former opaque
  `env -S sudo true` proposal fixture moves to a direct-`sudo true` comparison in the
  new test because the actual split now establishes both words. The spec and threat
  model document the bounded templates, decision B′ and the remaining fallback.
  `targets/ubuntu-26.04/gate-vectors.toml:175-226`,
  `tests/test_gate_commands.py:318-353`, `docs/design/specs/policy-gate/v1.md:122-192`,
  `.oss-scanner/threat_model.md:228-253`.

## Test refutation and publish checks

- **Genuine red.** The configured C4 runner reverted the production hunks and left
  the regression file in place. With only `tests/test_gate_text_operands.py` selected,
  all 149 passed with the patch and 107 failed on the base. The unfiltered C4 run also
  passed and reported 107 verdict failures with production reverted. `tests/test_gate_commands.py:51-57`, `engine/scripts/run-verify.sh:149-191`
  in the harness.
- **Production path.** Every regression calls `gate.classify` with the Ubuntu target
  and an explicit origin. Pytest loads the worktree's package and actual policy rows.
  The budget tests rely on the real walker and command assessor.
  `src/nl_shell/gate/__init__.py:138-159`,
  `src/nl_shell/gate/rules.py:241-253,756-775`, `pyproject.toml:39`.
- **Fixture includes the fault.** Tests supply the full split input, quoted arithmetic
  and name operands, the real child positional slot including `--`, `find`'s `{}`,
  and `xargs`'s input position. The EXIT trap case includes its action and EXIT
  condition. The budget pairs combine actual nested launchers whose individual
  verdicts are asserted. `src/nl_shell/gate/rules.py:282-283,570-578,644-667`,
  `tests/test_gate_bash_command_string.py:134-169`.

The managed target pre-commit hook ran with the patch staged in an isolated index.
Both pinned gitleaks hooks passed and the machine-local-files hook found no matching
path. The target's configured hook has no formatter. `.pre-commit-config.yaml:14-36`

Both registered parser probes passed. The full T3 run reported 2,380 passes, three skips
and 52 failures. The same 52 failures reproduced with the patch's production changes
reverted. The failures affect the existing reader and teacher tests that need local
TCP or Unix-domain sockets. `tests/test_reader.py:291`

NEEDS-HUMAN external dependency: local-sockets — sandbox denies local TCP and Unix-domain sockets, blocking full-suite green evidence

```toml
[[doctor.checks]]
id    = "local-sockets"
cmd   = ".venv/bin/python3 -c 'import os, socket, tempfile; d = tempfile.TemporaryDirectory(); u = socket.socket(socket.AF_UNIX); u.bind(os.path.join(d.name, \"doctor.sock\")); u.listen(); t = socket.socket(); t.bind((\"127.0.0.1\", 0)); t.listen()'"
hint  = "Run the suite in an environment that permits local IPv4 and Unix-domain listeners."
level = "MISSING"
```
