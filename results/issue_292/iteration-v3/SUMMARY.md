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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (26 of 114 failed), green with it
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

**Task under review (issue #292 / #284):** a script fed to the reviewed clean Bash launcher (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`) through a literal here-string or a fully single- or double-quoted `<<` here-doc is currently classified `destructive` / "runs code the gate cannot read". The fix assesses the script bytes that Bash is proven to run, using #291's nested policy and shared budgets, and keeps the opaque floor whenever the stream is uncertain.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | The brief is specific and falsifiable: three positive forms, parity cases, decision B cases and budget pairs, each concrete. Its prior-art claim (#204/PR #282, #289/PR #290, #291, closed PR #227 touching only `.github/workflows/require-linked-issue.yml`) cannot be settled mechanically here, because `$PDCA_TARGET` holds one squashed commit (`0246926`, base `6f221521`) with no history. Decision owed: confirm by path in merged and closed history that no earlier or rejected work already addressed stdin-script assessment in `src/nl_shell/gate/` or `targets/ubuntu-26.04/`. If one did, this would duplicate or re-try it. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself. With the production hunks reverted (`git stash push -- src targets/ubuntu-26.04/commands.toml`) and the tests and vectors kept, the bundle run gives `26 failed, 88 passed`. That includes all six `test_literal_stdin` cases (both origins × here-string / `<<'EOF'` / `<<"EOF"`), so the new test is red on its own and does not depend on #291's guard edit. This matches `gate-logs/C4-verify.log`. #291 is present on the base (`literal_command` row, `tests/test_gate_bash_command_string.py`). |
| C3 Change | PASS | The change stays inside the brief's scope. It adds a `literal_stdin` row (`targets/ubuntu-26.04/commands.toml:406`), proves a direct fd 0 literal feed (`src/nl_shell/gate/rules.py:298-313`), routes it through the shared nested assessment (`rules.py:584-602`, `:728`), adds the stream-preservation check (`src/nl_shell/gate/__init__.py:199`, `:248-282`), and updates vectors, spec §4.1, the threat model and only #291's one bare here-string guard line. |
| C4 Verification (red→green) | PASS | I reproduced red→green independently. I ran the pinned `bashwalker==0.2.1` from a scratch venv in `$PDCA_TARGET`, and the brief's external dependencies (tree-sitter-bash, `Walk.work`) were really exercised. Patched: `test_gate_bash_stdin.py` + `test_gate_bash_command_string.py` + `test_policy_gate.py` (vectors) = 304 passed. Production reverted: 26 failed. This agrees with `gate-logs/C4-verify.log` ("red without the fix (26 of 114 failed), green with it"). |
| C5 Causal adequacy | PASS | The root cause was that the command layer reduced a literal stdin fact to a feed class. The fix removes that cause by threading `Invocation.stdin` into the nested assessment, not by guarding a symptom. There is no capability probe, so the symptom-guard smell test does not fire. Uncertain streams keep decision B (`__init__.py:199`). I probed about 40 hostile feeds (`1>&0`, `0<&0`, `3<<<`, `<>`, `read`, `cat`, `$(…)`, `exec`, `{ cat; }`, multi-line, partly quoted delimiters, trailing-space delimiter, `$'…'`). All stay opaque or rejected. The one non-opaque result, `<<< 'true' 0<<< 'true'`, is genuinely literal `true`. |
| T1 Structure | PASS | No gate is configured. The new helpers sit next to the code they extend. `literal_command` → `assess_literal_bash` (`rules.py:584`) unifies the `-c` and stdin entries into one path with one budget spend, and the `literal_stdin` key is validated like `literal_command` (`rules.py:163-167`). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows the security paths were touched and the threat model updated. The new paragraph at `.oss-scanner/threat_model.md:244-249` and spec §4.1 (`docs/design/specs/policy-gate/v1.md:165-176`) describe the actual reviewed forms and decision B. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: full suite `2237 passed, 2 skipped` on the patched worktree. My own run of the three affected test files gave 304/304. |
| T4 Contribution | PASS | `gate-logs/host-docs.log` passes (docs immutability OK, 0 broken links, 30 ADRs with 0 problems). The `T4-contribution` row is `deferred` (N/A), because `pr-description.md` is drafted after Check and that audit re-runs at publish. |
| T5 Judgment | PASS | Last round's carry-forward was met. `export PATH=/tmp; env -i true`, `true; env -i true`, `env -i true # x` and `case … esac` are now asserted (`tests/test_gate_bash_stdin.py:106-111`), and dropping `standalone` or the `split()` match turns tests red. My single-guard mutation run shows other guards are redundant with walker or redirect checks: removing them breaks no test and opens none of my hostile feeds. The only uncovered verdict changes are benign: `return not args` (`__init__.py:271`) lets `true x` through, and `bool(args)` (`:273`) lets bare `export` through. Optional hardening, not a blocker. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: is this narrow allowance enough to close #284? A stdin script lifts the opaque floor only when it is entirely `:`/`true`/`false`, literal `export NAME=value`, or a standalone `env -i … true` (`__init__.py:266-282`). Any realistic script body (`echo hi`, `ls`) still reads as `destructive` / "runs code the gate cannot read", even with a quoted here-doc. So the user-visible gain is parity for trivially inert scripts plus correct rejection of protected `export`s (e.g. `SUDO_PROMPT`), not general stdin-script assessment. Accept it as the conservative first step that spec §4.1 now documents, or send it back to Plan to widen the reviewed reader set. Reproduce with `PYTHONPATH=src python -c "from nl_shell import gate; print(gate.classify(\"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'echo hi'\", target_id='ubuntu-26.04', origin='typed'))"` (needs `bashwalker==0.2.1`). |
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — gate-classify-literal-bash-stdin (#292 / #284), iteration 3

**Bottom line: I could not refute the fix.** I re-ran the proof, tried about 50 hostile inputs and removed each guard one at a time. No input got past the gate. I have no NEEDS-HUMAN items. The notes below are for information only.

## Evidence
- **Green re-run.** I ran the tests with the harness `.venv` (bashwalker 0.2.1) against `$PDCA_TARGET`. `tests/test_gate_bash_stdin.py` and `tests/test_gate_bash_command_string.py` gave 114 passed. Under guard mutations, the run that also included `tests/test_policy_gate.py` stayed at 304 passed.
- **Red.** `gate-logs/C4-verify.log` shows 26 of 114 failing once the production hunks are reversed. Those 26 include all six `test_literal_stdin` cases, the SUDO_PROMPT/SUDO_ASKPASS parity cases and both budget-pair cases. The red comes from this bundle's new tests, not from #291's guard edit, and the tests call the public `gate.classify` with `target_id="ubuntu-26.04"` rather than a copy of the logic.
- **Tautology check.** `test_literal_stdin` compares the launcher's result against direct `true` and also pins the expected result literally as `("mutating", False, ("not allowlisted",))`. It cannot pass just because both sides moved together.

## Attempts that failed to break the fix
- **Redirect order and aliasing** (`src/nl_shell/gate/rules.py:298-312`). I tried `<<'EOF' … rm -rf ~ … EOF <<< 'true'`. It gives `mutating`, which is correct: the last feed wins and the here-doc body never runs. The reverse order is opaque and keeps `recursive removal`. `0<&0`, `<&-`, `0<&-`, `1>&0`, `1>/dev/stdin`, `0<>/dev/tty`, `3<<< x` and `1<<< x` all keep `runs code the gate cannot read`. `<< 'EOF'` (with a space) and `0<<< 'true'` are accepted correctly. `0<<'EOF'` is refused by the pinned walker, which is conservative and not something this diff introduced.
- **Script-content gate** (`src/nl_shell/gate/__init__.py:248-283`). None of these got past the text-to-invocation matching:
  - comments (`true # ; true`), backslash-newline and `\r`
  - `$'…\n…'` and command substitutions inside `export` values (`$(cat)`, `` `cat` ``, `$(</dev/stdin)`, `<(cat)`, `${x:=$(cat)}`, `true $(read)`)
  - functions, `case`/`{ }` and tab-separated `export\tPATH=/tmp;env -i true`
  - `export` of `BASH_XTRACEFD`, `SHELLOPTS`, `BASH_ENV`, and `export x='$(cat)'` followed by `${x@P}`

  Every case kept `runs code the gate cannot read`. The walker's findings and the nested policy reasons stayed in the result too.
- **Parity.** `export LD_PRELOAD=…` and `export PATH=/tmp; true` give `session-altering` with no opaque reason, the same as running them directly. The script exits before anything else runs, so this matches the brief's parity requirement and is not a hole.
- **Outer context** (`src/nl_shell/gate/rules.py:729`). With `launcher=True`, any invocation with a literal stdin script can enter the launcher check, but it is only used against `clean_environment` rows. `assess_literal_bash` (`:584`) then requires an exact `literal_stdin` match, so `-c … <<<`, `-s arg <<<`, other interpreters and `sudo` all keep their earlier verdicts. `<<< 'true' &`, `| cat` and `; rm -rf ~` classify correctly as well.

## Test-strength notes (not NEEDS-HUMAN)
- **Guards that no test pins on its own.** When I removed these one at a time, all 304 tests still passed:
  - `src/nl_shell/gate/rules.py:304` (descriptor) and `:311` (last feed)
  - each term of `src/nl_shell/gate/__init__.py:250`
  - the statement count at `:255`
  - the literal-word check at `:267`

  I probed each mutant with the inputs above. Only the `:267` mutant changed a verdict: `L <<< 'export y=$x'` and `L <<< 'export y=${x@E}'` lose the opaque floor and become `session-altering`. Neither expansion runs code or reads fd 0, so I found no exploit. These guards are defence in depth that overlaps with the text match.

  If the maintainers want `:267` pinned, the fix is one line: add `f"{LAUNCHER} <<< 'export y=$x'"` to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:114`). I'm not routing this back to Do: I have no concrete failing input, and this would be a third rebuild for the same kind of redundant-guard finding.
- **Lookup before `/usr/bin`.** The `env -i … true` allowance looks up `env` on bash's default PATH, which checks `/usr/local/{s,}bin` before `/usr/bin`. That is the same assumption #291 makes for `-c`, so it is not new debt from this diff.

## Verdict
I tried to refute the evidence (red/green, production path, tautology), the stream proof (redirect order, aliasing, delimiter forms), the script allowlist (parse-around tricks, substitutions, special variables, prompt expansion) and the budget and outer-rejection behaviour. I could not refute any of them. I have nothing to add to SUMMARY §6.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — gate-classify-literal-bash-stdin (#284 / #292)

**Attacker-reachable inputs this diff touches:** the command text of a model proposal (threat model "Where untrusted input enters" item 5), plus typed input that may echo untrusted text. Specifically, this means the here-string and here-doc body fed to the clean Bash launcher, the outer redirect list, and the launcher argv. All of these now reach `rules._literal_stdin_script` (`src/nl_shell/gate/rules.py:298-313`), `rules.classify` (`:725-731`), `_Assessment.assess_literal_bash` (`:584-601`) and `_preserves_script_stdin` / `_leaves_script_stdin_alone` (`src/nl_shell/gate/__init__.py:199-200`, `:248-282`).

Rubric: `.oss-scanner/threat_model.md`. Its "What must hold" bullet on the gate (lines 206-254) is the property at stake. The relevant severities are "High: a privileged or destructive step is classed lower" and "Medium: a destructive command is classed as merely mutating". `AGENTS.md` has no reviewer protocol beyond change discipline.

## Findings

No new finding from this diff that I could confirm.

I probed the patched tree with the pinned `bashwalker==0.2.1` venv, for both origins. Commands were passed to `gate.classify(..., target_id="ubuntu-26.04")`; the scripts are in this sandbox under `probe/`. These are the cases I checked:

- **Redirect order and aliasing.** These keep the floor (`destructive` with `runs code the gate cannot read`, or a hard rejection):
  - `L <<< 'true' 0<&-`, `<&0`, `2>&1`, `1>&0`;
  - `L 2<<< 'x' <<< 'true'`, `L <<< 'true' 2<<< 'x'`, `L 1<<< 'x' <<< 'true'` (the walker marks these untrusted and rejects them);
  - `L <<"$x"…`, `L <<''…` and `exec 0</dev/null; L <<< 'true'`.
- **Feeds that are correctly accepted.** `L 0<<< 'true'`, `cat | L <<< 'true'` and `L <<< 'true' &` all give `mutating`. In each case the here-string really is Bash's fd 0.
- **Argv variants.** `--norc --norc`, `-`, `-s`, and a prefix assignment (`x=1 L …`) all keep the floor. An outer `| sudo cat` keeps `forbidden stdin feed` with the rejection.
- **Escaping the script allowlist through parse/text mismatch.** All of these keep the floor:
  - keywords such as `case` and `while`, and comments;
  - `$'…'`, tab separators, `\r` (also flagged as a hidden character), quoted values with spaces and a `#!` line;
  - `export x`, `export A=~`, `export -f`, `export x[0]=y`, `env -i -i true`, and `env` after any other statement.
  - The exact-source split in `_preserves_script_stdin` (`__init__.py:254-262`) rejects any `;`, newline, space or tab that the walker reads differently from the raw split. This is conservative in every case I found.
- **Variables that bash reacts to when assigned.** `BASH_ENV`, `POSIXLY_CORRECT` and `BASH_XTRACEFD` are all flagged by the walker and keep the floor. Protected `SUDO_PROMPT` and `SUDO_ASKPASS` stay rejected. `PATH=/tmp` together with `env` is refused by the standalone guard, and the test pins this.
- **Shared bounds.** These hold for the mixed `-c`/stdin pairs, which give decision C. The `test_allowance_is_shared_by_command_string_and_stdin` test pins this.
- **The patch's own tests.** They cover the attacker-reachable cases, not only the friendly path. They include the outer `sudo` feed rejection, the descriptor rejection with `0<&3`, unsupported delimiters, stream consumers (`read`, `sudo -S`, `trap`), and the guards raised in iterations 1 and 2.

Small coverage note, not a finding: no test isolates the `descriptor not in (None, "0")` check (`rules.py:303-304`). It is redundant today, because the walker already marks `N<<<` and `N<<` on non-zero descriptors as untrusted, and the redirect-kind and `feed == stdin` checks also cover it.

- NEEDS-HUMAN [human] — Unconfirmed, and it predates this diff: the same reach already exists at root and through #291's `-c` path. The location is `src/nl_shell/gate/__init__.py:272-273` (`export NAME=value` accepted as stream-preserving) together with the walker.
  - **Input:** a proposal whose script first runs `export LC_ALL=<legacy multibyte locale>` (or `LC_CTYPE`) and then, on a later line, `export A=<CJK char>\>~/.bashrc`.
  - **Gate verdict:** `session-altering` with no unreadable-code reason. I confirmed this verdict for `L <<< 'export LC_CTYPE=zh_TW.BIG5\nexport A=b'`, and `export A=a\|b` is also treated as a literal word.
  - **Suspected bash behaviour:** after it applies the locale, bash lexes later input in that locale. In BIG5, GBK or SJIS, `\` (0x5C) can be the trail byte of a multibyte character. The escaped `\>` (or `\|`, `\&`) would then become a real redirect or operator, for example truncating `~/.bashrc`. That would be a destructive step classed lower ("High"/"Medium" on the threat-model scale).
  - **Why unconfirmed:** this host has no BIG5, GBK or SJIS locale, and Ubuntu does not generate one by default. Without such a locale the issue cannot occur.
  - **Decision needed:** a human should decide whether the walker or gate must treat `LC_ALL`, `LC_CTYPE` and `LANG` assignments as "changes how bash reads the line", the same way it already treats `POSIXLY_CORRECT`. That would be a dependency/scope decision, tracked separately and not this bundle's rebuild.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — The brief is specific and falsifiable: three positive forms, parity cases, decision B cases and budget pairs, each concrete. Its prior-art claim (#204/PR #282, #289/PR #290, #291, closed PR #227 touching only `.github/workflows/require-linked-issue.yml`) cannot be settled mechanically here, because `$PDCA_TARGET` holds one squashed commit (`0246926`, base `6f221521`) with no history. Decision owed: confirm by path in merged and closed history that no earlier or rejected work already addressed stdin-script assessment in `src/nl_shell/gate/` or `targets/ubuntu-26.04/`. If one did, this would duplicate or re-try it.
- [ ] Validation — fitness-to-purpose — Decision owed: is this narrow allowance enough to close #284? A stdin script lifts the opaque floor only when it is entirely `:`/`true`/`false`, literal `export NAME=value`, or a standalone `env -i … true` (`__init__.py:266-282`). Any realistic script body (`echo hi`, `ls`) still reads as `destructive` / "runs code the gate cannot read", even with a quoted here-doc. So the user-visible gain is parity for trivially inert scripts plus correct rejection of protected `export`s (e.g. `SUDO_PROMPT`), not general stdin-script assessment. Accept it as the conservative first step that spec §4.1 now documents, or send it back to Plan to widen the reviewed reader set. Reproduce with `PYTHONPATH=src python -c "from nl_shell import gate; print(gate.classify(\"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'echo hi'\", target_id='ubuntu-26.04', origin='typed'))"` (needs `bashwalker==0.2.1`).
- [ ] Unconfirmed, and it predates this diff: the same reach already exists at root and through #291's `-c` path. The location is `src/nl_shell/gate/__init__.py:272-273` (`export NAME=value` accepted as stream-preserving) together with the walker.
- [ ] external dependency: loopback-tcp — the sandbox denies TCP socket creation for the reader and teacher integration tests, blocking a green full-suite T3 result.
- [ ] external dependency: unix-sockets — the sandbox denies local Unix socket setup and use for the teacher client and endpoint tests, blocking a green full-suite T3 result.
- [ ] **The tracker record is missing, so the problem statement could not be checked against the thread.** The sandbox has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. So I could not confirm that the brief's defect ("treats a script supplied … on stdin as unreadable code") matches Issue #284, or check for a maintainer constraint or a failed earlier attempt that the brief ignores. The code-side framing does hold up. `rules.py:267-268` reduces `inv.stdin.kind == "literal"` to the bare token `"feed"` and drops the bytes. A `mode="shell"` row with no readable script falls through to `code()`/`default()` and gets `OPAQUE = "runs code the gate cannot read"` (`rules.py:16`, `:375`, `:380`). Someone needs to confirm the thread before sign-off.
- [ ] **The prerequisite has not landed, but the plan treats its output as an existing base.** `dependency-state.json` lists `"291": {"exists": true, "state": "PLANNED"}`. The brief still says "Use the folded base for Do and C4". It cites "`child-1` supplies bounded immediate Bash assessment on the folded base". It also requires "Update the first child's here-string expectation" in a test file that does not exist yet: `tests/test_gate_bash*` matches nothing in the target. `Repo + branch target: getwyrd/nl-shell @ main` is also not the base Do will actually work from. If 291 is revised or dropped, the red leg, the "command-string child's test preserves that verdict" falsifiability line and the T3 two-file run have nothing to stand on. Either make the target the 291 branch explicitly (`Stacks on`) or hold this bundle until 291 is merged.
- [ ] **`bashwalker-work-count` does not resolve.** `External dependencies: tree-sitter-bash, bashwalker-work-count`, but `pyproject.toml:20` pins `bashwalker==0.2.1` and has no such package or extra. The only work budget in the target is the gate's own `_Assessment.remaining = 32768` / `spend()` (`rules.py:295-307`). The brief also puts "standalone dependency changes" out of scope. So either the budget-exhaustion fixtures depend on a walker capability that nothing in this bundle or in 291 is declared to supply, or the name is a phantom. Say which one, and which bashwalker version exposes the walker work count, or drop the entry.
- [ ] **Parts of the success criterion are open-ended and cannot be falsified as written.** "Retain decision B whenever the effective script stream cannot be established, including when it could be consumed, replaced or modified" and "uncertainty about code that may run before Bash returns" do not list any cases. A reviewer cannot tell when coverage is complete. Name the concrete inputs that must stay `destructive`/OPAQUE, for example:
- [ ] **"An equivalent quoted literal here-document" is ambiguous.** Bash treats `<<'EOF'`, `<<"EOF"`, `<<\EOF` and partly quoted delimiters (`<<E'O'F`) the same way: no expansion in the body. `<<-` also strips leading tabs, so the bytes Bash runs differ from the source text. The criterion and the falsifiability line ("walker reports literal stdin of `true` followed by a newline for both") check only one form. State which delimiter forms are in scope and whether `<<-` is in scope or must stay OPAQUE. The invariant says to classify "the literal bytes Bash is proven to execute", which tab-stripping puts at risk.
- [ ] **The scope covers several deliverables, not one fix.** It includes:
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): Make the stdin stream proof retain the unreadable-code floor when a script can change the locale Bash uses to read later input. Add classifier regression coverage for locale-changing exports and the stream-preservation guards with missing coverage. Keep the current #292 scope and preserve existing verdicts for the supported feeds.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
