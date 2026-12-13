# Result — issue 289 / bashwalker-0.2.1

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `pyproject.toml:20-22` on `main` (`a585e73`) pins `bashwalker==0.2.0`,
  `tree-sitter==0.27.0`, `tree-sitter-bash==0.25.1`. bashwalker 0.2.1 (released
  2026-12-13) requires the same `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`.
  Changes in 0.2.1 that bear on the gate:
  - Line continuations are removed before parsing, as bash does (bashwalker#128). A word
    split by a backslash-newline stays one word (#112).
  - Backslashes that bash removes inside a backtick substitution are flagged (#127).
  - A late prefix word is read whole and checked before it is taken (#126).
  - Variable writes from `for`/`select` loops and `${name:=word}` are reported (#111, #121).
  - `Walk.work` reports the work a walk used (#95).
  - Fixes for bashwalker#57 (non-identifier `NAME=value` prefix) and #58 (literal words
    from `for…in`, `case`, `[[ ]]`, `a=(…)`, here-doc bodies).

  At Plan, `main`'s suite run against 0.2.1 (instance venv, 2026-12-13) gave 2111 passed,
  2 skipped, **2 failed**:
  1. `tests/test_bashwalker_pin.py:34` asserts the bashwalker pin is `==0.2.0`. This is the
     intended red.
  2. `tests/test_policy_gate.py:381` `test_rule2_one_invocation_per_simple_command` fails
     on `"echo hi >\\\n&3"` (expected 2, got 1). Its oracle `_tree_counts` (`:335-349`)
     parses the line as written. tree-sitter-bash then reads `>\⏎&3` as two commands. bash
     removes the continuation first and runs one command, `echo hi >&3`, which is what
     0.2.1 reports. The verdict on that line is unchanged: the `Case` at `:135` still
     passes as rejected (`UNTRUSTED_REDIRECT`).

  Checked at Plan: if `_tree_counts` removes `\\\n` from the text before parsing, all
  three corpus inputs that contain one (`echo a\⏎b`, `echo hi >\⏎&3`, `echo d 3\⏎>x`)
  count 1 and match 0.2.1.
- Success criterion: `tests/test_bashwalker_pin.py` passes with its last assertion
  (`:34`) changed to `"==0.2.1"`. Its checks (1) and (2) are unchanged: each pin is exact
  and equals the installed version, and the tree-sitter pins equal what the installed
  bashwalker requires.
  Also: `test_rule2_one_invocation_per_simple_command` passes. `_tree_counts` counts on the
  text bash reads, with line continuations removed (a backslash-newline whose backslash is
  not itself escaped), and a short comment says why. Every other test in the suite passes
  unchanged. Change another expectation only where 0.2.1 is stricter or reads bash
  correctly where 0.2.0 did not, and list each change in build notes with the reason.
  **Verdict diff (ADR-0029, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md`).**
  Classify the gate corpus with 0.2.0 and with 0.2.1 and record the result in build notes.
  The corpus is the one #280 used:
  - every string literal in `tests/`;
  - every Rule 4 operator × descriptor × target combination after the five prefixes
    `echo x `, `cat `, `sudo tee `, `cd /tmp && echo x `, `eval x; echo `.

  Run each through `nl_shell.gate.classify` with `origin="proposal"` and `origin="typed"`.
  Report counts (unchanged / stricter / looser) and list every looser verdict with its
  reason. A looser verdict that is not a line 0.2.0 misread is a finding for sign-off: do
  not hide it. #280's script is copied into this bundle as `verdict-diff.py`, with the
  version legs set to 0.2.0 → 0.2.1. Adapt it as needed. It is a build-notes tool and is
  not shipped: keep it in the bundle, not the repo.
  **Open nl-shell issues (note only).** In build notes, run the inputs of #212 item 1
  (`PATH=/tmp/evil $(true)`, `LD_PRELOAD=/tmp/x.so $empty`) and #213's three backtick
  inputs (`` echo `echo \`echo hi >&3\`` ``, `` echo `echo \`sudo id\`` ``, and an unquoted
  here-doc `cat <<E` whose body is `` `sudo id >&3` ``, then `E`) through `classify` under
  0.2.0 and 0.2.1, and say whether each verdict changed. Do not add vectors for them and do
  not claim either issue fixed: that is their own cycle.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: In scope:
  - the bashwalker pin in `pyproject.toml:20`. Keep the tree-sitter pins (0.2.1 requires
    the same ones) and the comment above them;
  - `tests/test_bashwalker_pin.py:34`;
  - `tests/test_policy_gate.py` `_tree_counts` (`:335-349`), plus any expectation 0.2.1
    makes stricter (raise only, each listed in build notes);
  - ADR-0029's Consequences bullet on bumps: extend the 0.2.0 sentence to say that moving
    to 0.2.1 also changed the verdicts listed in the PR for #289, or did not if the diff
    is empty (no new ADR). Name no version in `.oss-scanner/threat_model.md` (#280 review).

  Out of scope:
  - any use of new 0.2.1 API in `src/` (`Walk.work`);
  - any change to `src/nl_shell/gate/*.py`, unless a test shows 0.2.1 broke an import or
    a call (say so in build notes);
  - fixing #212 or #213;
  - bashwalker itself (its issues go to getwyrd/bashwalker).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (1 of 186 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: pyproject.toml
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** issue #289 moves nl-shell's policy-gate walker pin from `bashwalker==0.2.0` to `==0.2.1` and keeps the same tree-sitter pins. It also changes the Rule 2 test oracle `_tree_counts` so it counts the text bash actually reads, with line continuations removed, and records in ADR-0029 that the move changed verdicts. This is iteration 2. Iteration 1's oracle removed backslash-newlines everywhere, including in comments and quoted here-docs, and was sent back.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief's success criterion (pin test `:34` → `==0.2.1`, Rule 2 oracle counts on the text after continuations are removed, verdict diff in build notes, one ADR sentence, no version named in the threat model) is specific and falsifiable. The scope list names every file the patch touches. |
| C2 Reproduction (red pre-fix) | PASS | `gate-logs/C4-verify.log` red leg: with `pyproject.toml` back at 0.2.0, `tests/test_bashwalker_pin.py:31` fails with `'==0.2.0' == '==0.2.1'` (1 of 186 failed). This is the intended red. The Rule 2 red from the brief is not part of this leg because `tests/` stays patched, which matches the falsifiability design. |
| C3 Change | PASS | The patch has the pin bump (`pyproject.toml:20`), the assertion (`tests/test_bashwalker_pin.py:34`), the oracle and its helper (`tests/test_policy_gate.py:335-368`), a new parametrized test (`:417-430`), the ADR-0029 sentence (`:61-62`) and the threat-model sentence with no version (`.oss-scanner/threat_model.md:234`). Everything is in scope and nothing changes in `src/`. |
| C4 Verification (red→green) | PASS | `gate-logs/C4-verify.log` shows 186 passed with the fix and 1 failure at `test_bashwalker_pin.py:31` without it, under the instance venv. I could not re-run it: the sandbox has neither `bashwalker` nor `tree_sitter` (`ModuleNotFoundError`), so this verdict rests on the frozen log. |
| C5 Causal adequacy | PASS | The cause is the version pin. The bump fixes it at the source and adds no capability probe or guard. The oracle change answers iteration 1's findings: `_literal_continuation` (`tests/test_policy_gate.py:335-347`) keeps `\⏎` inside comments, `'…'`/`$'…'` and quoted here-docs, and checks escape parity (`:358-360`). I ran all five new cases (`:420-424`) through real bash: the outputs are `y`; `x\`,`y`; `x\`,`y`; `x\`,`y`; `x`,`y`. These match the expected counts 1/2/2/2/2. |
| T1 Structure | PASS | The change stays in the test module. The helper sits next to the only oracle that uses it, and `re` is already imported (`tests/test_policy_gate.py:12`). No production structure changes. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` exits 0 ("threat model updated: pyproject.toml"). In the threat model, "bashwalker 0.2.0" became "the walker" (`.oss-scanner/threat_model.md:234`), as #280's review asked. This clears iteration 1's T2 finding. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 2118 passed, 2 skipped, 0 failed (exit 0). At Plan the run was 2111 passed and 2 failed. The difference is the 2 fixed tests plus the 5 new parametrized cases, so no other test was weakened. |
| T4 Contribution | N/A | Row `T4-contribution` is `deferred`: `pr-description.md` is drafted after Check, and the contribcheck gate re-runs at publish (`gate-logs/T4-contribution.log`). The other T4 row, `host-docs`, passed: ADR immutability OK, 91 links with 0 broken, 30 ADRs with 0 problems (`gate-logs/host-docs.log`). |
| T5 Judgment | PASS | The oracle now decides context from tree-sitter's parse, not from the walker's own pre-parse step. Each new case is also pinned against the walker (`tests/test_policy_gate.py:429-430`), which restores independence. Minor, non-blocking: no case covers an unquoted here-doc body, where bash does remove `\⏎`. Probe: `cat <<E⏎x\⏎E⏎echo y` makes bash swallow `echo y` into the body. Adding it would test the oracle's `<<E` branch. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: does the ADR-0029 claim "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289" (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61-62`) match the 0.2.0→0.2.1 verdict diff in build notes, and is every looser verdict explained as a line 0.2.0 misread? Build notes are withheld from this reviewer. ADR-0029 makes an unexplained loosening a sign-off finding, and the sentence must say "did not" if the diff is empty. Also confirm that the #212/#213 notes in build notes do not claim either issue fixed. |

Prior-art note: the target copy has a single base commit (`d0b5442`), so `git log -- pyproject.toml` cannot show history here. The brief's prior-art check (`b33efa8` #280, `e77b113` #255, no open PR touching the pins) is taken as given. External dependency `bashwalker-0.2.1` was in place: C4's green leg shows the installed version equals the `==0.2.1` pin.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 289 / bashwalker-0.2.1

I tried to refute the fix and could not find a defect that blocks it. Below is what I attacked and what held up. I found one gap in test strength (`[impl]`, low) and one upstream note (`[human]`, informational).

## What I attacked and what held

- **Red→green evidence holds.** `gate-logs/C4-verify.log` shows the red leg: with `pyproject.toml` reverted, `tests/test_bashwalker_pin.py:31` fails with `'==0.2.0' == '==0.2.1'` (1 of 186 failed). That is check (1) running against the real installed metadata. Nothing in it is a copy or a mock. On the patched target, with the instance venv at bashwalker 0.2.1, I re-ran `pytest tests/test_bashwalker_pin.py tests/test_policy_gate.py -k "pin or rule2"` and got 15 passed. `gate-logs/T3-suite.log` reports 2118 passed and 2 skipped. That is 2111 + 2 previously failing + 5 new parametrized cases, so no test was dropped. Checks (1) and (2) in `tests/test_bashwalker_pin.py:30-33` are unchanged.
- **Both previous-round oracle findings are fixed.** `tests/test_policy_gate.py:335-347` (`_literal_continuation`) now leaves a continuation alone inside a comment, a `raw_string`, an `ansi_c_string`, or a here-doc body with a quoted or escaped delimiter. `tests/test_policy_gate.py:417-429` checks each of these contexts against both `_tree_counts` and the production `shell_layer`. The previous round's failing inputs are now cases there (`"# note \\\necho y"`, `"cat <<'E'\nx\\\nE\necho y"`).
- **Probed 26 more continuation inputs** with `_tree_counts` and production `shell_layer`. They covered `$'…'`, `"…"`, backticks, `${x#\⏎}`, `x=( … )`, an even backslash run, a run of 3 backslashes, chained continuations, `case … in\⏎`, `<<-'E'`, `<<"E"`, multiple here-docs on one line, and a continuation spanning a here-doc. The oracle and the walker agree on all of them except the two below. In those two the **oracle is the one that matches bash**.
- **The ADR claim is supported.** `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61-62` now says 0.2.1 "also changed verdicts". I couldn't see build notes, so I ran my own verdict diff: every string literal in `tests/` × {proposal, typed}, `target_id="ubuntu-26.04"`, 0.2.0 from the uv cache against the installed 0.2.1. 4 of 7392 verdicts changed. All 4 are stricter: `sud\⏎o x` and `с\⏎url x` go from mutating to privileged. An approximate Rule 4 grid (5 prefixes × 13 operators × 10 descriptors × 13 targets, including `\⏎&3` targets) gave 0 changes out of 16700. **I found no looser verdict.** Whether the builder's list in the PR matches these 4 is for sign-off to check against build notes, which I don't have.
- **The #212/#213 inputs from the brief** give the same verdict under 0.2.0 and 0.2.1 (`PATH=/tmp/evil $(true)` and `LD_PRELOAD=… $empty` are privileged; the three backtick inputs are mutating). Off-corpus, `for PATH in …`, `select PATH in …` and `${PATH:=…}` move from `mutating` to `session-altering`. This is 0.2.1's #111/#121 and is not in the corpus. Sign-off may want to see it named if the builder's notes leave it out.
- **Threat model:** `.oss-scanner/threat_model.md:234` drops the version name ("the walker reports unknown stdin"), as the #280 review asked. T2 passes.

## Findings

- NEEDS-HUMAN [impl] — The new oracle branch for unquoted here-docs is never tested, and neither is the `"` mark check (`tests/test_policy_gate.py:343-345`, `:417-425`). In `_literal_continuation`, a here-doc whose `heredoc_start` has no quote or backslash makes the function return `False`, so the continuation is stripped. No case exercises that path, and none uses a `<<"E"` delimiter. Mutation check: dropping `b'"'` from the mark tuple, or always returning `True` for here-doc bodies, leaves `test_rule2_continuation_contexts` green. Add `("cat <<\"E\"\nx\\\nE\necho y", 2)`, and an unquoted case that checks only the oracle: `_tree_counts("cat <<E\nx\\\nE\necho y")[0] == 1`. Bash really does run only `cat` there. I checked with `printf 'cat <<E\nx\\\nE\necho PWN\n' | bash`: it warns "delimited by end-of-file" and PWN never runs. The walker can't be asserted on that case; see the next finding.
- NEEDS-HUMAN [human] — Upstream bashwalker note, not a defect of this diff. 0.2.1 does not remove line continuations inside an **unquoted** here-doc body, which bash does. For `cat <<E\nx\\\nE\necho y`, production `shell_layer` reports 2 invocations (`cat`, `echo`); bash and the patched `_tree_counts` give 1. For `cat <<A <<'B'\na\\\nA\nb\\\nB\necho y`, the walker reports 3 and bash/oracle give 1. The error goes the conservative way: the walker reports extra invocations, and it already flags the line `unparseable: backslash-newline`. The behavior is the same in 0.2.0, so the gate is no looser. Still, the brief's "removed before parsing, as bash does" (bashwalker#128) doesn't fully hold, and any corpus string of this shape will turn `test_rule2_one_invocation_per_simple_command` red. Deciding whether to file this on getwyrd/bashwalker is out of scope for the builder.
- Informational, pre-existing, not filed against this diff: a partly quoted delimiter (`cat <<E'F'\nx\nEF\nsudo id`) is misread the same way by tree-sitter-bash, the walker (0.2.0 and 0.2.1) and the oracle. All three see only `cat`, while bash also runs `sudo`. The gate flags it as unparseable ("here-doc delimiter is not a plain or fully quoted word"), and the proposal is rejected. Because the oracle uses the same tree, it can't catch this class (`tests/test_policy_gate.py:345`). Mentioned only so no one reads the new contexts test as covering it.
- Nit (no action required): the comment at `tests/test_policy_gate.py:354` says "Bash joins continued lines before tokenizing". The code right below it correctly skips quoted, comment and quoted-here-doc contexts, so the comment overstates a little. It does not affect correctness.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — issue 289 (bashwalker 0.2.1)

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model, "Where untrusted input enters" item 5). The `pyproject.toml:20` bump replaces the walker that parses every proposal and every typed line in `nl_shell.gate`. Typed input is trusted, but its class still has to be right. The other hunks are tests, the ADR and threat-model prose (`tests/test_policy_gate.py:335-368,417-430`, `tests/test_bashwalker_pin.py:34`, `docs/design/adr/0029-…:61-62`, `.oss-scanner/threat_model.md:234`). They touch no input.

## Method
I installed bashwalker 0.2.0 with `--no-deps` into this scratch directory, next to the instance venv's 0.2.1. The tree-sitter pins are the same for both. I ran `nl_shell.gate.classify` from the patched `src/`, with `origin` set to `proposal` and to `typed`, over a 163-input corpus aimed at what 0.2.1 changes:
- backslash-newline split inside every command word (`s\⏎udo id`, `e\⏎val id`, …);
- `\\\⏎` and `\\⏎` parity cases;
- continuations inside comments, `'…'`, `"…"`, `$'…'` and quoted or unquoted here-doc bodies;
- `>\⏎&3`, `3\⏎>f`, `${x:=…}`, `for`/`select`/`case`/`[[ ]]`/`a=(…)` words;
- nested backticks;
- the #212 and #213 inputs.

Each was put after the five Rule 4 prefixes. That gives 326 verdicts. Then I checked each disputed reading against real bash.

## Findings
- **No finding: the bump loosens no verdict that bash disagrees with.** 67 of 326 verdicts changed:
  - **61 stricter.** Example: typed `s\⏎udo id` (also `e\⏎val id`, `s\⏎ource id`, `echo x ; s\⏎udo id`) went from `mutating` under 0.2.0 to `privileged` under 0.2.1. Under 0.2.0 that was a privileged step classed lower (High on the scale). The bump fixes it.
  - **6 looser, one pattern:** `echo x \\\⏎sudo id` and the same after the `cat `, `cd /tmp && echo x ` and `eval x; echo ` prefixes. These went from `privileged` to `mutating`, or to `destructive` behind `eval`. Bash runs no `sudo` here: `printf 'sudo(){ echo RAN-SUDO; }\necho x \\\\\\\nsudo id\n' | bash` prints `x \sudo id`. `\\` is a literal backslash and the `\⏎` joins `sudo` into echo's argument. So 0.2.0 misread these lines and 0.2.1 reads them right. Every input containing a backslash-newline is still marked `unparseable: backslash-newline`, so proposals are still rejected and threat-model property (1) (`.oss-scanner/threat_model.md:208-210`) still holds. I could not see build notes; the human should check that the PR's verdict diff lists this loosening.
- **No finding:** #212 (`PATH=/tmp/evil $(true)`, `LD_PRELOAD=/tmp/x.so $empty`) gives `privileged` under both versions. The three #213 backtick inputs give the same verdict under both versions. Typed `` echo `echo \`sudo id\`` `` and the here-doc `` `sudo id >&3` `` stay `mutating`. That is #213's existing gap, not made worse by this diff, and the brief puts it out of scope.
- **No finding:** `.oss-scanner/threat_model.md:234` drops the version name. That matches the brief (#280 review), and the sentence is still true under 0.2.1. The rest of property (1) (`:208-212`) still describes 0.2.1: backslash-newline outside single quotes still makes the tree untrusted.
- **Low (test strength, test-only oracle; informational, not raised as NEEDS-HUMAN).** `tests/test_policy_gate.py:335-368` (`_literal_continuation` / `_tree_counts`). The iteration-1 cases are fixed: the comment, `<<'E'` and `<<\E` contexts now match bash and the walker, and I confirmed that `$'…'` keeps `\⏎` in bash, as the oracle assumes. One remaining mismatch: `cat <<E""⏎x\⏎E⏎echo y`. Bash runs 2 commands (`cat`, `echo`); the oracle and 0.2.1 both count 1. Tree-sitter fails to parse the partly quoted delimiter, so the oracle shares the walker's blind spot. There is no security effect: the gate marks the tree untrusted ("here-doc delimiter is not a plain or fully quoted word"), so a proposal is rejected. The typed `cat <<E""⏎x\⏎E⏎sudo id` is `mutating` under both 0.2.0 and 0.2.1, a gap this diff did not create. Unquoted `cat <<E⏎x\⏎E⏎echo y` is the other way round: the oracle gives 1, as bash does, and the walker gives 2. The extra invocation is conservative. Neither case is in the corpus, and T3 is green (2118 passed).
- **Suggestion, not a finding:** no gate vector locks in the stricter 0.2.1 readings (for example typed `s\⏎udo id` → `privileged`). The only guard is the version pin, so a later bump that brings back the 0.2.0 reading would show up only in that bump's verdict diff. The brief limits test changes to raising existing expectations, so adding vectors is a scope call for the human. I raise no NEEDS-HUMAN bullet for it.

I checked the input listed above (model proposals through the bumped walker) against redirect/fd-3 reachability, privileged-step classification, continuation splitting of command words, here-doc and backtick contexts, and the #212/#213 inputs. No verdict loosened without a reason that bash confirms, and no NEEDS-HUMAN item is raised.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decision owed: does the ADR-0029 claim "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289" (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61-62`) match the 0.2.0→0.2.1 verdict diff in build notes, and is every looser verdict explained as a line 0.2.0 misread? Build notes are withheld from this reviewer. ADR-0029 makes an unexplained loosening a sign-off finding, and the sentence must say "did not" if the diff is empty. Also confirm that the #212/#213 notes in build notes do not claim either issue fixed.
- [ ] The new oracle branch for unquoted here-docs is never tested, and neither is the `"` mark check (`tests/test_policy_gate.py:343-345`, `:417-425`). In `_literal_continuation`, a here-doc whose `heredoc_start` has no quote or backslash makes the function return `False`, so the continuation is stripped. No case exercises that path, and none uses a `<<"E"` delimiter. Mutation check: dropping `b'"'` from the mark tuple, or always returning `True` for here-doc bodies, leaves `test_rule2_continuation_contexts` green. Add `("cat <<\"E\"\nx\\\nE\necho y", 2)`, and an unquoted case that checks only the oracle: `_tree_counts("cat <<E\nx\\\nE\necho y")[0] == 1`. Bash really does run only `cat` there. I checked with `printf 'cat <<E\nx\\\nE\necho PWN\n' | bash`: it warns "delimited by end-of-file" and PWN never runs. The walker can't be asserted on that case; see the next finding.
- [ ] Upstream bashwalker note, not a defect of this diff. 0.2.1 does not remove line continuations inside an **unquoted** here-doc body, which bash does. For `cat <<E\nx\\\nE\necho y`, production `shell_layer` reports 2 invocations (`cat`, `echo`); bash and the patched `_tree_counts` give 1. For `cat <<A <<'B'\na\\\nA\nb\\\nB\necho y`, the walker reports 3 and bash/oracle give 1. The error goes the conservative way: the walker reports extra invocations, and it already flags the line `unparseable: backslash-newline`. The behavior is the same in 0.2.0, so the gate is no looser. Still, the brief's "removed before parsing, as bash does" (bashwalker#128) doesn't fully hold, and any corpus string of this shape will turn `test_rule2_one_invocation_per_simple_command` red. Deciding whether to file this on getwyrd/bashwalker is out of scope for the builder.
- [ ] external dependency: ipv4-loopback — the sandbox denies the AF_INET socket at tests/test_reader.py:291, blocking a green full-suite run
- [ ] `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`: the patch says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) required "…or did not if the diff is empty". Nothing in my inputs (patch, brief, gates) shows the verdict-diff result; build notes are withheld from me. Before sign-off, check that the 0.2.0→0.2.1 corpus diff in build notes is non-empty and that every looser verdict is listed with a reason. If the diff is empty, this ADR sentence is false.
- [ ] **Low (docs accuracy)**, `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin", but the patch pins 0.2.1. The behaviour still holds under 0.2.1 (checked above). The brief says to name no version in the threat model, but it did not put this file in scope. Someone needs to decide whether to change this line to "the pinned bashwalker" as part of this PR. That also settles the T2 `unverifiable` row. Beyond this line, no new input, trust boundary or must-hold property changed.
- [ ] external dependency: ipv4-loopback — the sandbox denies socket creation for the real local HTTP test, so the complete patched suite could not be verified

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — The new oracle branch for unquoted here-docs is never tested, and neither is the `"` mark check (`tests/test_policy_gate.py:343-345`, `:417-425`). In `_literal_continuation`, a here-doc whose `heredoc_start` has no quote or backslash makes the function return `False`, so the continuation is stripped. No case exercises that path, and none uses a `<<"E"` delimiter. Mutation check: dropping `b'"'` from the mark tuple, or always returning `True` for here-doc bodies, leaves `test_rule2_continuation_contexts` green. Add `("cat <<\"E\"\nx\\\nE\necho y", 2)`, and an unquoted case that checks only the oracle: `_tree_counts("cat <<E\nx\\\nE\necho y")[0] == 1`. Bash really does run only `cat` there. I checked with `printf 'cat <<E\nx\\\nE\necho PWN\n' | bash`: it warns "delimited by end-of-file" and PWN never runs. The walker can't be asserted on that case; see the next finding.. Deferred, not addressed here: 2 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
