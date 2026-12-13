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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (1 of 191 failed), green with it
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

**Task under review (issue #289):** move nl-shell's gate walker pin from `bashwalker==0.2.0` to `==0.2.1` (tree-sitter pins unchanged). Make the Rule 2 test oracle `_tree_counts` count commands on the text bash actually reads, with line continuations removed. Record the 0.2.0→0.2.1 verdict diff, as ADR-0029 requires.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives an exact pin target, a falsifiable red/green, the invariant (ADR-0029 + `pyproject.toml:17-19`) and explicit scope. Nothing needs re-deciding. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself: `git stash` in `$PDCA_TARGET` and ran `pytest tests/test_bashwalker_pin.py tests/test_policy_gate.py` against the instance venv (bashwalker 0.2.1). Result: **2 failed**, exactly the brief's two: the pin at `tests/test_bashwalker_pin.py:31` (`'==0.2.0' == '==0.2.1'`) and the Rule 2 oracle at `tests/test_policy_gate.py:381`. |
| C3 Change | PASS | The patch touches only the scoped surfaces. `pyproject.toml:20` → `==0.2.1` (tree-sitter pins and their comment kept). `tests/test_bashwalker_pin.py:34` → `"==0.2.1"`, and checks (1)/(2) are unchanged. `_tree_counts` now parses through `_rule2_tree` (`tests/test_policy_gate.py:335-372`). The ADR-0029 Consequences sentence is extended (`docs/design/adr/0029-…:61-62`). The threat model loses its version name (`.oss-scanner/threat_model.md:234`), as the brief asks. No `src/` change. The 10 new parametrized cases are additions that the round-1 and round-2 Check findings asked for, not loosened expectations. |
| C4 Verification (red→green) | PASS | `gate-logs/C4-verify.log`: green 191/191, red 1/191 (the pin, `:31`) with `pyproject.toml` reverted. I re-ran it with the full fix stashed: red **2** failures (the pin plus Rule 2 `:381`), and green **191 passed** after `stash pop`. So the oracle half is also verified red→green, which the C4 gate alone does not show, because it keeps `tests/` in both legs. |
| C5 Causal adequacy | PASS | This is not a symptom guard: no capability probe or runtime guard is added (smell test negative). The cause, an oracle parsing text bash never sees, is removed by modelling bash's continuation removal. The cases in the code all match the walker: comment, single/ANSI-C quotes, `<<'E'`/`<<"E"`/`<<\E`, and an unquoted here-doc. So do 15 extra contexts I probed: double quotes, `<<-'E'`, `$(…)` inside a here-doc, a here-doc inside `$(…)`, backticks, functions, `case`, odd/even runs of backslashes, and a continuation inside a here-doc delimiter. Real `bash` gives the expected counts for all 8 new test inputs. Mutation check: dropping `b'"'` from the mark tuple, or forcing `literal = True`, each turns a new test red, so round 2's finding is closed. |
| T1 Structure | PASS | No gate is configured. The change stays in test helpers next to the test that uses them (`tests/test_policy_gate.py:335-372`). Production code is untouched, and the out-of-scope `src/nl_shell/gate/*.py` and `Walk.work` were not used. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` exit 0: "security-relevant paths touched and the threat model updated". The edited sentence (`.oss-scanner/threat_model.md:234-235`) still holds under 0.2.1: I ran typed `git log \| $PAGER` → `privileged`, not rejected, and the proposal is rejected. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 2123 passed, 2 skipped, 0 failed. That matches the Plan baseline of 2115 tests (2111 passed + 2 skipped + 2 failed) plus the 10 new parametrized cases, with both earlier failures now green. |
| T4 Contribution | PASS | host-docs is green (`gate-logs/host-docs.log`: immutability OK, 0 broken links, 30 ADRs with 0 problems). The `T4-contribution` row is `deferred` (N/A here): `pr-description.md` is not drafted yet, and that audit re-runs at publish. Prior art: the brief covers `pyproject.toml`. I also searched `getwyrd/nl-shell` PRs touching `tests/test_policy_gate.py`, the ADR-0029 file and `.oss-scanner/threat_model.md`: no open PR touches them, and the only search hits (#258, #268, both merged) are unrelated. |
| T5 Judgment | PASS | The oracle is now a small, self-contained bash-continuation model (it re-parses after each join, `:366-370`), and each context it handles is pinned by a test that real bash agrees with. A hand-kept list would have been weaker against future corpus strings. The remaining risk is a context nobody has probed yet; if one appears, the suite fails visibly rather than silently passing. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: does ADR-0029's "every verdict that changed is listed" hold in the #289 PR? Why it matters: the new ADR sentence (`docs/design/adr/0029-…:61-62`) promises that list. My own diff (cached 0.2.0 vs venv 0.2.1, `target_id="ubuntu-26.04"`, 10,621 inputs × 2 origins: every string literal in `tests/` plus Rule 4 operator×descriptor×target under the 5 prefixes) found **8 changed results (4 inputs), 0 looser**. `sud\⏎o x` and `с\⏎url x` go `mutating` → `privileged` (stricter), with `rejected` unchanged. `echo hi >\⏎&3` and `echo d 3\⏎>x` keep the same class and rejection, with different reasons. #212's and #213's inputs are unchanged under both versions. Check that the build notes and PR list match this. The bashwalker-0.2.1 dependency was really installed and exercised (no shim). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 289 / bashwalker-0.2.1 (iteration 3)

**Verdict: I could not refute the fix.** The pin bump is correct, and the red→green proof holds on the production path. The new Rule 2 oracle matched bash on every input I tried that tree-sitter-bash parses correctly. The one disagreement I found depends on a tree-sitter misparse. It is recorded below, but it does not block.

## What I re-ran (instance venv, bashwalker 0.2.1, tree-sitter-bash 0.25.1)

- `tests/test_bashwalker_pin.py` and `tests/test_policy_gate.py` on the patched target: **191 passed**. This matches the green leg in `gate-logs/C4-verify.log`.
- The C4 red leg (`gate-logs/C4-verify.log`) fails at `tests/test_bashwalker_pin.py:31` with `'==0.2.0' == '==0.2.1'`. That is the real pyproject→installed-metadata check, not a re-implementation of it, so the red is genuine. The `==0.2.1` line at `:34` is never reached on the red leg because `:31` fails first. The brief predicts this.
- Rule 2 red on main: I swapped in the old oracle (parse the text as written). On `"echo hi >\\\n&3"` it returns 2 and the walker returns 1, which is the brief's failure. With the patch, `tests/test_policy_gate.py:371-372` returns 1. The test checks the oracle against the production `shell_layer`, not against a copy.

## Refutation attempts

- **Tried and failed to break the oracle, `tests/test_policy_gate.py:335-367`.** For each input below I compared the oracle count, the walker count and real `bash -c` behaviour (with `echo PWN` standing in for the payload). Oracle and bash agree on all of them:
  - `echo "a\⏎b"`;
  - `` echo `echo a\⏎b` ``;
  - `echo a\⏎\⏎b` (two joins in a row);
  - `echo ${x:-a\⏎b}`;
  - `echo $(# c \⏎echo y)`;
  - `echo $'a\⏎b'; echo z` (bash keeps the backslash-newline, the oracle treats it as literal);
  - `cat <<-'E'` with a tab-indented `x\⏎`;
  - `case x in a\⏎) …`;
  - the even/odd backslash-parity cases.

  I also checked the scan loop for bugs that would skip or double-count a run. After a join, `offset = match.start()` always restarts the search at the start of a backslash run. After a skip, the search restarts past the newline. So a search never starts in the middle of a run.
- **Here-doc delimiter pairing, `tests/test_policy_gate.py:341-345`.** `_literal_continuation` takes the *first* `heredoc_start` among the body's parent's children. My suspicion was that a line with several here-docs (`cat <<'A' <<B`, `cat <<A 2<<'B'`) would get the quoting from the wrong delimiter. Not exploitable in practice: tree-sitter-bash 0.25.1 never attaches the second here-doc as a `heredoc_body` at all. It parses `<<B` as `ERROR`/`file_redirect` (I dumped the trees), so the oracle and the walker see the same wrong tree. Both overcount compared with bash (3 vs 1, and 3 vs 2). Overcounting is the fail-safe direction, and none of these inputs is in the corpus.
- **Informational, not blocking: the new oracle splits from the walker on a tree-sitter misparse, `tests/test_policy_gate.py:341-345`.** Input: `"cat <<A; cat <<'B'\na\nA\nx\\\nB\necho y"`. tree-sitter-bash reads `A;` as the delimiter and treats everything up to `B` as one unquoted body. So the oracle joins `x\⏎B`, which bash keeps literal because `'B'` is quoted.
  - The new oracle returns **1**. The walker returns **2** (`cat`, `echo`). The old oracle also returned 2. Bash runs **3** (`cat`, `cat`, `echo PWN`).
  - If this string ever enters the corpus, `test_rule2_one_invocation_per_simple_command` will fail: oracle 1 against walker 2.
  - The walker's undercount compared with bash comes from tree-sitter and predates this diff. It is also caught downstream: with `sudo id` as the second command, `classify` gives `privileged`, rejected, under both origins.
  - The oracle can't do better than the tree it parses, so this is not worth a rebuild. It is a limit worth knowing about. The walker's miss should go to getwyrd/bashwalker or tree-sitter-bash, not into this PR.
- **Evidence scope.** C4 covers only the pin (`pyproject.toml`). The Rule 2 oracle changes and the three new test functions (`tests/test_policy_gate.py:421-450`) live in `tests/` and are not falsified by C4. The Rule 2 change was shown red on main (by the brief and by my re-run above), so this is not a gap in the fix. It does mean the gate log alone does not prove the oracle change.
- NEEDS-HUMAN [human] — `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61-62` now says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) requires this sentence to say the verdicts did *not* change if the 0.2.0→0.2.1 verdict diff is empty. I can't see build-notes, and 0.2.0 isn't installed here, so I could not check that the corpus diff really shows changed verdicts. Before sign-off, confirm the build-notes verdict diff is non-empty and that every looser verdict is listed with its reason. If the diff is empty, this sentence is false.
- **Threat model, `.oss-scanner/threat_model.md:234-235`.** The version name is gone, as #280's review asked. No other bashwalker version string is left in the file; the only remaining mention is at `:212`, and it names no version. T2 passes. No finding.

Attempted to refute: the C4 red→green (the real metadata path), the Rule 2 red on main, oracle fidelity to bash across quoting, here-doc, comment, substitution and parity contexts, the scan-loop offsets, and here-doc delimiter pairing. I could not refute any of them. The only divergence I found comes from tree-sitter-bash and predates this diff.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 289, bashwalker 0.2.1

**Attacker-reachable inputs this diff touches:** one. The model's proposal (threat model §"Where untrusted input enters" item 5) and typed input both reach `nl_shell.gate.classify`. This diff changes how the gate parses them only through the walker version bump (`pyproject.toml:20`, `bashwalker==0.2.0` → `==0.2.1`). Nothing under `src/` changes. The other hunks (`tests/test_policy_gate.py:335-450`, `tests/test_bashwalker_pin.py:34`, the ADR-0029 sentence and the threat-model wording at `.oss-scanner/threat_model.md:234-235`) are test or doc text. No attacker controls them.

## What I checked

- **Did the bump loosen any verdict?** The full corpus verdict diff is in build notes, which I was not given. So I ran my own spot set through `classify` (`target_id="ubuntu-26.04"`, `origin` set to `proposal` and to `typed`), once with 0.2.0 (the uv cache archive) and once with 0.2.1 (the instance venv), using the patched tree.
  - **Continuation and split words:** `su\⏎do id`, `s\⏎udo -S id`, `r\⏎m -rf /`, `echo x | su\⏎do tee /etc/x`, `echo hi >\⏎&3`, `echo x >\⏎/etc/passwd`, `ls \⏎-l`, `ls\⏎`, `# c \⏎sudo id`, `cat <<E\nx\⏎E\nsudo id`, and the same with `<<'E'`.
  - **#212 and #213 inputs:** `PATH=/tmp/evil $(true)`, `LD_PRELOAD=/tmp/x.so $empty`, the two nested-backtick lines, and the unquoted here-doc whose body is `` `sudo id >&3` ``.
  - **Loop and default-assignment writes (#111, #121):** `for PATH in /tmp; do ls; done`, `x=${PATH:=/tmp/evil} ls`, `echo ${LD_PRELOAD:=/tmp/x.so}`, `for i in a; do sudo id; done`.
  - **Stdin:** `git log | $PAGER`.
- **Result: no verdict got looser. Three got stricter.**
  - `s\⏎udo -S id` and `r\⏎m -rf /` went from `mutating` to `privileged`. The typed `s\⏎udo -S id` is now also rejected.
  - The three `PATH` / `LD_PRELOAD` writes went from `mutating` to `session-altering` ("assignment to PATH" / "assignment to LD_PRELOAD").
  - Every other input kept the same class and the same rejected flag. Every backslash-newline input is still marked "unparseable … backslash-newline", so property (1) at `.oss-scanner/threat_model.md:208-213` still holds: the walker joins continuations, but the tree is still treated as untrusted.
- **One reason string changed.** For `su\⏎do id`, 0.2.1 reports "command word is not a literal" where 0.2.0 reported "requests elevation". The class is `privileged` either way. I grepped `src/` and found no code that reads `Result.reasons` to decide anything (for example, when sudo passthrough starts), so this is not a finding.
- **Threat-model edit (`.oss-scanner/threat_model.md:234-235`):** the claim "Typed `git log | $PAGER` is privileged. The walker reports unknown stdin" is still true under 0.2.1: I got `privileged` (typed) and rejected (proposal). Dropping the version number from that sentence is what the brief asks for (#280 review).
- **Test oracle (`tests/test_policy_gate.py:335-370`, `_literal_continuation` / `_rule2_tree`):** test-only code. No attacker input reaches it. It is security-relevant only because it is the independent check for property (2), "one invocation per simple command". I checked:
  - The loop ends: each join shortens the source, and the search restarts at `match.start()`.
  - The parity rule: a run of backslashes cannot span a quoted, comment or here-doc boundary, because each of those ends at a quote or a newline. So counting the run's length is sound.
  - The earlier rounds' cases (a `#` comment, `<<'E'`, `<<"E"`, `<<\E`, an unquoted `<<E`, single quotes, `$'…'`) are now asserted against the oracle and, where valid, against the walker (`:421-450`). This covers the case where the walker over-strips and drops a `sudo` invocation, which the round-1 finding raised.
- **Supply chain:** the pin is still exact, and the pin test still checks that the tree-sitter pins match what bashwalker requires (`tests/test_bashwalker_pin.py:29-34`). The patch keeps the existing design: dependencies are pinned by version, not by hash. That predates this diff and is not filed here.

## Findings

No security finding in this diff. The bump touches the proposal and typed paths. On every input I tried, it leaves the class unchanged or makes it stricter. I could not run the full #280 corpus myself, so its looser-verdict list (expected to be empty) rests on the build notes, which the human sees at sign-off.

Housekeeping note (not a finding): running my probes compiled the target's modules, which left git-ignored `__pycache__/` directories under `$PDCA_TARGET/src/nl_shell/`. I did not remove them, because cleanup is the harness's job.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Decision owed: does ADR-0029's "every verdict that changed is listed" hold in the #289 PR? Why it matters: the new ADR sentence (`docs/design/adr/0029-…:61-62`) promises that list. My own diff (cached 0.2.0 vs venv 0.2.1, `target_id="ubuntu-26.04"`, 10,621 inputs × 2 origins: every string literal in `tests/` plus Rule 4 operator×descriptor×target under the 5 prefixes) found **8 changed results (4 inputs), 0 looser**. `sud\⏎o x` and `с\⏎url x` go `mutating` → `privileged` (stricter), with `rejected` unchanged. `echo hi >\⏎&3` and `echo d 3\⏎>x` keep the same class and rejection, with different reasons. #212's and #213's inputs are unchanged under both versions. Check that the build notes and PR list match this. The bashwalker-0.2.1 dependency was really installed and exercised (no shim).
- [x] `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61-62` now says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) requires this sentence to say the verdicts did *not* change if the 0.2.0→0.2.1 verdict diff is empty. I can't see build-notes, and 0.2.0 isn't installed here, so I could not check that the corpus diff really shows changed verdicts. Before sign-off, confirm the build-notes verdict diff is non-empty and that every looser verdict is listed with its reason. If the diff is empty, this sentence is false.
- [x] external dependency: loopback-tcp — the builder sandbox denies AF_INET sockets, blocking the reader and teacher loopback HTTP tests (`tests/test_reader.py:291`, `tests/test_teacher_client.py:219`)
- [x] external dependency: unix-domain-sockets — the builder sandbox denies Unix socket operations needed by the teacher transport and endpoint tests (`tests/test_teacher_client.py:248`, `tests/test_teacher_client.py:787`, `tests/test_teacher_endpoint.py:186`)
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`: the patch says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) required "…or did not if the diff is empty". Nothing in my inputs (patch, brief, gates) shows the verdict-diff result; build notes are withheld from me. Before sign-off, check that the 0.2.0→0.2.1 corpus diff in build notes is non-empty and that every looser verdict is listed with a reason. If the diff is empty, this ADR sentence is false.
- [x] **Low (docs accuracy)**, `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin", but the patch pins 0.2.1. The behaviour still holds under 0.2.1 (checked above). The brief says to name no version in the threat model, but it did not put this file in scope. Someone needs to decide whether to change this line to "the pinned bashwalker" as part of this PR. That also settles the T2 `unverifiable` row. Beyond this line, no new input, trust boundary or must-hold property changed.
- [x] external dependency: ipv4-loopback — the sandbox denies socket creation for the real local HTTP test, so the complete patched suite could not be verified
- [x] Upstream bashwalker note, not a defect of this diff. 0.2.1 does not remove line continuations inside an **unquoted** here-doc body, which bash does. For `cat <<E\nx\\\nE\necho y`, production `shell_layer` reports 2 invocations (`cat`, `echo`); bash and the patched `_tree_counts` give 1. For `cat <<A <<'B'\na\\\nA\nb\\\nB\necho y`, the walker reports 3 and bash/oracle give 1. The error goes the conservative way: the walker reports extra invocations, and it already flags the line `unparseable: backslash-newline`. The behavior is the same in 0.2.0, so the gate is no looser. Still, the brief's "removed before parsing, as bash does" (bashwalker#128) doesn't fully hold, and any corpus string of this shape will turn `test_rule2_one_invocation_per_simple_command` red. Deciding whether to file this on getwyrd/bashwalker is out of scope for the builder.
- [x] external dependency: ipv4-loopback — the sandbox denies the AF_INET socket at tests/test_reader.py:291, blocking a green full-suite run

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
- (empty is the common case)
