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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (27 of 165 failed), green with it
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

**Task under review (#292 / issue #284):** the policy gate treats a literal script fed on stdin to the reviewed clean launcher `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc` (`<<< 'true'`, `<<'EOF'`, `<<"EOF"`) as unreadable code. It should classify the proven bytes like direct `true` (`mutating`, `not allowlisted`). Any uncertain stream keeps the unreadable-code floor, and the stdin assessment must share #291's walker and command budgets.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief is falsifiable: it gives the exact classifier inputs, the expected verdicts for both origins, the negative and budget cases, and the #291 ordering. Its prior-art check lists the merged PRs #282 and #290 and the closed PR #227 by path. #291 is present in the base: `literal_command` is at `targets/ubuntu-26.04/commands.toml:405`. |
| C2 Reproduction (red pre-fix) | PASS | Re-run independently in `$PDCA_TARGET`. I stashed only `src/` and `targets/` and kept the tests. 27 of 165 failed. All 6 `test_literal_true` cases (3 feed forms × 2 origins) failed by themselves, so the red does not depend on the #291 transition-guard edit. |
| C3 Change | PASS | The production change has three parts. `_literal_stdin` accepts only fd-0 literal here-strings and fully quoted here-docs, and the last feed must be the effective stdin (`src/nl_shell/gate/rules.py:308`). `preserves_script_stdin` checks the stream (`rules.py:324`). The stdin script goes through #291's nested `_assess` with shared budgets (`rules.py:623`, `:765-770`; `src/nl_shell/gate/__init__.py:198-201`). Target data is in `commands.toml:407`, and the spec, threat model and vectors are updated in the same patch, as the brief's scope asks. |
| C4 Verification (red→green) | PASS | I re-ran it in `$PDCA_TARGET` with the harness venv (bashwalker 0.2.1 as pinned at `pyproject.toml:20`). Green: 165 passed in the bundle files and 355 passed with `tests/test_policy_gate.py` added. Red: 27 failed with the production hunks reverted. This matches `gate-logs/C4-verify.log` ("red without the fix (27 of 165 failed), green with it"). |
| C5 Causal adequacy | PASS | The fix removes the cause: it assesses the proven stdin bytes in place of the feed-kind shortcut, so the symptom-guard smell-test does not fire. The `r.display.startswith(("<<'", '<<"'))` check (`rules.py:319`) works around the pinned walker reporting literal bytes for unquoted delimiters. It fails closed, and it is pinned by the `<<EOF\ntrue\nEOF` case (removing it turns 2 tests red). Probes on the classifier also fail closed: no `env -i`, extra `LC_ALL`, `>out`, `2>/dev/null`, `exec`/`nohup`, a prefix assignment, `$'…'`, `<<'E'OF` and `<<'EOF'x` all keep the unreadable-code reason. `cat \| L <<< 'true'` is classified `mutating`, which is correct because the here-string overrides the pipe for fd 0. |
| T1 Structure | PASS | Shared code applies the rules (`rules.py:308-347`). The Ubuntu-specific allowances and absolute paths are target data (`commands.toml:407-415`), and the loader rejects any non-reviewed executable path (`rules.py` `_rule`, `literal stdin executable needs an exact reviewed system path`). This is the split the iteration-4 sign-off asked for. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows the security-relevant paths touched and `.oss-scanner/threat_model.md` updated. Its new paragraph covers fd-0 sharing, locale changes and the default-PATH caveat, and it matches the spec §4.1 text. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 2288 passed, 2 skipped. My own run of the 3 targeted files (bundle test, #291 test, vector conformance): 355 passed. |
| T4 Contribution | N/A | The `T4-contribution` row is `deferred`: `pr-description.md` has not been drafted yet, and the publish-time gate re-runs this audit. The separate `host-docs` T4 row passes (`gate-logs/host-docs.log`: immutability OK, 0 broken links, 30 ADRs with 0 problems). |
| T5 Judgment | PASS | I mutation-tested the stream-proof guards: removing the count match, the argv match, the standalone-chain check or the display check each turns tests red. Two guards survive removal: `layer.untrusted` (`rules.py:327`) and `r.descriptor not in (None, "0")` (`rules.py:313`). Both are redundant under the pinned walker. For example, `L <<< 'true' 3<<< 'x'` is already a syntax error with a descriptor rejection, and the last-feed check covers the rest. This is an advisory note, not a defect to iterate on. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the narrow certified grammar is the stdin support #292 should ship. That grammar is the no-argument builtins `:`/`true`/`false`, `export` of PATH/SUDO_ASKPASS/SUDO_PROMPT, and only a standalone `/usr/bin/env -i … /usr/bin/true` chain. It matters because, after the iteration-5 PATH decision, the brief's literal command-budget fixture (`env -i ×128 true`) is now opaque on stdin (`tests/test_gate_bash_stdin.py:584-593`), and the budget pair was re-pinned with absolute paths (`:565-570`). Everything else, including `export PATH=/tmp; true` (`session-altering`, parity with direct), keeps the conservative floor. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — #292 gate-classify-literal-bash-stdin

How I checked this: I installed the `bashwalker==0.2.1` / tree-sitter pins into a scratch venv in my cwd. I ran the bundle tests on the patched `$PDCA_TARGET` (165 passed) and then sent about 90 hostile inputs through the public `gate.classify`. I also ran 15 single-guard mutants against a scratch copy, using `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py`, `test_policy_gate.py` and `test_gate_commands.py`.

- NEEDS-HUMAN [impl] — The new loader validation for `literal_stdin` has no tests (`src/nl_shell/gate/rules.py:170-185`). I replaced the "exact reviewed system path" check at `rules.py:184-185` with `if False:` and all 961 tests across the four gate test files still passed. The same applies to the field-set, mode/grammar and declarations checks in that block. Nothing exercises them. This load-time check is the only thing that enforces round 5's "every executable has a reviewed absolute path" guarantee for the target row. Concrete failing case: change `targets/ubuntu-26.04/commands.toml:414-415` to `wrapper = ["env", "-i"]` / `leaf = "true"`. The loader accepts it without complaint, which reopens the default-PATH hole that round 5 closed. The behavioural test `test_default_path_does_not_certify_an_env_chain` only covers the row as shipped, not the loader rule. Suggested fix: follow the tamper pattern at `tests/test_gate_commands.py:835-853`. Rewrite the row to a bare `leaf`/`wrapper[0]` (and to a missing or extra field) and assert that `classify("true")` gives `privileged`, `rejected=True`, `could not class`.
- Not a refutation; just a note. Some other mutants survived, but they look equivalent or harmless on the inputs I tried:
  - removing `layer.untrusted` at `rules.py:329` (Rule 1 already raises opaque for untrusted features);
  - removing `len(argv) == 1` at `:335` (`true x` / `: x` with literal args don't read fd 0);
  - removing `len(argv) > 1` at `:338` (a bare `export` only prints);
  - removing the final-feed equality at `:321` (I couldn't build an all-literal fd-0 feed sequence where it differs);
  - removing the descriptor guard at `:313`. This would certify `2<<< 'x' <<< 'true'`, where fd 2 becomes a read-only here-string and none of the allowed statements can use it.

  These guards are defensive, but no test pins them. I'm not flagging them because I found no input that exploits their absence.
- Tried to refute the stream proof in `preserves_script_stdin` (`rules.py:324-348`) and `_literal_stdin` (`:308-321`), and could not. All of these keep the unreadable-code floor:
  - comments, `&`, `|`, `&&`, `!`, `time`, braces and subshells, `case`, `for`, functions;
  - backslash-newline, `\r`, ANSI-C `$'…'`, quoted/escaped/brace/tilde/glob `export` values, `PATH+=`, `export -n`, `export =x`, `export PATH=a;b`;
  - a trailing `;` after the standalone env chain;
  - `/usr/bin/env -i /usr/bin/true` after any other statement;
  - expanding-then-literal feed order (`<<< "$x" <<< 'true'` in both orders);
  - a heredoc delimiter line with surrounding whitespace, an unterminated heredoc, two heredocs on one line, `<<'E'OF`, `<<"E"OF`, `<<'EOF'""`, `<<"E$x"`;
  - `0<&0`, `0<>`, `>/dev/null`, `2>/dev/null`, `2>&1` alongside the feed;
  - `exec`, `command`, `nohup`, `nice`, `time` or a prefix assignment in front of the launcher.

  Hard rejections survive: `export SUDO_ASKPASS=/tmp/x` (nested), `0<&3`, and `sudo` + feed. Things the gate now allows correctly match Bash: `echo x | L <<< 'true'` (the here-string wins), `<<'EOF' <<< 'true'` with `read x` in the heredoc (the last feed wins), `coproc L <<< 'true'` (typed `mutating`; proposal stays rejected), and `<< 'EOF'` with a space (it is fully quoted, so the brief allows it).
- Evidence check (`gate-logs/C4-verify.log`): the red→green result holds up. I re-ran the green leg locally (165/165). The red leg fails 27 tests, all on the production path through public `gate.classify` with `target_id="ubuntu-26.04"`. Those failures include the new file's three positive-feed `test_literal_true` cases for both origins, independent of #291's sibling-test edit. I found no tautology or mocked-away defect. I could not check the brief's "record the effective prerequisite SHA" requirement, because `build-notes.md` is withheld from this lens.
- Housekeeping disclosure: my `pip install -e` of the target left an ignored `src/nl_shell.egg-info/` under `$PDCA_TARGET`. It shows as `!!` in `git status --ignored` and contains no source changes. I did not remove it, per the harness cleanup rule.

Bottom line: I found no input that breaks the fix. The one actionable finding is the untested loader guard (the [impl] item above).

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): gate-classify-literal-bash-stdin (#292)

**Attacker-reachable inputs this diff touches:** the command text given to `nl_shell.gate.classify`. With `proposal` origin this is model output (threat model, "Where untrusted input enters", item 5). The relevant parts are the outer redirect list of the clean Bash launcher and the bytes of its literal here-string or here-document. The patch now assesses those bytes as the nested script. The new `literal_stdin` row in `targets/ubuntu-26.04/commands.toml:407` is reviewed target data, which is trusted, so it is not an attacker input.

The property at risk is "a privileged or destructive step is classed lower" (High): this patch is the first to lower a verdict from `destructive` with `runs code the gate cannot read` to an ordinary class, for stdin scripts. I tried to find a stdin script, or a redirect arrangement, that gets a verdict below what direct execution of the same script would get. I ran about 40 crafted strings through the patched public classifier (the harness venv, `bashwalker==0.2.1`, typed and proposal origins). I found nothing to report.

## What I checked

- **Feed selection, `src/nl_shell/gate/rules.py:308` (`_literal_stdin`).**
  - Partly quoted and expanding delimiters stay opaque or are rejected as unparseable proposals: `<<'EO'F`, `<<"$x"`, `<<EOF`, `<<-'EOF'` and a space after `<<`.
  - Any redirect that is not on fd 0 returns `None`, so the script stays opaque: `2>&1`, `> /tmp/x` and `3<<<`.
  - Redirect order follows bash. `<<< 'true' <<'EOF'⏎export SUDO_PROMPT=x⏎EOF` rejects. `<<'EOF' <<< 'true'` with the same body is `mutating` and not rejected, which is correct because bash never reads the overridden body.
  - The launcher conditions hold: a prefix assignment, `time`, `timeout`, `nice`, `exec`, `command`, an extra `LC_ALL=C` in the `env` prefix, and `sudo -u nobody` all keep the opaque floor, and `sudo` also rejects.
- **Whole-script proof, `rules.py:324-348` (`preserves_script_stdin`).**
  - Comparing the source to the argv rejects any statement containing quoting, expansion or control syntax: `export PATH=$(…)`, `` `id` ``, `~`, `a*`, `${x:=y}`, `a{b,c}`, `"a"`, `$HOME`, `export PATH` with no `=`, `export BASH_ENV=x` (which also rejects a proposal) and `true && …`.
  - Splitting on `;` or newline only ever produces a count mismatch, which is opaque. It never certifies a statement.
  - `export PATH=a#b` is certified, which is correct: in bash a `#` inside a word does not start a comment.
  - The `/usr/bin/env -i … /usr/bin/true` chain is certified only as the whole script, and only with absolute paths (`rules.py:346`). This closes the bare-name PATH-lookup gap from iteration 5. The `__init__.py:198` hook only calls `raise_to`, so it can never lower a verdict.
- **Launcher gating, `rules.py:623` and `:770`.** The old `-c` path still requires terminal stdin and no redirects. The stdin path requires the argv to match `--norc` exactly, so `-c 'true' <<< 'true'` and `-s arg <<< 'true'` stay opaque. Elevation is still excluded (`not elevated`), and the `sudo` feed rejection still applies.
- **Shared bounds.** The nested assessment uses the same `walk_budget` and `command_budget`. The mixed `-c` and stdin pairs reach decision C, as the tests show.
- **Patch tests.** `tests/test_gate_bash_stdin.py` covers the attacker-relevant cases, not only the friendly path:
  - uncertain feeds and contexts;
  - input readers, locale exports, control constructs, comments, bare-name and non-absolute `env` chains, and chains that are not standalone;
  - independent rejections inside an uncertain script;
  - descriptor rejection;
  - elevated feeds;
  - origin-specific parse verdicts for untrusted delimiters;
  - shared budgets.

  C4 shows the new test red without the production change (27 of 165 fail) and green with it. T3 passes.

## Findings

No finding. The inputs above reach `rules.classify` → `literal_command` → the nested `_assess` with `stdin_policy`. I checked feed selection, redirect order, launcher context, elevation, statement certification, executable resolution and shared budgets. No crafted input got a lower class or lost a rejection compared with direct execution of the same script. Nothing in this diff worsens the known gaps listed in the threat model.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Decide whether the narrow certified grammar is the stdin support #292 should ship. That grammar is the no-argument builtins `:`/`true`/`false`, `export` of PATH/SUDO_ASKPASS/SUDO_PROMPT, and only a standalone `/usr/bin/env -i … /usr/bin/true` chain. It matters because, after the iteration-5 PATH decision, the brief's literal command-budget fixture (`env -i ×128 true`) is now opaque on stdin (`tests/test_gate_bash_stdin.py:584-593`), and the budget pair was re-pinned with absolute paths (`:565-570`). Everything else, including `export PATH=/tmp; true` (`session-altering`, parity with direct), keeps the conservative floor.
- [x] The new loader validation for `literal_stdin` has no tests (`src/nl_shell/gate/rules.py:170-185`). I replaced the "exact reviewed system path" check at `rules.py:184-185` with `if False:` and all 961 tests across the four gate test files still passed. The same applies to the field-set, mode/grammar and declarations checks in that block. Nothing exercises them. This load-time check is the only thing that enforces round 5's "every executable has a reviewed absolute path" guarantee for the target row. Concrete failing case: change `targets/ubuntu-26.04/commands.toml:414-415` to `wrapper = ["env", "-i"]` / `leaf = "true"`. The loader accepts it without complaint, which reopens the default-PATH hole that round 5 closed. The behavioural test `test_default_path_does_not_certify_an_env_chain` only covers the row as shipped, not the loader rule. Suggested fix: follow the tamper pattern at `tests/test_gate_commands.py:835-853`. Rewrite the row to a bare `leaf`/`wrapper[0]` (and to a missing or extra field) and assert that `classify("true")` gives `privileged`, `rejected=True`, `could not class`.
- [x] external dependency: local-test-sockets — sandbox socket permissions block the full T3 transport tests for both the folded prerequisite and the patch. A full green suite requires a runner with local TCP and Unix sockets. The classifier success criterion and its C4 verification ran here.
- [x] **The tracker record is missing, so the problem statement could not be checked against the thread.** The sandbox has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. So I could not confirm that the brief's defect ("treats a script supplied … on stdin as unreadable code") matches Issue #284, or check for a maintainer constraint or a failed earlier attempt that the brief ignores. The code-side framing does hold up. `rules.py:267-268` reduces `inv.stdin.kind == "literal"` to the bare token `"feed"` and drops the bytes. A `mode="shell"` row with no readable script falls through to `code()`/`default()` and gets `OPAQUE = "runs code the gate cannot read"` (`rules.py:16`, `:375`, `:380`). Someone needs to confirm the thread before sign-off.
- [x] **The prerequisite has not landed, but the plan treats its output as an existing base.** `dependency-state.json` lists `"291": {"exists": true, "state": "PLANNED"}`. The brief still says "Use the folded base for Do and C4". It cites "`child-1` supplies bounded immediate Bash assessment on the folded base". It also requires "Update the first child's here-string expectation" in a test file that does not exist yet: `tests/test_gate_bash*` matches nothing in the target. `Repo + branch target: getwyrd/nl-shell @ main` is also not the base Do will actually work from. If 291 is revised or dropped, the red leg, the "command-string child's test preserves that verdict" falsifiability line and the T3 two-file run have nothing to stand on. Either make the target the 291 branch explicitly (`Stacks on`) or hold this bundle until 291 is merged.
- [x] **`bashwalker-work-count` does not resolve.** `External dependencies: tree-sitter-bash, bashwalker-work-count`, but `pyproject.toml:20` pins `bashwalker==0.2.1` and has no such package or extra. The only work budget in the target is the gate's own `_Assessment.remaining = 32768` / `spend()` (`rules.py:295-307`). The brief also puts "standalone dependency changes" out of scope. So either the budget-exhaustion fixtures depend on a walker capability that nothing in this bundle or in 291 is declared to supply, or the name is a phantom. Say which one, and which bashwalker version exposes the walker work count, or drop the entry.
- [x] **Parts of the success criterion are open-ended and cannot be falsified as written.** "Retain decision B whenever the effective script stream cannot be established, including when it could be consumed, replaced or modified" and "uncertainty about code that may run before Bash returns" do not list any cases. A reviewer cannot tell when coverage is complete. Name the concrete inputs that must stay `destructive`/OPAQUE, for example:
- [x] **"An equivalent quoted literal here-document" is ambiguous.** Bash treats `<<'EOF'`, `<<"EOF"`, `<<\EOF` and partly quoted delimiters (`<<E'O'F`) the same way: no expansion in the body. `<<-` also strips leading tabs, so the bytes Bash runs differ from the source text. The criterion and the falsifiability line ("walker reports literal stdin of `true` followed by a newline for both") check only one form. State which delimiter forms are in scope and whether `<<-` is in scope or must stay OPAQUE. The invariant says to classify "the literal bytes Bash is proven to execute", which tab-stripping puts at risk.
- [x] **The scope covers several deliverables, not one fix.** It includes:
- [x] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Decision needed: should the "script cannot read its own stdin" proof stay as a hard-coded allowlist in target-agnostic gate code (src/nl_shell/gate/__init__.py:249-280)? It allows only `:`/`true`/`false`, chains of `env -i … true`, and a single literal `export`. Both special cases match the acceptance fixtures (the 128×`env -i` budget case and `export SUDO_PROMPT`/`PATH`). It also assumes Ubuntu's `/usr/bin/true` ignores stdin. Why it matters: the result is safe (fails closed), but it encodes target facts outside the target row and lifts the floor for very little beyond the tests. Accept it as is, or move the "stdin-inert" property into commands.toml data.
- [x] external dependency: ipv4-loopback-listener — the sandbox denies socket creation for the reader fixture, blocking a complete T3 result on both the effective base and the patched tree

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Add Ubuntu literal Bash stdin loader regression tests for unapproved wrapper and final executable paths and malformed rule fields. Verify the classifier fails closed.
