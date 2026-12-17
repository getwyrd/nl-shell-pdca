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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (26 of 151 failed), green with it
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

**Task under review:** #292 / issue #284. The Ubuntu 26.04 policy gate should classify a literal Bash script fed to the reviewed clean launcher (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`) on stdin, through `<<<` or a fully quoted `<<` here-doc. Today it treats every such script as unreadable code. The change must keep the conservative floor whenever the stream is unproven and must share #291's `-c` budgets.

**How this was checked:** I installed the pinned `bashwalker==0.2.1` / `tree-sitter-bash==0.25.1` into a scratch venv. With that I re-ran the bundle tests, the red leg and `test_policy_gate.py` (341 passed), plus about 40 adversarial classifier probes and a 19-mutant sweep of the new guards, all at `$PDCA_TARGET`. The target is the base `6f22152` plus the patch. The target files were restored afterwards and checked byte-identical to the patch.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable success criterion: the three positive feeds match direct `true` (`mutating`/`not allowlisted`) for both origins. It enumerates the opaque, rejection-parity and shared-budget acceptance cases, and its scope excludes `\`/partly-quoted/`<<-` delimiters. No decision owed. |
| C2 Reproduction (red pre-fix) | PASS | I reproduced it myself: reverse-applying only the `src/` + `targets/` hunks gives `26 failed, 125 passed`, matching `gate-logs/C4-verify.log`. That includes all 6 `test_literal_true_matches_direct_policy` cases (both origins, all three feeds). The test's red is its own and does not depend on the #291 guard edit (`tests/test_gate_bash_command_string.py:95` only drops a now-supported case). |
| C3 Change | PASS | The change covers what the brief scoped. `_literal_stdin` (`src/nl_shell/gate/rules.py:298`) takes the last fd-0 here-feed and refuses any non-exempt redirect and any unquoted delimiter. `literal_stdin` row (`targets/ubuntu-26.04/commands.toml:406`). `_preserves_script_stdin` (`src/nl_shell/gate/__init__.py:248`). The patch also updates spec §4.1, the threat model and 5 vectors. #291's `literal_command` path is present on the base (`rules.py:111,165,599`), so the ordering prerequisite is met. |
| C4 Verification (red→green) | PASS | Re-run independently: green leg 151/151 with the patch, red leg 26/151 failing with production hunks reverted. This matches `gate-logs/C4-verify.log` exactly. External dependencies `bashwalker`/`tree-sitter-bash` were genuinely installed at the pinned versions, not shimmed. |
| C5 Causal adequacy | PASS | The fix removes the cause: stdin was reduced to a feed class, and now the walker-proven bytes are assessed through the same §1 stages, with an explicit stream-preservation proof. It adds no capability probe or guard (the symptom-guard smell test does not fire). Probes stayed conservative: `<<'E'OF`/`<<"E"OF`/`<<'EOF'x`, `0<&-`, `2>&0`, `3<&0`, `2</dev/tty`, `export POSIXLY_CORRECT=1`/`BASH_COMPAT=31`, `export -- x` all kept `runs code the gate cannot read`. `sudo … <<< 'true'` keeps `forbidden stdin feed`. |
| T1 Structure | PASS | No gate is configured. On reading the code: the `literal_command`→`literal_script` generalisation (`rules.py:589`) reuses the #291 entry. `from_stdin` threads through `_assess` (`__init__.py:177-189`), and the new row key is validated like `literal_command` (`rules.py:163-167`). There is no parallel code path. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: security paths touched and `.oss-scanner/threat_model.md` updated. The threat-model and spec §4.1 text matches the implemented proof (locale names, the `env -i … true` sole-command allowance, final-feed ordering). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: `2274 passed, 2 skipped` on the patched worktree. I also re-ran the bundle files plus `tests/test_policy_gate.py` locally: 341 passed. |
| T4 Contribution | N/A | Deferred by design: `T4-contribution` found `pr-description.md` not yet drafted, and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log`). The companion `host-docs` row passed (immutability OK, 0 broken links, 30 ADRs / 0 problems). Prior art is cited by path in the brief (PR #282, #290, #291; the closed #227 touched only workflows). The target is a single-commit copy, so I could not re-query merged history from here. |
| T5 Judgment | PASS | A mutation sweep killed every guard in `_preserves_script_stdin` (untrusted, functions, redirects, process substitutions, assignments, literal words, head allowlist, identifier regex, LANG/LANGUAGE, LC_*, `env -i` regex) and in `_literal_stdin` (delimiter quote check, `judge().exempt`, argv prefix, assignments). That closes the round-1/2 coverage gaps. Three mutants survive: `descriptor in (None,"0")` and `stdin.kind != "literal"` (`rules.py:299-303`), and `in_function`. They are defence-in-depth that other checks cover, and I found no input that distinguishes them. Advisory only. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to accept the policy choices this lets through, because each one weakens the conservative floor for a security gate. (a) Plain `export` of any non-locale name (e.g. `PATH`, `TEXTDOMAIN`, `HOME`) is treated as stream-preserving. (b) A sole `env -i … true` script is allowed even though the external `env` it runs, found through Bash's default PATH, inherits fd 0. (c) The 6 findings deferred for human judgment from earlier rounds (`deferred-findings.json`) still need clearing. Each is a reviewed allowance, not a proof; confirm it matches the policy-gate v1 / ADR-0029 intent. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue #292 (gate-classify-literal-bash-stdin)

**Verdict: not refuted.** I re-ran the proof and attacked both the evidence and the fix. I found no input that makes the patched classifier lower a verdict it should keep. The bullets below are the attempts and two minor notes. None needs a rebuild.

## Evidence

- **The red→green result is genuine and runs the real classifier.** `gate-logs/C4-verify.log` shows 26 of 151 tests red with the production hunks reverted and 151 green with them applied. The red set includes all six positive cases in `test_literal_true_matches_direct_policy` (`tests/test_gate_bash_stdin.py:372-381`), the redirect-order cases, the stream-preserving cases and both shared-budget pairs. Every test calls the public `gate.classify(..., target_id="ubuntu-26.04")` (`tests/test_gate_bash_stdin.py:364-365`). No test re-implements the logic or mocks it out. The positive assertions compare the launcher result against the direct `true` result and also pin the direct result to `("mutating", False, ("not allowlisted",))`, so a broken direct path cannot make them pass.
- **Mutation testing: each guard in the patch is pinned by at least one test.** I copied the target into scratch, removed one guard at a time, and ran `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py` and `test_policy_gate.py` (341 tests) each time.
  - These guards each turned 2 to 7 tests red when removed: the LANG/LANGUAGE exclusion and the `LC_` prefix check (`src/nl_shell/gate/__init__.py:129-130`); the `untrusted`, `functions`, `redirects`, `process_substitutions` and assignment-role checks (`:103-107`); the here-doc quote check (`src/nl_shell/gate/rules.py:190-194`); and the non-exempt-redirect rejection (`rules.py:185`).
  - Disabling the whole `from_stdin` check (`__init__.py:91`) turns 51 tests red.
  - Last round's carry-forward is closed. The cases it asked for are present (`tests/test_gate_bash_stdin.py:496-501`), and dropping either locale check goes red.

## Attacks on the fix

All of these were run against the patched target. Each kept at least `destructive` with `runs code the gate cannot read`, or was a harmless case that correctly passed.

- **Feed replaced after the here-string.** I tried `<<< 'true'` followed by each of `0>/dev/null`, `0>&1`, `0>&-`, `<&-`, `2<&0`, `>&-`, `0</dev/null`, `2>/dev/null 0<&2`, `1>/dev/null 0<&1` and `<<< 'x' 0<&0`. All stay opaque via `rules.py:185-187`. `<<< 'true' 0<<< 'export SUDO_PROMPT=x'` correctly assesses the last feed and rejects it. `&>/dev/null` and `2>&1 >&2` correctly pass as exempt output redirects.
- **Locale smuggling.** I tried `export "LC_ALL=C"`, `export "LC_ALL"=C`, `export L\C_ALL=C`, `export LC_ALL\=C`, bare `export LC_ALL`, and `LC_ALL=C` as the last of several operands. All stay opaque.
- **Variables that change how Bash reads or runs code.** `BASH_ENV`, `ENV`, `PS4`, `PROMPT_COMMAND`, `SHELLOPTS`, `BASHOPTS`, `POSIXLY_CORRECT`, `BASH_COMPAT` and `BASH_XTRACEFD` are all caught by the walker's untrusted findings (`__init__.py:103`). `IFS`, `TMOUT`, `GLOBIGNORE`, `TEXTDOMAIN*`, `LOCPATH`, `GCONV_PATH` and `BASH_LOADABLES_PATH` do pass. In my analysis none of them has an effect here: the shell is non-interactive, no external program runs, and the only commands allowed are the builtins `:`, `true`, `false` and `export`.
- **The `env -i … true` allowance** (`__init__.py:112`). I tried a second line (`env -i true\nid`), a trailing `;`, `&`, `|cat`, a `#` comment, a `case` wrapper, and a preceding `export PATH=/tmp`. All stay opaque. Only the bare chain passes, including with a leading space or inside a quoted here-doc. That matches the spec text at `docs/design/specs/policy-gate/v1.md:175-177`.
- **Here-doc delimiters.** `<< 'EOF'` (with a space) correctly passes. `<< EOF`, `<<  EOF`, `0<<'EOF'`, `<<'EOF'x`, `<<'E'OF`, `<<"E"'O'F` and `<<''` all keep the floor, through either the `startswith` quote check at `rules.py:192-193` or the pinned walker's parse findings. `<<"EOF"` with a `$x` body ends up `privileged`.
- **Outer context.** `time`, `exec`, `X=1 …`, a `{ …; }` group feed, a function body, `-s arg`, and a pipe into the launcher with no here-string all stay opaque. `!`, `( … )`, `$( … )`, `while … do`, `&`, and a pipe into a launcher that has its own here-string all correctly pass, because the here-string overrides the pipe.

## Minor notes (no action needed)

- **Two guards survive mutation because another check covers them.** `invocation.stdin.kind != "literal"` (`src/nl_shell/gate/rules.py:176-177`) can be removed with no test going red. The fallback is that a non-literal feed apparently carries `stdin.value=None`, which drops into the `-c` prefix comparison at `rules.py:244-246` and fails it. The `not invocation.words` check (`src/nl_shell/gate/__init__.py:115`) also survives removal, but it looks unreachable once the `redirects` and assignment checks have run. Both work today; they are just not pinned on their own. This is not a defect, so I have not tagged it.
- **Pre-existing gap, outside this diff:** `coproc <launcher> -c 'rm -rf /'` classifies as typed `mutating` with `rejected=False` (proposal origin is rejected). I confirmed the same result on the unpatched base (`git stash` copy), so this comes from #291 or the walker, not this patch. I mention it only so it is not credited to this bundle, and I have not filed it as a finding.

## The reviewer's verdict and the gate claims

- `check-gates.json` reports C4 PASS (26 of 151 red, then green), T3 PASS (2274 passed) and T2 PASS. The logs back all three, and my own re-run of the three test files is green. I found no claim in the brief or the gates that the evidence does not support.

Attempted to refute: the red→green evidence, the redirect-order checks, the stream-preservation allowlist (locale, interpreter-variable, `env` chain and here-doc delimiter cases), the outer launcher context, and guard coverage by mutation. Could not.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): gate-classify-literal-bash-stdin (#292)

**Attacker-reachable inputs this diff touches:** the command text the gate classifies (threat model "Where untrusted input enters" item 5 for model proposals, and typed text through the same gate). In particular, the clean Bash launcher's here-string or quoted here-doc body, and the outer redirects around it, which can now lower the verdict from `destructive`/unreadable-code to the nested script's own class (`src/nl_shell/gate/rules.py:298-318`, `:590-606`, `:728-740`; `src/nl_shell/gate/__init__.py:199-200`, `:248-279`).

## Findings

No finding at any threat-model severity. The patch keeps "The gate assumes nothing is safe until it has proof" in every case I tried. I found no way to get a privileged or destructive step classed lower, and no way to make what runs differ from what is classified.

## What I checked

I ran the patched classifier (`gate.classify(..., target_id="ubuntu-26.04")`, both origins) against the harness venv with bashwalker 0.2.1 installed:

- **Which feed gets classified, and redirect order** (`rules.py:298-318`). Only `herestring_redirect`/`heredoc_redirect` on fd 0 or no fd count as the feed, and the last one wins. Any non-§2-exempt redirect drops the proof. The only exempt forms (`parse.py:121-142`) are `2>&1`, `1>&2`, `>&2` and output to `/dev/null`:
  - `<<< 'true' 2>/dev/stdin`, `<<< ':' 0<&0`, `<<< 'true' > out.txt` and `<<< 'true' 0>/dev/null` all keep `destructive` plus the unreadable-code reason.
  - `0>/dev/null <<< 'true'` is rejected as unparseable.
  - The `/dev/stdin` case matters most. Because Bash 5.1+ pipes small here-strings, it would let stderr write back into the script stream. It is not exempt, so it stays opaque.
- **Exported names that change how Bash reads the rest of the script** (`__init__.py:248-279`):
  - `POSIXLY_CORRECT`, `BASH_COMPAT`, `SHELLOPTS`, `BASH_ENV`, `ENV`, `PS4` and `UID` all keep the floor. The walker flags them as untrusted and `_preserves_script_stdin` rejects any `layer.untrusted`.
  - `LANG`, `LANGUAGE` and `LC_*` are blocked by `_stream_safe_export`, including the `$'true\nexport LC_ALL=C'` spelling.
  - `TEXTDOMAINDIR` and `IFS` come out `session-altering`, the same as direct, which is harmless: `LC_MESSAGES=C` and only literal words follow.
- **Commands that could read the stream.** The allowlist is only `:`, `true`, `false` and `export` with literal operands, plus a single whole-script `env -i … true` chain. Readers, external commands, internal redirects, functions and process substitution keep the floor, and the bundle tests cover them (`tests/test_gate_bash_stdin.py:538-566`).
- **How the walker decodes the feed vs. what Bash runs:**
  - `$'…\x00…'` (where Bash truncates at the NUL) keeps the floor.
  - `"true\\"` and a here-doc body ending in a backslash (backslash-newline continuation) are untrusted, so they keep the floor.
  - Text after the here-doc terminator is classified as outer commands (`rm -rf x` gives `destructive`).
- **Wrapper and elevation context** (`rules.py:728-740`, `:530-538`):
  - `sudo` keeps `privileged`, rejected, with `forbidden stdin feed`. A vector covers it.
  - `exec`, `command`, `time`, `nohup`, `X=1` prefixes and function bodies keep the floor.
  - A subshell, a `;` list, `&` and an outer pipe (where the here-string overrides the pipe) are ordinary verdicts matching direct `true`. That is correct: the walker gives the effective stdin.
  - `-c` together with a here-string stays opaque, because `literal_script` takes only the stdin path once a literal feed exists.
- **Resource use.** `<<< 'while true; do :; done'` is `mutating`, the same as the direct command, so there is no new exhaustion path. The shared walker and command budgets work across `-c` and stdin (`test_stdin_and_c_share_allowances`), and I re-ran both mixed pairs as decision C.
- **Test coverage.** The bundle test checks the attacker-reachable negative cases, not just the friendly path. That includes unproven feeds and streams, locale exports, the descriptor rejection, forbidden elevated feeds and budget sharing.
  - One small gap: `<<< 'true' 0>/dev/null` (exempt operator on fd 0, opaque today because the walker drops the literal stdin fact) has no assertion. It is not attacker-exploitable: at worst Bash reads an empty script and runs less than was classified. So I am not filing it as a finding.

The threat model (`.oss-scanner/threat_model.md:244-250`) and spec §4.1 are updated to match the new behaviour, and T2 passed. AGENTS.md has no reviewer deferral protocol that applies here.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether to accept the policy choices this lets through, because each one weakens the conservative floor for a security gate. (a) Plain `export` of any non-locale name (e.g. `PATH`, `TEXTDOMAIN`, `HOME`) is treated as stream-preserving. (b) A sole `env -i … true` script is allowed even though the external `env` it runs, found through Bash's default PATH, inherits fd 0. (c) The 6 findings deferred for human judgment from earlier rounds (`deferred-findings.json`) still need clearing. Each is a reviewed allowance, not a proof; confirm it matches the policy-gate v1 / ADR-0029 intent.
- [ ] external dependency: local-socket-bind — the sandbox denies TCP socket creation and Unix socket binds, blocking a green full T3 run. Both denials reproduced with the production patch reverted at `tests/test_teacher_client.py:219` and `tests/test_teacher_endpoint.py:605`. The public classifier red→green and the vector checks ran in the same sandbox.
- [ ] **The tracker record is missing, so the problem statement could not be checked against the thread.** The sandbox has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. So I could not confirm that the brief's defect ("treats a script supplied … on stdin as unreadable code") matches Issue #284, or check for a maintainer constraint or a failed earlier attempt that the brief ignores. The code-side framing does hold up. `rules.py:267-268` reduces `inv.stdin.kind == "literal"` to the bare token `"feed"` and drops the bytes. A `mode="shell"` row with no readable script falls through to `code()`/`default()` and gets `OPAQUE = "runs code the gate cannot read"` (`rules.py:16`, `:375`, `:380`). Someone needs to confirm the thread before sign-off.
- [ ] **The prerequisite has not landed, but the plan treats its output as an existing base.** `dependency-state.json` lists `"291": {"exists": true, "state": "PLANNED"}`. The brief still says "Use the folded base for Do and C4". It cites "`child-1` supplies bounded immediate Bash assessment on the folded base". It also requires "Update the first child's here-string expectation" in a test file that does not exist yet: `tests/test_gate_bash*` matches nothing in the target. `Repo + branch target: getwyrd/nl-shell @ main` is also not the base Do will actually work from. If 291 is revised or dropped, the red leg, the "command-string child's test preserves that verdict" falsifiability line and the T3 two-file run have nothing to stand on. Either make the target the 291 branch explicitly (`Stacks on`) or hold this bundle until 291 is merged.
- [ ] **`bashwalker-work-count` does not resolve.** `External dependencies: tree-sitter-bash, bashwalker-work-count`, but `pyproject.toml:20` pins `bashwalker==0.2.1` and has no such package or extra. The only work budget in the target is the gate's own `_Assessment.remaining = 32768` / `spend()` (`rules.py:295-307`). The brief also puts "standalone dependency changes" out of scope. So either the budget-exhaustion fixtures depend on a walker capability that nothing in this bundle or in 291 is declared to supply, or the name is a phantom. Say which one, and which bashwalker version exposes the walker work count, or drop the entry.
- [ ] **Parts of the success criterion are open-ended and cannot be falsified as written.** "Retain decision B whenever the effective script stream cannot be established, including when it could be consumed, replaced or modified" and "uncertainty about code that may run before Bash returns" do not list any cases. A reviewer cannot tell when coverage is complete. Name the concrete inputs that must stay `destructive`/OPAQUE, for example:
- [ ] **"An equivalent quoted literal here-document" is ambiguous.** Bash treats `<<'EOF'`, `<<"EOF"`, `<<\EOF` and partly quoted delimiters (`<<E'O'F`) the same way: no expansion in the body. `<<-` also strips leading tabs, so the bytes Bash runs differ from the source text. The criterion and the falsifiability line ("walker reports literal stdin of `true` followed by a newline for both") check only one form. State which delimiter forms are in scope and whether `<<-` is in scope or must stay OPAQUE. The invariant says to classify "the literal bytes Bash is proven to execute", which tab-stripping puts at risk.
- [ ] **The scope covers several deliverables, not one fix.** It includes:
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): Move operating-system-specific information into the corresponding operating-system directory. For #292, declare the Ubuntu-specific command allowances and lookup assumptions for literal Bash stdin under targets/ubuntu-26.04/. Keep shared code responsible for applying the target rules and checking the whole script and its input. Preserve the current #292 scope.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- File a follow-up for the pre-existing `coproc` classification issue.
- File a follow-up to document that all operating-system-specific information must live in the corresponding operating-system directory.
