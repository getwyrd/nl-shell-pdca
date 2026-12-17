<!-- pdca:split-proposal v1 -->
# Split proposal — issue 285

## Why this slice is oversized

The third sign-off sent four distinct policy behaviors back to Plan. Each has a separate baseline failure and review boundary. The bundled attempt passed C4 but missed two forwarding regressions, so the forwarding brief binds argument cardinality and batched `find` reason preservation to its own acceptance tests.

## Wave sketch

Build in proposal order, one child per wave. Each pair can edit `src/nl_shell/gate/rules.py`, the Ubuntu policy or vector tables, and the same policy spec and threat model. The children can ship independently, so the sibling edges are `Conflicts with`. External prerequisites are named in the ordering notes and will be set by tracker ID in the materialized briefs where required. `7269ca2` is the recorded integration tip with #291 and #292. Verify line numbers and red verdicts on the actual folded tip for each wave.

<!-- pdca:child child-1 -->
# Brief — Ubuntu env split-string policy

- **Slug:** gate-env-split-string
- **Defect:** The Ubuntu `env` row sends `-S` and `--split-string` to the generic code fallback even when the uutils grammar establishes a literal argv. On `7269ca2`, the split-string effect is declared at `targets/ubuntu-26.04/commands.toml:229-240` and falls through `src/nl_shell/gate/rules.py:448-450,498-501`.
- **Success criterion:** `tests/test_gate_env_split.py` shows that documented literal split strings take the matching inner policy at the wrapper floor. Assert class, reasons and rejection for short and long forms, a reviewed escape delimiter, quoting and trailing literal argv. Unsupported interpolation, malformed quoting and unproven boundaries retain decision B and independent rejection. Preserve the existing proposal rejection for the ambiguous elevation case in `tests/test_gate_commands.py:317-353`. Show that a split-string route reaching a reviewed nested Bash command shares the root command and walker allowances across sibling assessments.
- **Falsifiability:** On `7269ca2` the public classifier gives `env -S 'true'` and `env --split-string=true` `destructive`, unrejected, with `runs code the gate cannot read`, whereas a literal understood benign argv must be `mutating` without that reason. Use plain pytest and the Ubuntu target policy in the driver worktree. C4 runs the changed test with the behavioral hunks applied and again after reversing them. Use a harmless in-memory policy fixture for elevation assertions if needed, and keep budget inputs inert.
- **Invariant to restore:** A reviewed split string can contribute a verdict only for the argv the selected target grammar establishes. Preserve uncertainty and the classification-wide work bound, including any nested assessment. See `docs/design/specs/policy-gate/v1.md:122-154,181-187` on `7269ca2` and ADR-0013, ADR-0023, ADR-0029.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** child-2, child-3, child-4
- **Ordering note:** First of four overlapping children. The nested budget acceptance builds on #291, available in the recorded folded base. Keep #292's existing stdin behavior when it is on the wave base.
- **Reproduction:** Pass `env -S 'true'`, `env --split-string=true` and direct `true` to `nl_shell.gate.classify` with `origin="proposal"` and `target_id="ubuntu-26.04"`. Compare class, reasons and rejection. No subprocess execution is needed.
- **Scope:** Only reviewed Ubuntu uutils `env` split-string rules, their target vectors, policy spec §4.1 and the threat-model description of proposal text and argv boundaries. Keep exotic or unproven option combinations conservative. Out of scope are arithmetic/name operands, new runtime forwarding forms, B′, #206 and version pins.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-work-count`
- **Test file:** tests/test_gate_env_split.py
- **Difficulty:** medium
- **Surfaces:** data
- **Citations expected:** On `7269ca2`, follow the selected-target fixture `tests/test_gate_commands.py:51-57`. Mirror the clean-launcher assessment's shared accounting at `src/nl_shell/gate/rules.py:555-578,619-642` and `src/nl_shell/gate/__init__.py:167-188`. Use the separate work-budget assertions at `tests/test_gate_bash_command_string.py:128-169`. Check the reference grammar for unquoted `\_`, quoting and variable interpolation. [uutils 0.10.0 split-string parser](https://raw.githubusercontent.com/uutils/coreutils/0.10.0/src/uu/env/src/split_iterator.rs#L150-L225)
- **Prior-art check:** Reviewed gate, target, spec, threat-model and relevant test paths on `origin/main` and `7269ca2`. Merged PR #282 supplies the policy table and fallback and #290 supplies the walker pin. Open PRs #293 and #294 touch these paths and are present in the saved integration base. GitHub returned no closed, unmerged matching PR.
- **Milestone / ADRs:** M1. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** new-feature
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
# Brief — arithmetic and subscripted name policy

- **Slug:** gate-arithmetic-and-names
- **Defect:** The gate treats a reviewed literal builtin expression as unproven and lacks a policy distinction between known and unresolved subscripted names. On `7269ca2`, `src/nl_shell/gate/__init__.py:197-213` consumes walker findings and `src/nl_shell/gate/rules.py:612-613` handles declaration assignments without this operand distinction.
- **Success criterion:** `tests/test_gate_arithmetic_names.py` verifies paired literal and unresolved operands through the Ubuntu public classifier. Proved integer expressions for `declare -i`, `typeset -i`, `local -i` and `let`, and proved literal subscripts in named builtin operand positions, retain their ordinary builtin policy and no unreadable-code reason. Unknown or unsupported arithmetic/name operands receive at least decision B and keep any independent refusal. Proved writes to existing session or protected names retain the corresponding assignment reason, class and hard rejection where required. Include plain and compound arithmetic assignment or keep an unsupported form explicitly opaque with all independently established rejections. Preserve unrelated parser rejections.
- **Falsifiability:** `declare -i 'n=1+2'` and `let 'n=1+2'` currently reject a proposal as unparseable on `7269ca2`. Their positive assertions must fail on the folded base with only this child's production hunks reversed. Pair `test -v 'a[1]'` with `test -v 'a[$v]'` and test both origins as applicable. Run the new file with the ordinary pytest configuration and public API.
- **Invariant to restore:** Operand classification preserves §3 session assignments, §5 hard rejections and the unreadable-code floor where evaluation is uncertain. Evidence for one reviewed arithmetic operand cannot discharge unrelated walker findings. See `docs/design/specs/policy-gate/v1.md:63-77,101-110,147-154,194-215` on `7269ca2` and ADR-0013 and ADR-0015.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** child-3, child-4
- **Ordering note:** This slice shares core gate and policy paths with the other children. Arithmetic acceptance can be proved independently of env, forwarding and B′ behavior.
- **Reproduction:** Classify the literal `declare` and `let` examples above and `test -v 'a[$v]'` as proposal origin with `target_id="ubuntu-26.04"`. Check the current parse refusal and builtin policy reasons without executing Bash.
- **Scope:** Reviewed integer-attribute options and `let` operands, and name slots of `unset -v`, `test -v`, `[ -v … ]`, `printf -v`, `read` including `-a`, `mapfile`, `readarray`, `getopts`, `wait -p` and declarations, including subscripted assignments. Update corresponding Ubuntu rows/vectors, spec and threat model. Out of scope are standalone arithmetic commands, `[[ -v ]]` walker coverage, wider Bash expressions, new protected names, stored code and the other split children.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-work-count`
- **Test file:** tests/test_gate_arithmetic_names.py
- **Difficulty:** high
- **Surfaces:** data
- **Citations expected:** Mirror assignment and rejection composition at `src/nl_shell/gate/__init__.py:265-280` on `7269ca2`. Cite the walker finding surface at `src/nl_shell/gate/parse.py:218-229`, the current declaration row at `targets/ubuntu-26.04/commands.toml:661-664` and the selected-target fixture at `tests/test_gate_commands.py:51-57`. Use harmless expression text and explicit class, reasons and rejection assertions.
- **Prior-art check:** Reviewed gate, target, spec, threat-model and test paths on `origin/main` and `7269ca2`. Merged PR #282 supplies the declaration policy and #290 supplies the pinned walker. Open PRs #293 and #294 touch shared paths and appear in the saved integration base. No closed, unmerged PR matched the affected paths.
- **Milestone / ADRs:** M1. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** new-feature
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
# Brief — runtime command forwarding policy

- **Slug:** gate-runtime-command-forwarding
- **Defect:** Reviewed shell forwarding of `$0` and `"$@"` stays opaque even when argv is established. The prior attempt lost the unreadable-code reason when a discarded slot could change argv cardinality and when a `find` batch terminator was mistaken for a forwarded word. The baseline uses shared option scanning and wrapper handling at `src/nl_shell/gate/rules.py:555-578,619-680` on `7269ca2`.
- **Success criterion:** `tests/test_gate_runtime_forwarding.py` proves that reviewed `sh`/`dash -c`, clean Bash `-c`, and proven literal Bash stdin forwarding assess exact effective argv at the wrapper floor and preserve per-word policy reasons, hard rejections, nested stored-code opacity and shared work limits. A `--` after a `-c` operand keeps its positional meaning. If quoting, splitting, globbing, brace or array expansion can change the number of argv fields, retain decision B, including when uncertainty affects only the would-be `$0` slot of `"$@"`. Include the supported `find` actions and `xargs`. In both `find -exec` and `-execdir` batched forms, a filename-derived command must retain the unreadable-code reason even when the existing `find` floor already makes the class `destructive`. Check the `{} +` boundary with and without a separate literal slot, and compare to a fixed command word. Input-derived `xargs` words remain unresolved. Correct spec §4.1 to define positions by proven runtime argv and say explicitly when uncertainty preserves B.
- **Falsifiability:** `sh -c '$0' true` and `sh -c '"$@"' -- true` currently return `destructive`, unrejected, with the unreadable-code reason on `7269ca2`. Their positive comparisons with direct `true` establish assertion-level red. For the `--` regression, also put a fictitious policy fixture command in the first forwarded slot so dropping that slot would lose a distinct class or rejection. The uncertain boundary and batched-find cases already keep the unreadable-code reason on base and must continue to do so as regression guards. Use plain pytest, typed and proposal origins, the explicit Ubuntu target and inert inputs. Test shared-budget exhaustion through the public entry point.
- **Invariant to restore:** Effective command words receive the same static and target policy as equivalent direct invocations. Unproven argv boundaries preserve the unreadable-code reason, wrapper floors and any independently established rejection. All nested work shares the classification budgets. See `docs/design/specs/policy-gate/v1.md:69-77,93-95,122-154,156-187` on `7269ca2` and ADR-0013 and ADR-0015.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** child-4
- **Ordering note:** Requires #291's literal command path and #292's literal stdin path. Both are on `7269ca2`. Shared policy files require different waves from the other children. Forwarding through an established literal argv can be validated independently of env split-string support and of B′.
- **Reproduction:** Pass the two literal `sh -c` examples above and `true` to `nl_shell.gate.classify`, proposal origin, `target_id="ubuntu-26.04"`. For conservative guards, compare literal and field-count-uncertain slot shapes, and test static `find` action strings with a placeholder in the positional boundary. No filenames or command strings are executed.
- **Scope:** Proven `$0` and `"$@"` shell forwarding, `find` action and `xargs` argument boundaries in those forwarding paths, matching vectors, the spec correction and the threat-model treatment of proposal text, stdin and filenames. File-backed code, other positional grammars, new stored-code rules, other runtime interpreter models and B′ remain outside this slice.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-work-count`
- **Test file:** tests/test_gate_runtime_forwarding.py
- **Difficulty:** high
- **Surfaces:** data
- **Citations expected:** On `7269ca2`, mirror the full nested policy path at `src/nl_shell/gate/__init__.py:167-201` and per-invocation command word checks at `:228-243,283-301`. Reuse the literal-stdin fixture and mixed budget assertions in `tests/test_gate_bash_stdin.py:18-27,190-207`. Cite the wrapper rows at `targets/ubuntu-26.04/commands.toml:242-260,396-425`, direct `find` and scanner callsites at `src/nl_shell/gate/rules.py:644-680` and nested stored-code handling at `:460-475`.
- **Prior-art check:** Gate, target, spec, threat-model and test history includes merged PR #282 and open prerequisite PRs #293 and #294, both in the saved integration tip. No closed, unmerged PR matched the affected paths. The two round-three forwarding findings and corresponding spec correction in #285's sign-off supply acceptance cases for this child.
- **Milestone / ADRs:** M1. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** new-feature
<!-- pdca:end child-3 -->

<!-- pdca:child child-4 -->
# Brief — decision B′ partial evidence

- **Slug:** gate-partial-evidence-floor
- **Defect:** Generic code fallback can lose independently established policy facts inside a partially understood, reviewed Bash command-string operand. `src/nl_shell/gate/rules.py:389-418,448-450` on `7269ca2` can raise from whole words and records decision B without interpreting opaque text.
- **Success criterion:** `tests/test_gate_partial_evidence.py` shows that B′ retains decision B and its unreadable-code reason and can only increase class or add independently justified rejections. A reviewed simple command with proved command identity and an established policy-relevant option must retain the matching direct option reason and rejection despite an unrelated unresolved trailing operand. A partial input must also keep any direct elevated-argv refusal justified by its unresolved word. Pair equivalent fully literal and partial forms to show that established policy facts never disappear. Inputs whose command identity, option boundaries or grammar cannot be established retain the earlier conservative verdict. Test both origins, class, reasons, rejection and shared work accounting.
- **Falsifiability:** On `7269ca2`, the public classifier leaves a quoted Bash `-c` operand containing a simple recognized elevation operation, a literal shell-opening option and an unresolved trailing scalar at `destructive`, unrejected, with the unreadable-code reason for proposal origin. For the new pytest, use a test-only target row for a fictitious command with an explicit policy effect, modelled on a reviewed elevation row. The same test fixture must establish the effect in the direct control and fail the partial-text class, reason and rejection assertions with this child's production hunks reversed. Run unflagged pytest on the folded base and retain B for malformed or unproved controls.
- **Invariant to restore:** B′ accumulates independently proven policy facts without evaluating uncertain text or removing the decision B reason, class floor or stricter rejections. Its work is bounded across the entire classification. See `docs/design/specs/policy-gate/v1.md:53-77,127-154,181-187` on `7269ca2` and ADR-0013, ADR-0015 and ADR-0029.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** Requires #291's shared assessment work bounds. Other children edit shared policy code or contracts, so this is the fourth wave. B′ applies to the immediate reviewed command-string grammar independent of the other children.
- **Reproduction:** Through the public API with `target_id="ubuntu-26.04"`, compare a direct test-fixture command with a literal policy-significant option and the same command in a Bash `-c` operand with a trailing unresolved scalar. The current opaque path never sees the fixture's option effect. The test only classifies strings and makes no execution attempt.
- **Scope:** Raises-only evidence in the reviewed immediate simple Bash `-c` grammar, gate vectors, policy spec §4.1 and the threat model's unreadable-code and budget guarantees. Out of scope are evaluation, general shell grammar, reading scripts from files, changes to forwarding or split-string grammar, and #206.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-work-count`
- **Test file:** tests/test_gate_partial_evidence.py
- **Difficulty:** medium
- **Surfaces:** data
- **Citations expected:** On `7269ca2`, mirror fact accumulation and rejection behavior at `src/nl_shell/gate/rules.py:376-381,389-429,460-501`. Use the shared assessment peer at `src/nl_shell/gate/__init__.py:167-188` and the public classifier fixture at `tests/test_gate_commands.py:51-57`. The test can extend the rules loaded by `src/nl_shell/gate/rules.py:241` with a fictitious command row without changing the shipped policy.
- **Prior-art check:** Reviews by gate, target, spec, threat-model and test paths found merged #282 as the conservative scanning precedent and #290 as the walker pin. The saved base folds open PRs #293 and #294, and no closed, unmerged PR matched these paths.
- **Milestone / ADRs:** M1. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** new-feature
<!-- pdca:end child-4 -->
