# Result — issue 292 / gate-classify-literal-bash-stdin

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The policy treats a script supplied to the reviewed clean Bash launcher on stdin as unreadable code. The command layer reduces the literal input fact to its feed classification and has no proof that the full script bytes reach Bash unchanged. [Issue #284](https://github.com/getwyrd/nl-shell/issues/284)
- Success criterion: `tests/test_gate_bash_stdin.py` exercises the public Ubuntu 26.04 classifier for typed and proposal origins. The clean launcher with `<<< 'true'` or a fully single- or double-quoted `<<` delimiter and literal body `true` returns `mutating`, `rejected=False`, and the same reasons as direct `true` (`not allowlisted`). The acceptance cases verify policy and rejection parity for established scripts, decision B for an unproven effective stream, and #291’s shared limits across `-c` and stdin assessments.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Extend #291’s assessment and limits to literal here-strings and here-docs with fully single- or double-quoted `<<` delimiters when the complete script reaching Bash can be established. Cover effective stdin after redirects and retain decision B for uncertain execution or stream changes. Backslash-quoted and partly quoted delimiters, and the tab-stripping `<<-` form, stay opaque under the pinned walker. Other script sources, standalone dependency changes, other grammars, immediate `eval`, runtime command-word handling, decision B′ and #206’s stored-code interpretation and protected variables are out of scope. Change the reviewed target row where needed to express the stdin behaviour. Update vectors, draft spec §4.1 and the threat model in the same patch. In `tests/test_gate_bash_command_string.py`, update only #291’s transition guard for the now-supported bare here-string and keep its `-c` controls. T3 runs both files and the vector table, while T2 checks the threat-model touch.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (18 of 94 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Task under review: issue #284/#292. Clean-launcher Bash (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`) given a literal script on stdin (`<<<`, or `<<` with a fully single- or double-quoted delimiter) should be classified from the bytes Bash actually runs, not by the unreadable-code floor. All rejections, the conservative floor for unproven streams, and #291's shared work budgets must be kept.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable criterion: three positive feed forms × two origins must equal direct `true` (`mutating`, `not allowlisted`). It also lists explicit opaque/rejection/budget acceptance cases, a scope fence (backslash/partial/`<<-` delimiters stay opaque) and a #291 ordering note. #291 is present on base `6f22152` (`literal_command` row at `targets/ubuntu-26.04/commands.toml:405`). |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself in `$PDCA_TARGET`. With the `src/` and `targets/` hunks reversed, `tests/test_gate_bash_stdin.py` has 18 of 94 failures. All six `test_literal_true_feed` cases fail with `destructive != mutating`. That matches `gate-logs/C4-verify.log` and establishes red without relying on #291's assertion edit. |
| C3 Change | PASS | The change adds the `literal_stdin` row at `targets/ubuntu-26.04/commands.toml:406` and effective-stdin extraction in `src/nl_shell/gate/rules.py:298-313`, routed through the shared `literal_bash` at `rules.py:583`. It also adds the stream-integrity allowlist `_preserves_script_stdin` (`src/nl_shell/gate/__init__.py:250`, applied at `:225`), with spec §4.1, threat-model, vector and test updates in the same patch, as the brief requires. |
| C4 Verification (red→green) | PASS | My own re-run in `$PDCA_TARGET` with the harness venv (bashwalker 0.2.1, tree-sitter-bash 0.25.1, matching the `pyproject.toml:20` pin) gave: green 94/94 on both bundle files, and 890 passed / 1 skipped across the bundle tests plus `tests/test_policy_gate.py` and `tests/test_gate_commands.py`, which include the vector table. Red is 18/94 with production reverted. This matches `gate-logs/C4-verify.log`. |
| C5 Causal adequacy | PASS | This removes the cause rather than guarding it: stdin is no longer reduced to its feed kind. The fix uses the walker's `Invocation.stdin` value when every fd-0 redirect is a direct literal here-feed (`rules.py:298-313`). The last redirect wins: `<<< 'cat' <<'EOF'\ntrue\nEOF` classifies like `true`, which matches bash. No capability probe or symptom guard was added, so the smell test does not fire. |
| T1 Structure | PASS | No T1 gate is configured, so this is a reviewer read. The stdin path reuses #291's `literal_command` entry, which is renamed to `literal_bash` and keyed `literal_stdin` vs `literal_command`, along with its shared walk/command budgets. There is no parallel classifier. A stdin script cannot launch a further nested Bash (`trusted_launcher` is `None` when `from_stdin`, `__init__.py:227-228`), which is conservative. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows security-relevant paths touched and `.oss-scanner/threat_model.md` updated (`:242-250`). Spec §4.1 (`docs/design/specs/policy-gate/v1.md:165-174`) describes the same allowlist the code enforces: `:`/`true`/`false` with no operands, `export` with literal names, and a standalone `env -i…true` chain. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log` shows 2217 passed, 2 skipped, with only pre-existing pty `DeprecationWarning`s. My targeted re-run of the gate, vector and bundle tests is green as well (890 passed). |
| T4 Contribution | N/A | The `T4-contribution` row is `deferred`: `pr-description.md` has not been drafted yet, and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log`). Separately, `host-docs` passed: docs immutability OK, 91 links with 0 broken, 30 ADRs with 0 problems (`gate-logs/host-docs.log`). |
| T5 Judgment | PASS | The iteration-1 finding is addressed. `env -i cat`, `env true` and `export -f x` are now asserted opaque (`tests/test_gate_bash_stdin.py:80-82`). Mutating the identifier regex now gives 2 failures, and accepting any `env` chain gives 4. Seven other guards in `_preserves_script_stdin` (the `command.split()` equality, the stdin-terminal check, `layer.redirects`, the assignment-role check, word-literal, operand-free `true`, and the single-invocation `env` check) survive mutation with tests still green. But in a 37-case probe they only widened harmless shapes (`env -i true # x`, `true \| true`, `true &`, `x=1 true`, `true x`) or were redundant with other guards. No mutant cleared the floor for a stream reader. That leaves defence-in-depth coverage gaps, not a soundness defect. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to accept this allowlist as the policy line. A stdin script clears the unreadable-code floor only when every command is operand-free `:`/`true`/`false`, `export` of literal names, or a standalone `env -i…true` chain. Anything else (including harmless `true 2>/dev/null`-style redirects inside the script, `true &`, `if`-less pipelines) stays `destructive`. That is safe but narrow, and it trades usefulness for proof that Bash's own script stream is not consumed. Also note: the `env` in the allowed chain resolves via bash's default PATH (`/usr/local/sbin:/usr/local/bin:…` on this host). That shadowing risk is the same one #291's `-c` path already has (§7 live resolution pending), not something this patch adds. |

Notes:
- Prior art: the brief records path-scoped checks of merged history (#204/PR #282, #289/PR #290, #291) and the one closed-unmerged PR (#227, workflow file only). None of these touches the affected files. I can't settle this mechanically from the bundle; I'm taking the brief's record.
- External dependencies (`tree-sitter-bash`, `bashwalker-work-count`) were met. The real pinned walker 0.2.1 ran in both my re-run and the gate runs, with no shim or curated stand-in.
- Brief's "record the effective prerequisite SHA": the base I tested is `6f221521844b21623e54e8418a13ebb019aa83e1`, with #291 present. The budget fixtures (679 `:` / 128 `env -i`) needed no recalibration there.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: gate-classify-literal-bash-stdin (#292 / #284)

Grounded on the patched tree at `$PDCA_TARGET`. I ran the probes through the public `nl_shell.gate.classify` with the harness `.venv` (bashwalker 0.2.1). I ran the mutation tests on a scratch copy in my cwd.

- **Evidence: attempted to refute, could not.** `gate-logs/C4-verify.log` shows 18 of 94 tests red with the production hunks reverted and all 94 green with them applied. The red tests include all six `test_literal_true_feed` cases, which fail on `cls: 'destructive' != 'mutating'`. They go through the production path (`gate.classify`, `tests/test_gate_bash_stdin.py:15`) and do not use a re-implementation. The assertion `classify(launcher) == direct` (`tests/test_gate_bash_stdin.py:33`) compares the whole `Result`, so it is not a tautology. I reproduced green locally: 94 passed.
- **Fix: attempted to break the stdin gate, could not.** Each of these keeps `runs code the gate cannot read` (`src/nl_shell/gate/__init__.py:225`):
  - `select x in a; do true; done` (an implicit stdin reader)
  - `while true; do :; done </dev/null`, `{ true; } <&0` and `true &`
  - `coproc true`, `(( x = 1 ))` and `[[ -v a[$(cat)] ]]`
  - `export POSIXLY_CORRECT=1` and `export BASH_ENV=…`
  - partly quoted delimiters (`<<'E'OF`, `<<'EOF'""`, `<<'EOF'x`)
  - a nested launcher inside the stdin script (blocked by `trusted_launcher = None` when `from_stdin`, `src/nl_shell/gate/__init__.py:227`)

  The supported forms `0<<< 'true'`, `<< 'EOF'` (with a space before the delimiter) and `case x in x) true;; esac` correctly reach `mutating`.
- NEEDS-HUMAN [impl] — The two guards that make the `env` allowance "standalone" are each untested: `len(layer.invocations) == 1` at `src/nl_shell/gate/__init__.py:269` and `argv == command.split()` at `src/nl_shell/gate/__init__.py:273`. Removing either one alone leaves all 94 bundle tests green, because the other guard still covers it. Removing both leaves all 284 tests green across `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py` and `test_policy_gate.py`. With both removed, `L <<< 'export PATH=/tmp; env -i true'` is classified `session-altering` with no unreadable-code reason. In that case `/tmp/env` is an arbitrary program that shares Bash's fd 0 and can read the rest of the script stream, which is the exact hole the code comment at `:270-271` says it closes. This is the same weakness last round's carry-forward raised for the identifier and `env` branches, now on the next guard down. Suggested fix: add `f"{LAUNCHER} <<< 'export PATH=/tmp; env -i true'"` and `f"{LAUNCHER} <<< 'true; env -i true'"` to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:396-418`). Also add one case that only the `command.split()` guard catches, such as `env -i true # x` or `case x in x) env -i true;; esac`. Then dropping either guard turns at least one test red.
- **Verdict: no unwarranted gate claim found.** C4 and T3 pass as their logs state. T4-contribution is `deferred` to publish, as expected. The threat model and spec §4.1 text (`docs/design/specs/policy-gate/v1.md:165-175`) matches the allowlist the code enforces (`:`/`true`/`false`, `export` with literal names, a standalone `env -i … true` chain).
- **Out of scope, not filed against this diff:** stdin and `-c` share some acceptances. `export LC_ALL=<locale>; true` is accepted by both, and that can change how Bash parses later script text. `-c 'export PATH=/tmp; env -i cat'` is `session-altering` under #291. These come from #291's shared policy, and this patch keeps the two paths consistent.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: gate-classify-literal-bash-stdin (#292 / #284)

**Attacker-reachable inputs this diff touches:** the command text the policy gate classifies. That covers model proposals (threat model "Where untrusted input enters" item 5) and retrieved history (item 6). The diff changes how the gate reads the stdin script given to the reviewed clean Bash launcher (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`) through direct literal `<<<` feeds and fully quoted `<<` feeds. A proposal supplies the outer argv, the redirects and the script bytes. Relevant properties: "Nothing that isn't read-only runs without a confirm", "The gate assumes nothing is safe until it has proof", and "Privileged commands always need a confirm" / sudo rejections. The worst outcome this lens looks for is a High: a privileged or destructive step classed lower, or a lost rejection.

## Findings

No finding. I looked for ways to make the bytes Bash actually executes differ from the bytes the gate assesses, and for ways to lose a rejection or raise. I did not find either.

## What I checked

I could not import the pinned toolchain from the target. I rebuilt it offline in this sandbox from the local uv cache (`bashwalker==0.2.1`, `tree-sitter==0.27.0`, `tree-sitter-bash==0.25.1`) and ran the patched `nl_shell.gate.classify` from `$PDCA_TARGET/src` against crafted inputs for both origins.

- **Effective fd 0 versus the bytes the gate assesses** (`src/nl_shell/gate/rules.py:298-312`, `classify` at `:721-729`):
  - Reordered feeds stay opaque when a reader ends up on fd 0. The `<<<` then `<<'EOF'` order with `read x` as the last body stays opaque. The reverse order, where the here-string wins, gives the correct `mutating`.
  - `cat | L <<< 'true'` gives `mutating`. That is correct because the here-string overrides the pipe.
  - Each of these keeps the floor: `<<< 'true' <&-`, `0>&-`, `2<&0`, `0<>f`, `<<< $'…'`, `<<< "$(…)"`, unquoted `<<EOF`, two here-docs on one line, and a here-doc whose closing line has a leading or trailing space (walker finding: "delimiter line bash does not end the body on").
  - The `<<` delimiter test at `rules.py:307-310` only checks the leading quote, so `<<'E'OF` would pass it. The walker marks partly quoted delimiters as untrusted, and an untrusted layer disables `trusted_launcher` (`src/nl_shell/gate/__init__.py:227-228`). The pinned test at `tests/test_gate_bash_stdin.py` (`E'O'F`) covers this.
  - The outer words must equal `literal_stdin` exactly (`rules.py:587-591`). `-s arg`, `--`, `-c … <<< …`, prefix assignments and `sudo` all stay opaque or rejected. The bash row has no `feed` attribute (`targets/ubuntu-26.04/commands.toml:397-406`), so the early return at `rules.py:524-532` skips no forbidden-feed rule. The `sudo` cases keep `forbidden stdin feed` and `rejected=True`, and tests cover them.
- **Proof that the script leaves its input stream intact** (`__init__.py:250-275`):
  - These scripts keep `runs code the gate cannot read`: `read`, `select`, `if read`, `for x in $(cat)`, `case $(cat)`, `true ${x:=$(cat)}`, `export x=$(cat)`, `true | true`, `true &`, `time true`, `exit`, `coproc`, `declare -x`, `readonly`, `export --`, `export a+=b`, `export -f`, `env true`, `env -i cat`, `true >&0`, and function definitions.
  - Substitutions inside `[[ ]]` and `(( ))` are untrusted walker findings, which retain the floor.
- **Parity with #291's `-c` path:**
  - `export` of `SUDO_PROMPT`, `SUDO_ASKPASS`, `BASH_ENV`, `ENV`, `PS4`, `PROMPT_COMMAND`, `SHELLOPTS`, `BASHOPTS`, `POSIXLY_CORRECT`, `BASH_XTRACEFD`, `IFS`, `PATH` and `LC_ALL`/`LC_CTYPE` gives the same class, rejection and reasons through `<<<` as through `-c`.
  - The nested stdin assessment cannot launch a further trusted launcher (`__init__.py:227-228`).
  - Both mixed budget pairs reach decision C (tests at `tests/test_gate_bash_stdin.py`, last test).
- **Non-findings:**
  - `L <<< 'while true; do :; done'` clears to `mutating` and hangs once confirmed. The direct `while true; do :; done` is also `mutating`, so this is parity and not caused by stdin.
  - The `export` of names such as `TMOUT`, `IGNOREEOF` and `HISTFILE` is `session-altering` for a child process that cannot alter the session. That over-classifies, which is safe.
- **Test coverage of the attacker-reachable cases:** the new test covers hostile cases, not only the friendly path:
  - readers, pipes, aliases (`1>&0`), unknown fd 0 (`0<&3`), unquoted, backslash and partly quoted delimiters, `<<-`, `trap`, `-s`;
  - the three cases from the round-1 carry-forward (`env -i cat`, `env true`, `export -f x`);
  - the sudo rejection, and redirect order between two here-strings.

  The order between a here-doc and a here-string, and `select`, are not pinned by tests, but both behave correctly today. That is a robustness note only, not a finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether to accept this allowlist as the policy line. A stdin script clears the unreadable-code floor only when every command is operand-free `:`/`true`/`false`, `export` of literal names, or a standalone `env -i…true` chain. Anything else (including harmless `true 2>/dev/null`-style redirects inside the script, `true &`, `if`-less pipelines) stays `destructive`. That is safe but narrow, and it trades usefulness for proof that Bash's own script stream is not consumed. Also note: the `env` in the allowed chain resolves via bash's default PATH (`/usr/local/sbin:/usr/local/bin:…` on this host). That shadowing risk is the same one #291's `-c` path already has (§7 live resolution pending), not something this patch adds.
- [ ] The two guards that make the `env` allowance "standalone" are each untested: `len(layer.invocations) == 1` at `src/nl_shell/gate/__init__.py:269` and `argv == command.split()` at `src/nl_shell/gate/__init__.py:273`. Removing either one alone leaves all 94 bundle tests green, because the other guard still covers it. Removing both leaves all 284 tests green across `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py` and `test_policy_gate.py`. With both removed, `L <<< 'export PATH=/tmp; env -i true'` is classified `session-altering` with no unreadable-code reason. In that case `/tmp/env` is an arbitrary program that shares Bash's fd 0 and can read the rest of the script stream, which is the exact hole the code comment at `:270-271` says it closes. This is the same weakness last round's carry-forward raised for the identifier and `env` branches, now on the next guard down. Suggested fix: add `f"{LAUNCHER} <<< 'export PATH=/tmp; env -i true'"` and `f"{LAUNCHER} <<< 'true; env -i true'"` to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:396-418`). Also add one case that only the `command.split()` guard catches, such as `env -i true # x` or `case x in x) env -i true;; esac`. Then dropping either guard turns at least one test red.
- [ ] **The tracker record is missing, so the problem statement could not be checked against the thread.** The sandbox has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. So I could not confirm that the brief's defect ("treats a script supplied … on stdin as unreadable code") matches Issue #284, or check for a maintainer constraint or a failed earlier attempt that the brief ignores. The code-side framing does hold up. `rules.py:267-268` reduces `inv.stdin.kind == "literal"` to the bare token `"feed"` and drops the bytes. A `mode="shell"` row with no readable script falls through to `code()`/`default()` and gets `OPAQUE = "runs code the gate cannot read"` (`rules.py:16`, `:375`, `:380`). Someone needs to confirm the thread before sign-off.
- [ ] **The prerequisite has not landed, but the plan treats its output as an existing base.** `dependency-state.json` lists `"291": {"exists": true, "state": "PLANNED"}`. The brief still says "Use the folded base for Do and C4". It cites "`child-1` supplies bounded immediate Bash assessment on the folded base". It also requires "Update the first child's here-string expectation" in a test file that does not exist yet: `tests/test_gate_bash*` matches nothing in the target. `Repo + branch target: getwyrd/nl-shell @ main` is also not the base Do will actually work from. If 291 is revised or dropped, the red leg, the "command-string child's test preserves that verdict" falsifiability line and the T3 two-file run have nothing to stand on. Either make the target the 291 branch explicitly (`Stacks on`) or hold this bundle until 291 is merged.
- [ ] **`bashwalker-work-count` does not resolve.** `External dependencies: tree-sitter-bash, bashwalker-work-count`, but `pyproject.toml:20` pins `bashwalker==0.2.1` and has no such package or extra. The only work budget in the target is the gate's own `_Assessment.remaining = 32768` / `spend()` (`rules.py:295-307`). The brief also puts "standalone dependency changes" out of scope. So either the budget-exhaustion fixtures depend on a walker capability that nothing in this bundle or in 291 is declared to supply, or the name is a phantom. Say which one, and which bashwalker version exposes the walker work count, or drop the entry.
- [ ] **Parts of the success criterion are open-ended and cannot be falsified as written.** "Retain decision B whenever the effective script stream cannot be established, including when it could be consumed, replaced or modified" and "uncertainty about code that may run before Bash returns" do not list any cases. A reviewer cannot tell when coverage is complete. Name the concrete inputs that must stay `destructive`/OPAQUE, for example:
- [ ] **"An equivalent quoted literal here-document" is ambiguous.** Bash treats `<<'EOF'`, `<<"EOF"`, `<<\EOF` and partly quoted delimiters (`<<E'O'F`) the same way: no expansion in the body. `<<-` also strips leading tabs, so the bytes Bash runs differ from the source text. The criterion and the falsifiability line ("walker reports literal stdin of `true` followed by a newline for both") check only one form. State which delimiter forms are in scope and whether `<<-` is in scope or must stay OPAQUE. The invariant says to classify "the literal bytes Bash is proven to execute", which tab-stripping puts at risk.
- [ ] **The scope covers several deliverables, not one fix.** It includes:
- [ ] T5 Judgment — Decision needed: should the "script cannot read its own stdin" proof stay as a hard-coded allowlist in target-agnostic gate code (src/nl_shell/gate/__init__.py:249-280)? It allows only `:`/`true`/`false`, chains of `env -i … true`, and a single literal `export`. Both special cases match the acceptance fixtures (the 128×`env -i` budget case and `export SUDO_PROMPT`/`PATH`). It also assumes Ubuntu's `/usr/bin/true` ignores stdin. Why it matters: the result is safe (fails closed), but it encodes target facts outside the target row and lifts the floor for very little beyond the tests. Accept it as is, or move the "stdin-inert" property into commands.toml data.
- [ ] external dependency: ipv4-loopback-listener — the sandbox denies socket creation for the reader fixture, blocking a complete T3 result on both the effective base and the patched tree

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — The two guards that make the `env` allowance "standalone" are each untested: `len(layer.invocations) == 1` at `src/nl_shell/gate/__init__.py:269` and `argv == command.split()` at `src/nl_shell/gate/__init__.py:273`. Removing either one alone leaves all 94 bundle tests green, because the other guard still covers it. Removing both leaves all 284 tests green across `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py` and `test_policy_gate.py`. With both removed, `L <<< 'export PATH=/tmp; env -i true'` is classified `session-altering` with no unreadable-code reason. In that case `/tmp/env` is an arbitrary program that shares Bash's fd 0 and can read the rest of the script stream, which is the exact hole the code comment at `:270-271` says it closes. This is the same weakness last round's carry-forward raised for the identifier and `env` branches, now on the next guard down. Suggested fix: add `f"{LAUNCHER} <<< 'export PATH=/tmp; env -i true'"` and `f"{LAUNCHER} <<< 'true; env -i true'"` to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:396-418`). Also add one case that only the `command.split()` guard catches, such as `env -i true # x` or `case x in x) env -i true;; esac`. Then dropping either guard turns at least one test red.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
