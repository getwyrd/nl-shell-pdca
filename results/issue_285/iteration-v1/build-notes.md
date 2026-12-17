# Issue #285 build notes

The patch targets `getwyrd/nl-shell@main` on the driver's folded base
`7269ca2e7c5f21b3f8e5825d17f2f9aebb668d46`. Before editing, the effective
history showed #291 at `c3442a66bfb4c0bb7eb9ea856d2c200a2af55c68` and #292 at
`3101343b304996d1b211367b943d20f21d04cf3e`, above the Plan base `a9af7af6`.
The shared callbacks and the two literal launcher branches are visible at
`src/nl_shell/gate/__init__.py:167-198` and `src/nl_shell/gate/rules.py:619-642` on
the effective base. History across the gate, target data, tests, spec and threat
model showed both prerequisite implementations and the older command-table change
at `43a0e8e`. The new regression path had no prior entry. There was no carry-forward
block in the brief.

## Rationale and source citations

| Change | Effective-base anchor and implementation |
| --- | --- |
| Literal `env` split argv | The existing target row at `targets/ubuntu-26.04/commands.toml:229-240` declares the two split options. The generic opaque branch at `src/nl_shell/gate/rules.py:498-501` previously handled both. The parser in `src/nl_shell/gate/text_operands.py:27` follows the reviewed [uutils 0.10.0 split grammar](https://github.com/uutils/coreutils/blob/0.10.0/src/uu/env/src/split_iterator.rs#L128-L317), including unquoted `\_` as a separator and double-quoted `\_` as an in-word space. The splice in `src/nl_shell/gate/rules.py:743` feeds the existing argv evaluator and charges the shared command budget for the text. A possible second splice in the original option prefix stays opaque. uutils scans that prefix before parsing the resulting argv. [uutils argv preprocessing](https://github.com/uutils/coreutils/blob/0.10.0/src/uu/env/src/env.rs#L542-L657) |
| Arithmetic and names | The base declaration, unset and reader rows are at `targets/ubuntu-26.04/commands.toml:575-579` and `:662-677`. The updated rows starting at `:681` identify the builtin's operand positions, preserving the existing declaration mutation reason. The arithmetic and name grammars at `src/nl_shell/gate/text_operands.py:7-18` and the policy at `src/nl_shell/gate/rules.py:723-741` add the opaque floor where evaluation is unresolved. The protected write uses the existing names and rejection language from base `src/nl_shell/gate/__init__.py:265-274` and `src/nl_shell/gate/rules.py:504-507`. |
| Walker arithmetic finding | The base consumes location-free walker findings in `src/nl_shell/gate/__init__.py:197-211`. The exception at patched `:204-209` requires the entire source to match a single reviewed numeric invocation at `src/nl_shell/gate/text_operands.py:147`. The exact-source proof accounts for the finding before the gate drops it. Other findings and unknown arithmetic still receive the existing walker rejection. |
| Runtime command words | The base clean-launcher match is at `src/nl_shell/gate/rules.py:555-578`, its two Bash paths at `:619-642`, and the target rows at `targets/ubuntu-26.04/commands.toml:397-424`. The updated rows at `:406` and `:419`, the forwarding grammar at `src/nl_shell/gate/text_operands.py:101`, and its use at `src/nl_shell/gate/rules.py:526-536` and `:784-832` preserve explicit argv terms. The Bash stdin form clears the opaque floor for a single already reviewed no-argument builtin from the stream-preserving list. File-backed code and other unproven stdin contexts keep the fallback. |
| Wrapper floor | Base `docs/design/specs/policy-gate/v1.md:122-125`, `targets/ubuntu-26.04/commands.toml:243-261`, and `src/nl_shell/gate/rules.py:570-578` and `:644-670` establish the wrapper paths. The implementation keeps the existing find action floor, recognizes the raw terminating `{}` in the supported plus forms, and retains input-derived words as nonliteral. Xargs explicitly raises its floor for a nonliteral effective command. See patched `src/nl_shell/gate/rules.py:667-676` and `:834-858`. |
| B′ | The base fallback is at `src/nl_shell/gate/rules.py:448-450`. The branch at patched `:557-574` keeps it and assesses whole fixed command words and options in the simple prefix proved by `src/nl_shell/gate/text_operands.py:121`. It applies established option effects before returning at `src/nl_shell/gate/rules.py:594`. An unknown suffix supplies no command default or option value. |
| Shared limits | Base `src/nl_shell/gate/parse.py:213-226` spends actual walker work, base `src/nl_shell/gate/rules.py:352-358` owns the command allowance, and base `src/nl_shell/gate/__init__.py:167-197` closes over both. The split path at patched `src/nl_shell/gate/rules.py:766-781` can establish the same literal launcher, which calls the existing callback at `:829-830`. Distinct `:` and `env -i` payloads follow the base budget probes at `tests/test_gate_bash_command_string.py:134-169`. |
| Policy data, docs and tests | New vectors follow the base Bash vectors at `targets/ubuntu-26.04/gate-vectors.toml:171-226` and the rejection-only vector schema at `src/nl_shell/gate/vectors.py:100-104`. The spec updates base `docs/design/specs/policy-gate/v1.md:147-193` and the threat model updates base `.oss-scanner/threat_model.md:229-254`. The target fixture follows base `tests/test_gate_commands.py:51-57`. The previously opaque `env -S sudo true` expectation at base `:332` moves to the new public test at `tests/test_gate_text_operands.py:49`, which expects the now-proven direct elevation policy. |

A shell tokenizer for all text was ruled out on semantics. Shell whitespace and quote
removal would miss the separator behavior and pre-expansion option processing in uutils.
A second Bash walker would duplicate the syntax contract in
`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:32-49`. An unconditional filter
for the walker arithmetic finding would also clear findings from out-of-scope
arithmetic in the same source. The targeted proof keeps that finding unless every
source byte belongs to the reviewed invocation. A fresh nested budget would violate
`docs/design/specs/policy-gate/v1.md:181-184` and would let the aggregate tests pass
without exercising the required exhaustion.

## Pre-fix public verdicts on the effective base

The initial project runner pass, before production changes, reported 52 failed and
35 passed. C4 repeated the assertions with the final test and the production hunks
reverted. In this table, “unreadable code” abbreviates the literal reason
`runs code the gate cannot read`. The existing default reason is `not allowlisted`.

| Fixtures in the bundle test | Effective-base class, policy reasons and rejection |
| --- | --- |
| `env` short and long split forms at `tests/test_gate_text_operands.py:30-49` | `true`, quoted `sudo true`, the escaped-delimiter cases, the quoted-space case, the variable and the unmatched quote were destructive, with the default reason and unreadable code, unrejected. The separate `env -S sudo true` was privileged and rejected with unreadable code and `requests elevation`. |
| `declare -i`, `typeset -i`, `local -i`, `let` at `:55-71` | Both expressions were session-altering for declarations, with `variable assignment`, and mutating for `let`. All had the default reason and a walker arithmetic rejection. Declarations with `n=a[$v]` also had the walker finding for assigned substitution text. The protected assignment had the same declaration class and rejection with no `assignment to SUDO_PROMPT is rejected` reason. |
| Subscripted names at `:74-97` | Numeric forms already passed the direct builtin assertions. `unset` was session-altering with `session builtin`, a subscripted declaration assignment was session-altering with `variable assignment`, and the other cases were mutating with the default reason. All unresolved forms kept those classes, rejected with the walker arithmetic finding and lacked the unreadable-code reason. Unset added a subscript finding, and a declaration assignment also reported declaration subscript and assigned substitution findings. |
| Reviewed shells and other runtime words at `:99-130` | Fixed and unresolved `$0` and `"$@"` were destructive with the default and unreadable-code reasons, unrejected. This also held for Bash stdin, the file-backed Bash script, and fixed or input-derived xargs forwarding. The root-shell forwarding cases through `$0` were privileged and rejected with `requests elevation` and unreadable code, with no `opens a shell`. The direct replacement `xargs -I% %` was already privileged and rejected with `unreadable command word`. |
| All find actions and both plus forms at `:132-151` | Fixed and substituted inner words gave destructive, with `find executes a command` and unreadable code, unrejected. Root-shell forwarding was privileged and rejected with possible elevation, with no `opens a shell`. |
| B′ cases at `:154-161` | All three were destructive with the default and unreadable-code reasons, unrejected. |
| Shared limits at `:164-184` | Clean individual launches were mutating and unrejected with the default reason. Split launches and aggregates were destructive with the default and unreadable-code reasons, unrejected. Neither aggregate exhausted a budget because the split launch never reached the nested assessment. |

## Refuting the test

- **Genuine red.** C4 reversed the production changes while keeping the tests in
  place. An independent C4 pass selected only the new module. It ran 94 cases,
  with 57 failures before the fix and 94 passes after it. All failures were
  verdict assertions from
  `tests/test_gate_text_operands.py:21-27` or the explicit aggregate assertions at
  `:177-182`. There were zero setup or collection errors. With production reapplied,
  C4 reported 698 passes and one skip. The other altered test file supplied zero of
  the red failures. See `engine/scripts/run-verify.sh:167-207`.
- **Production path.** The new test imports the public gate and calls
  `classify(command, origin="proposal", target_id="ubuntu-26.04")` at
  `tests/test_gate_text_operands.py:17-18`. Production loads the target at base
  `src/nl_shell/gate/__init__.py:152-160` and assesses its invocations at
  `:228-242`. The test uses no mocks and no substitute parser.
- **Fault in the fixture.** The test includes actual split text and the variable and
  malformed quote, arithmetic names with unresolved subscripts, literal command and
  input-derived command positions, and all reviewed find terminators. The two
  aggregates at `tests/test_gate_text_operands.py:164-184` each supply one clean and one
  split-encoded launcher. Each launcher alone matches the ordinary verdict. The
  pair exercises the real shared budget and produces decision C with its specific
  exhaustion reason. The previously passing fixtures guard conservative outcomes.

The runner's registered tree-sitter-bash, bashwalker 0.2.1 and work-count probes
passed (`pdca.toml:783-806` in the harness). The focused gate suite passed 1,086
tests with one skip, including the target vectors. The target's managed pre-commit
hook passed both gitleaks checks on the full staged patch in a worktree-local index
(`.pre-commit-config.yaml:14-38`). The canonical test and bundled test are
byte-identical. `git diff --check` and a reverse apply check passed.

NEEDS-HUMAN external dependency: local-sockets — the sandbox denies IPv4 and Unix-domain socket creation for reader and teacher integration tests, blocking a green whole-suite T3 result

```toml
[[doctor.checks]]
id    = "local-sockets"
cmd   = ".venv/bin/python3 -c 'import os, socket; a = socket.socket(); a.bind((\"127.0.0.1\", 0)); a.listen(); b = socket.socket(socket.AF_UNIX); b.bind(\"\\0pdca-doctor-\" + str(os.getpid())); b.listen()'"
hint  = "Run T3 in a worker that permits ephemeral IPv4 loopback and Unix-domain listeners."
level = "MISSING"
```

The whole-suite attempt advanced into the PTY tests before its 180-second ceiling.
A follow-up project-runner pass excluding the PTY session module reported 2,121
passes, three skips and 52 socket-related failures. The failures occurred in the
reader HTTP test at `tests/test_reader.py:291` and in teacher client and endpoint
tests that open sockets. The socket calls returned `PermissionError: [Errno 1]
Operation not permitted`. The classifier verification completed independently
through the designated C4 wrapper in the harness's `docs/INTEGRATION.md:57-63`.
