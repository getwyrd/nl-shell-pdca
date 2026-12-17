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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (26 of 97 failed), green with it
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

Task under review: #292 / #284 — make the Ubuntu 26.04 policy gate classify a script given on stdin to the reviewed clean Bash launcher (literal `<<<` here-string, or `<<` here-doc with a fully single- or double-quoted delimiter) by its literal bytes, as #291 already does for `-c`. Before this change, that script was always classed `destructive` / "runs code the gate cannot read".

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable criterion (all three positive feed forms equal direct `true` for both origins) plus a full list of acceptance cases. #291 is in the effective base: the `literal_command` row at targets/ubuntu-26.04/commands.toml:405 and tests/test_gate_bash_command_string.py are present at base 6f221521. So the ordering hold does not apply. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself. With `git stash` in $PDCA_TARGET (production, spec and vector hunks reverted; new test kept), tests/test_gate_bash_stdin.py fails 26 of 57. All six `test_literal_true` cases fail with `('not allowlisted', 'runs code the gate cannot read')`, so the red does not depend on #291's guard edit. This matches gate-logs/C4-verify.log ("26 of 97 failed"). |
| C3 Change | PASS | Scope matches the brief. The changes are: `_literal_stdin` (src/nl_shell/gate/rules.py:298), `literal_script` covering both sources (rules.py:588), the stdin reader guard (src/nl_shell/gate/__init__.py:199,249), the `literal_stdin` row (commands.toml:406), six vectors, spec §4.1, the threat model, and only #291's bare here-string guard line in tests/test_gate_bash_command_string.py. |
| C4 Verification (red→green) | PASS | I re-ran this independently with the harness venv (bashwalker 0.2.1 + tree-sitter). Pre-fix: 26 failed. Post-fix: test_gate_bash_stdin + test_gate_bash_command_string + test_policy_gate (vector table) gave 287 passed. This agrees with gate-logs/C4-verify.log (97 passed green, 26 failed red). |
| C5 Causal adequacy | PASS | The fix targets the cause: the literal stdin fact was reduced to "feed" (base rules.py:271-282). The patch now carries the walker-proven bytes into the full nested assessment. It adds no capability probe or symptom guard; `_preserves_script_stdin` only narrows when the floor may be lifted. My probes confirm the floor is kept for `cat`/`head`/`read` bodies, `2>/dev/null`, `$'…'`, nested launchers, `exec`, `<&0` and prefix assignments. `<<'EOF' <<< 'true'` correctly takes the last feed. |
| T1 Structure | N/A | No structure gate is configured. By reading: the new helpers sit next to their #291 counterparts, and the `assess_text` signature change is applied consistently at rules.py:338 and :725. |
| T2 Shape | PASS | gate-logs/T2-threat-model.log: the security-relevant paths changed and .oss-scanner/threat_model.md was updated in the same patch. Spec v1 §4.1 was updated too. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: full suite 2220 passed, 2 skipped. My own run of the three gate test files on the patched tree is also green. |
| T4 Contribution | N/A | The T4-contribution row is `deferred`: pr-description.md has not been drafted yet, and the substantive audit re-runs at publish. The host-docs row passed: docs immutability OK, 0 broken links, 30 ADRs with 0 problems (gate-logs/host-docs.log). |
| T5 Judgment | NEEDS-HUMAN | Decision needed: should the "script cannot read its own stdin" proof stay as a hard-coded allowlist in target-agnostic gate code (src/nl_shell/gate/__init__.py:249-280)? It allows only `:`/`true`/`false`, chains of `env -i … true`, and a single literal `export`. Both special cases match the acceptance fixtures (the 128×`env -i` budget case and `export SUDO_PROMPT`/`PATH`). It also assumes Ubuntu's `/usr/bin/true` ignores stdin. Why it matters: the result is safe (fails closed), but it encodes target facts outside the target row and lifts the floor for very little beyond the tests. Accept it as is, or move the "stdin-inert" property into commands.toml data. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision needed: is this narrow capability what #284 needs? With the patch, any stdin script that runs a real command (e.g. `<<< 'rm -rf /'`, `<<< 'ls'`) still gets the unreadable-code floor next to its real reasons. Only trivial bodies (`true`, `:; true`, `while :; do :; done`, a lone `export`) are classed like the direct command. Confirm that a conservative first step is the intended scope rather than a feature that seldom fires. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #292 (gate-classify-literal-bash-stdin)

I did not take the evidence on trust. I re-ran the patched public classifier at `$PDCA_TARGET`, using the harness `.venv` with bashwalker 0.2.1 and `target/src` on `sys.path`, against about 90 hostile inputs for both origins. I also mutation-tested sandbox copies of the guard. **I could not refute the fix.** Everything below is advisory, and the defects are small.

## Evidence attack: the red→green proof holds
- `gate-logs/C4-verify.log`: the red leg reverts only the production hunks. 26/97 tests fail, and every positive and parity case fails with `cls: 'destructive' != 'mutating'`, which is the brief's falsifiability claim. The tests call the public `nl_shell.gate.classify` (`tests/test_gate_bash_stdin.py:359-360`), not a copy of production. The red does not depend on the #291 transition-guard edit, because none of the 26 failures is in `test_gate_bash_command_string.py`.
- The negative cases, `test_unproven_stream_is_opaque` and the unsupported here-docs, also pass on the pre-fix base, so they don't prove red. Mutation shows they are not vacuous after the fix: making `_preserves_script_stdin` (`src/nl_shell/gate/__init__.py:249`) return `True` turns 4 tests red (`read x; true` at `tests/test_gate_bash_stdin.py:113` and `sudo -S true` at `:96`), and in that state `<<< 'cat'` classifies as plain `mutating`. The guard is genuinely exercised.

## Fix attack: inputs tried, none breaks it
- **Redirect order and feed proof** (`src/nl_shell/gate/rules.py:298-317`): all of these choose the last fd-0 feed the way Bash does: `<<< 'cat' <<'EOF'…true`, `<<'EOF' <<< 'true'…cat`, `0<<< 'cat' <<< 'true'` and `<<< 'true' 0<<< 'cat'`. All of these stay opaque or are rejected: `0<&0`, `<&-`, `2>&1`, `> out`, `3<<< x`, `{ L; } <<< cat`, `x=1 L <<<`, `time L`, `nohup L` and two here-docs on one line.
- **Here-string bytes**: `<<< ~/evil`, `<<< *`, `<<< $'true'`, `<<< 'true'$'\n''cat'` and `<<< 'true\'` are all non-literal or flagged, so they stay opaque. `<<'EOF'` with no terminator, `<<''` and `<<""` keep the parse finding and stay opaque.
- **Script reading or rewiring its own stream** (`__init__.py:249-280`): all of these keep the floor: `cat`, `head -c 5`, `read`, `exec cat`, `: $(<&0)`, `for x in $(<&0)`, `case $(<&0)`, `[[ $(cat) ]]`, `(( $(cat) ))`, `PATH=/tmp/evil env -i true`, `X=1 true`, `export X=$(cat)`, `export -f x`, `export A=1; true`, `export SHELLOPTS=x`, `export BASH_ENV=…`, `trap`, function definitions and process substitutions.
- **Elevation**: `sudo L <<< 'true'` and `sudo L <<< "$x"` keep `privileged` and `rejected=True`, with `forbidden stdin feed` and the unreadable-code reason.

## Findings
- NEEDS-HUMAN [impl] — The tests only partly cover the reader allowlist in `_preserves_script_stdin`. With the identifier check at `src/nl_shell/gate/__init__.py:265` and the `env -i … true` shape check at `:276` both turned off together, the 57 stdin tests still pass. Only the `read x; true` and `sudo -S true` cases (4 tests) fail, because `read` and `sudo` fall outside both branches. No test pins either branch individually. For example, `L <<< 'env -i cat'`, `L <<< 'env true'` and `L <<< 'export -f x'` should each keep `runs code the gate cannot read`, but none is asserted. Suggested fix: add these three to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:113` area) so that weakening either branch goes red.
- `tests/test_gate_bash_stdin.py:116` (`exec <file; L <<< 'true'`) is an over-conservative expectation, not a safety bug. In Bash the here-string replaces fd 0 for the launcher whatever the earlier `exec` did, so the stream is in fact proven. The test fixes the opaque floor as required behaviour, and a future precision fix would have to change it. The brief's acceptance list doesn't include this case. Note only; no action needed.
- The new allowlist comment at `src/nl_shell/gate/__init__.py:273-274` says "With default lookup in a clean shell, env -i only clears the environment". In the clean shell the default `PATH` is `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin` (checked on this host), so `env` resolves through `/usr/local/*` before `/usr/bin`. A planted `/usr/local/bin/env` would need root, and #291's `-c` path makes the same assumption. Note only; not a defect introduced by this diff.
- The claims in `check-gates.json` hold up. C4 is a real red→green against the production path, and T3 (`gate-logs/T3-suite.log`: 2220 passed) also runs the new vectors at `targets/ubuntu-26.04/gate-vectors.toml:291-328`. I found no claim that the reviewer rationalized.

Attempted to refute: the C4 red independence, the redirect-order proof, the here-string and here-doc byte fidelity, stdin-reader escapes, elevation and rejection parity, and the shared budgets (the tests cover these and they passed in C4 and T3). I could not refute any of them. The one actionable item is the test-coverage gap above.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: gate-classify-literal-bash-stdin (#292)

**Attacker-reachable inputs this diff touches:** the command text passed to `nl_shell.gate.classify`. With proposal origin it is model output (threat model, untrusted item 5); with typed origin it is trusted text that still goes through the gate. The new code reads it at `src/nl_shell/gate/rules.py:298-317` (`_literal_stdin`), `src/nl_shell/gate/rules.py:588-605` (`literal_script`), `src/nl_shell/gate/rules.py:720-740` (`classify` launcher eligibility) and `src/nl_shell/gate/__init__.py:199-200,249-280` (`_preserves_script_stdin`). It also adds the `literal_stdin` row at `targets/ubuntu-26.04/commands.toml:406`.

**Verdict: no finding.** Scale: the threat model's "How we rate severity". On purpose, the patch lowers the reviewed launcher fed by a literal here-string or quoted here-doc from `destructive` (opaque) to the class of its script. So the main risk is "a privileged or destructive step is classed lower" (High) or "destructive classed as merely mutating" (Medium). I looked for any input that gets the lower class while Bash would run something stronger. I didn't find one.

## What I checked

I ran each probe through the patched `gate.classify` (`target_id="ubuntu-26.04"`, both origins). I used the harness venv, which has the pinned bashwalker, with the patched tree on `sys.path`. The probe scripts are in this sandbox under `probe/`.

- **Bytes the gate reads vs bytes Bash runs.**
  - `<<"E\"F"`, `<<"$x"`, `<<''`, a delimiter line with leading or trailing space, an unterminated here-doc and backslash-newline in the body: the walker flags them untrusted, so they stay `destructive`/opaque, and proposals are rejected.
  - `<<< $'true\nrm -rf ~'` is not treated as literal, so it stays opaque.
  - `<<'EOF'\n$(rm -rf ~)\nEOF` and the backtick form under `<<"EOF"`: the script is assessed and comes out `privileged` with an unreadable command word, and proposals are rejected.
  - A command after the here-doc terminator (`…<<'EOF'\ntrue\nEOF\nrm -rf ~`) is classed at the outer level as `destructive` ("recursive removal").
- **Order of redirects and the final stream** (`rules.py:298-317`, `:731`).
  - `<<< 'true' <<'EOF'\nrm -rf ~\nEOF` correctly assesses the last feed (`destructive`).
  - Stdin is rejected or kept opaque when a redirect names a descriptor other than 0, is not a here-feed, or is unquoted `<<`/`<<-`. Probes: `2>&1`, `1>&0`, `>out`, `0<&-`, `0<&0`, `<>`, `<file`, `0<&3`.
  - `<<< "$(rm -rf ~)" <<< 'true'` keeps the substitution's own `destructive` class.
- **Context of the enclosing command.** Here-strings take priority over an outer `{ …; } <file`, `cat | { …; }`, `while … done < f` and `&`, and the gate gets each of those right (the stream Bash reads really is the literal). `exec <file;` before the launcher, `in_function`, `time`, and an elevated `sudo` outer command all keep the conservative path. `sudo … <<< 'true'` still gives `forbidden stdin feed` and is rejected.
- **A script that reads its own stream** (`__init__.py:249-280`). The allowlist only accepts `:`, `true`, `false`, `env -i …true` chains and a single static `export`. Everything else is opaque: `read`, `exec`, `command true`, `enable -n`, `trap`, `env -i /usr/bin/true`, a nested launcher, `export BASH_ENV=x`, assignments, redirects and process substitution. Inside the script, stdin is forced from `terminal` to `unknown` (`rules.py:728-729`), so a nested `-c` launcher can't qualify either.
- **Resource use.** I nested quoted here-docs 1 to 120 deep. From depth 2 onward the result is opaque (the inner layer has redirects). Depth 60 (4.4 KiB) runs in 46 ms. At depth 120 the 8 KiB limit gives decision C. Shared budgets apply (the test covers 679 `:` commands and 128 `env -i` prefixes). Recursion errors would fail closed at `__init__.py:143-146`.
- **Hidden characters and NUL.** The nested `_assess` runs `render.has_hidden` on the script text, and `_literal_stdin` refuses NUL (`rules.py:301`).
- **Test coverage.** `tests/test_gate_bash_stdin.py` runs every case under the proposal origin. That covers rejection parity, the elevated feed, an opaque inner `sudo -S`, eleven unproven-stream forms and the walker's refusals for unsupported here-doc forms. The attacker-reachable cases are covered, not just the friendly path.
- **Threat model.** The T2 gate passed. The text added at `.oss-scanner/threat_model.md:239,245-248` matches what the code does.

## Non-blocking observations (no action needed)

- A child-shell `export X=1` fed on stdin is classed `session-altering`, the same as a direct `export`. That over-classifies, since a child shell cannot change the session, but it is fail-safe and the brief asks for parity with direct assessment.
- A possible extra regression vector, at the builder's discretion: a body followed by an outer command after the terminator (`<<'EOF'\ntrue\nEOF\nrm -rf ~` must stay `destructive`). The gate handles it correctly today.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Decision needed: should the "script cannot read its own stdin" proof stay as a hard-coded allowlist in target-agnostic gate code (src/nl_shell/gate/__init__.py:249-280)? It allows only `:`/`true`/`false`, chains of `env -i … true`, and a single literal `export`. Both special cases match the acceptance fixtures (the 128×`env -i` budget case and `export SUDO_PROMPT`/`PATH`). It also assumes Ubuntu's `/usr/bin/true` ignores stdin. Why it matters: the result is safe (fails closed), but it encodes target facts outside the target row and lifts the floor for very little beyond the tests. Accept it as is, or move the "stdin-inert" property into commands.toml data.
- [ ] Validation — fitness-to-purpose — Decision needed: is this narrow capability what #284 needs? With the patch, any stdin script that runs a real command (e.g. `<<< 'rm -rf /'`, `<<< 'ls'`) still gets the unreadable-code floor next to its real reasons. Only trivial bodies (`true`, `:; true`, `while :; do :; done`, a lone `export`) are classed like the direct command. Confirm that a conservative first step is the intended scope rather than a feature that seldom fires.
- [ ] The tests only partly cover the reader allowlist in `_preserves_script_stdin`. With the identifier check at `src/nl_shell/gate/__init__.py:265` and the `env -i … true` shape check at `:276` both turned off together, the 57 stdin tests still pass. Only the `read x; true` and `sudo -S true` cases (4 tests) fail, because `read` and `sudo` fall outside both branches. No test pins either branch individually. For example, `L <<< 'env -i cat'`, `L <<< 'env true'` and `L <<< 'export -f x'` should each keep `runs code the gate cannot read`, but none is asserted. Suggested fix: add these three to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:113` area) so that weakening either branch goes red.
- [ ] external dependency: ipv4-loopback-listener — the sandbox denies socket creation for the reader fixture, blocking a complete T3 result on both the effective base and the patched tree
- [ ] **The tracker record is missing, so the problem statement could not be checked against the thread.** The sandbox has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. So I could not confirm that the brief's defect ("treats a script supplied … on stdin as unreadable code") matches Issue #284, or check for a maintainer constraint or a failed earlier attempt that the brief ignores. The code-side framing does hold up. `rules.py:267-268` reduces `inv.stdin.kind == "literal"` to the bare token `"feed"` and drops the bytes. A `mode="shell"` row with no readable script falls through to `code()`/`default()` and gets `OPAQUE = "runs code the gate cannot read"` (`rules.py:16`, `:375`, `:380`). Someone needs to confirm the thread before sign-off.
- [ ] **The prerequisite has not landed, but the plan treats its output as an existing base.** `dependency-state.json` lists `"291": {"exists": true, "state": "PLANNED"}`. The brief still says "Use the folded base for Do and C4". It cites "`child-1` supplies bounded immediate Bash assessment on the folded base". It also requires "Update the first child's here-string expectation" in a test file that does not exist yet: `tests/test_gate_bash*` matches nothing in the target. `Repo + branch target: getwyrd/nl-shell @ main` is also not the base Do will actually work from. If 291 is revised or dropped, the red leg, the "command-string child's test preserves that verdict" falsifiability line and the T3 two-file run have nothing to stand on. Either make the target the 291 branch explicitly (`Stacks on`) or hold this bundle until 291 is merged.
- [ ] **`bashwalker-work-count` does not resolve.** `External dependencies: tree-sitter-bash, bashwalker-work-count`, but `pyproject.toml:20` pins `bashwalker==0.2.1` and has no such package or extra. The only work budget in the target is the gate's own `_Assessment.remaining = 32768` / `spend()` (`rules.py:295-307`). The brief also puts "standalone dependency changes" out of scope. So either the budget-exhaustion fixtures depend on a walker capability that nothing in this bundle or in 291 is declared to supply, or the name is a phantom. Say which one, and which bashwalker version exposes the walker work count, or drop the entry.
- [ ] **Parts of the success criterion are open-ended and cannot be falsified as written.** "Retain decision B whenever the effective script stream cannot be established, including when it could be consumed, replaced or modified" and "uncertainty about code that may run before Bash returns" do not list any cases. A reviewer cannot tell when coverage is complete. Name the concrete inputs that must stay `destructive`/OPAQUE, for example:
- [ ] **"An equivalent quoted literal here-document" is ambiguous.** Bash treats `<<'EOF'`, `<<"EOF"`, `<<\EOF` and partly quoted delimiters (`<<E'O'F`) the same way: no expansion in the body. `<<-` also strips leading tabs, so the bytes Bash runs differ from the source text. The criterion and the falsifiability line ("walker reports literal stdin of `true` followed by a newline for both") check only one form. State which delimiter forms are in scope and whether `<<-` is in scope or must stay OPAQUE. The invariant says to classify "the literal bytes Bash is proven to execute", which tab-stripping puts at risk.
- [ ] **The scope covers several deliverables, not one fix.** It includes:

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — The tests only partly cover the reader allowlist in `_preserves_script_stdin`. With the identifier check at `src/nl_shell/gate/__init__.py:265` and the `env -i … true` shape check at `:276` both turned off together, the 57 stdin tests still pass. Only the `read x; true` and `sudo -S true` cases (4 tests) fail, because `read` and `sudo` fall outside both branches. No test pins either branch individually. For example, `L <<< 'env -i cat'`, `L <<< 'env true'` and `L <<< 'export -f x'` should each keep `runs code the gate cannot read`, but none is asserted. Suggested fix: add these three to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:113` area) so that weakening either branch goes red.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
