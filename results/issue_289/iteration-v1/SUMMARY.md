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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (1 of 181 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: unverifiable — security-relevant paths changed without a threat-model update: pyproject.toml — decide at sign-off whether .oss-scanner/
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Check review — issue #289: bump the policy gate's walker pin from bashwalker 0.2.0 to 0.2.1 (tree-sitter pins unchanged), make the Rule 2 oracle `_tree_counts` drop line continuations the way bash does, and extend ADR-0029's bump bullet

Grounded on `$PDCA_TARGET` (base `a585e73` + patch.diff uncommitted). I re-ran the tests with the instance venv (`nl-shell-pdca/.venv`, bashwalker 0.2.1 / tree-sitter 0.27.0):
- Patched: `tests/test_bashwalker_pin.py tests/test_policy_gate.py` gave **181 passed**.
- `git stash` (whole patch reverted): **2 failed**, the pin check `test_bashwalker_pin.py:31` (`'==0.2.0' == '==0.2.1'`) and `test_rule2_one_invocation_per_simple_command` (`assert 1 == 2`). These are the two failures the brief predicted.
- Only `pyproject.toml` reverted (the C4 red leg): the pin test fails 1 of 1.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief has a concrete defect (`pyproject.toml:20` pin), a falsifiable criterion (`tests/test_bashwalker_pin.py:34` `==0.2.1` plus the Rule 2 oracle fix), and in/out scope. It is specific enough to judge the patch against. |
| C2 Reproduction (red pre-fix) | PASS | I reproduced it: with the patch stashed, the two predicted tests fail (`tests/test_bashwalker_pin.py:31` and the Rule 2 oracle on `echo hi >\⏎&3`) and 179 others pass. This matches the brief's Repro instruction. |
| C3 Change | PASS | The patch touches exactly the four in-scope sites: `pyproject.toml:20`, `tests/test_bashwalker_pin.py:34`, `tests/test_policy_gate.py:337-338` (`_tree_counts` plus its comment), and the ADR-0029 Consequences bullet at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`. Nothing in `src/` changed, the tree-sitter pins and their comment are kept, and `.oss-scanner/threat_model.md` is untouched. |
| C4 Verification (red→green) | PASS | `gate-logs/C4-verify.log`: green 181/181, and the red leg (pyproject reverted) fails 1/181 at `test_bashwalker_pin.py:31`. My own re-run in `$PDCA_TARGET` gives the same result. The external dependency (bashwalker 0.2.1) really was installed, so the red→green rests on the real package, not on a code-read. |
| C5 Causal adequacy | PASS | The cause is the pin and the oracle, and the patch changes both. The oracle now strips unescaped `\⏎` before tree-sitter parses the line (`tests/test_policy_gate.py:338`), which matches what bash does and what 0.2.1 reports. It is not a guard that hides a symptom. I checked edge cases with the regex itself: `a\\⏎b` is kept (escaped backslash) and `a\\\⏎b` becomes `a\\b`, both correct. No capability probe or runtime guard was added. |
| T1 Structure | PASS | No gate is configured. By inspection the change is a 1-line pin, a 1-line assertion, a 2-line oracle edit (`re` is already imported at `tests/test_policy_gate.py:12`) and a 1-sentence doc change. No new module and no change to the layering. |
| T2 Shape | NEEDS-HUMAN | `gate-logs/T2-threat-model.log` exits 77 as *unverifiable*: `pyproject.toml` changed without a threat-model update. **Decision owed:** `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin". I ran `shell_layer("git log \| $PAGER")` under 0.2.1 and got `stdin.kind == "unknown"` for both invocations, so the claim still holds, but the version label is now out of date. The brief says "Name no version in threat_model.md", which can be read as "do not add one" or "drop the existing one". Decide whether to leave it, or remove the version from that line here or in a follow-up. It matters because the threat model is the audited statement of what the gate relies on. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: whole suite **2113 passed, 2 skipped**, 0 failed. That is the Plan run (2111 passed, 2 failed) with both failures now passing, so no other expectation changed. The 5 warnings are pre-existing `forkpty` deprecation warnings from `tests/test_session.py`. |
| T4 Contribution | N/A | `T4-contribution` is **deferred**: `pr-description.md` is not drafted yet, and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log`). The host-docs T4 row passes (`gate-logs/host-docs.log`: docs immutability OK, 91 links 0 broken, 30 ADRs 0 problems). |
| T5 Judgment | PASS | The oracle follows the brief's rule ("a backslash-newline whose backslash is not itself escaped"), and the comment at `tests/test_policy_gate.py:337` says why. Known limit, not a defect: the regex ignores context, so it would also remove `\⏎` inside single quotes or a quoted here-doc, where bash keeps it (I checked: `echo 'a\⏎b'` becomes `echo 'ab'`). No input fed to `_tree_counts` via `all_inputs()` (`tests/test_policy_gate.py:365-375`) relies on that, and the suite is green. A minor style point: the added ADR sentence makes line 61 94 characters long, while the rest of the file wraps at about 88. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | **Decision owed:** confirm ADR-0029's obligation is met before accepting. The new sentence at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61` says 0.2.1 "also changed verdicts, as listed in the PR for #289". I can't verify that: the verdict diff (0.2.0 vs 0.2.1 over the #280 corpus, both origins) is in build-notes, which I don't receive, and 0.2.0 is not installed for a re-run. Check four things at sign-off: (a) the PR body has the unchanged / stricter / looser counts; (b) every looser verdict is listed with a reason that shows 0.2.0 misread that line; (c) if the diff turned out empty, the ADR sentence says it did not change verdicts; (d) the #212/#213 inputs are only noted, with no claim that either issue is fixed. A bump that loosens a verdict without a listed reason breaks the ADR's MUST. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 289 / bashwalker-0.2.1

Reproduced at `$PDCA_TARGET` using the instance venv (bashwalker 0.2.1):
`tests/test_bashwalker_pin.py tests/test_policy_gate.py` gives 181 passed, the same as the C4 green leg.

- **Evidence (C4) holds, but it is narrow.** `gate-logs/C4-verify.log` shows the red leg failing only at `tests/test_bashwalker_pin.py:31` (pin `==0.2.0` against installed 0.2.1). That is the intended red, and it exercises the real `pyproject.toml` and the installed metadata, not a copy. The `_tree_counts` hunk (`tests/test_policy_gate.py:337-338`) is test-only. The revert keeps `tests/`, so C4 never shows its red. That red rests on the brief's Plan-time observation plus T3 (2113 passed, `gate-logs/T3-suite.log`). I could not refute it: the probe below shows that `echo hi >\⏎&3` now counts 1 in both the oracle and the walker.
- NEEDS-HUMAN [impl] — `tests/test_policy_gate.py:337-338`: the new oracle comment says "Bash removes unescaped backslash-newlines before parsing", and the regex removes them everywhere, including inside a comment. Bash does not do that there. Failing case: `"# c \\\necho y"`. Real bash runs `echo y` (checked with `printf '# c \\\necho y\n' | bash`, which prints `y`). Production 0.2.1 `shell_layer` reports 1 invocation. The patched `_tree_counts` returns **0**, because joining the lines turns `echo y` into part of the comment. No input in the current corpus triggers this, so the suite is green. Still, the oracle now disagrees with both bash and the walker on a valid input, and the first time a corpus string contains `#…\⏎` the test will flag the walker as wrong when it is right. Fix: narrow the comment so it doesn't claim to match bash in every context, or skip `#`-comment spans. Single quotes, `<<'E'` bodies and `"…"` matched in my probe (oracle = walker), so this one context is the only mismatch I found.
- NEEDS-HUMAN [human] — `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`: the patch says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) required "…or did not if the diff is empty". Nothing in my inputs (patch, brief, gates) shows the verdict-diff result; build notes are withheld from me. Before sign-off, check that the 0.2.0→0.2.1 corpus diff in build notes is non-empty and that every looser verdict is listed with a reason. If the diff is empty, this ADR sentence is false.
- `gate-logs/T2-threat-model.log` is `unverifiable` (exit 77) because `pyproject.toml` changed without a threat-model edit. The brief explicitly says to name no version in `.oss-scanner/threat_model.md`, so leaving it untouched matches the brief. This is not a refutation. The human only needs to confirm that 0.2.1's behaviour changes (#126/#127/#128) don't shift a trust boundary the threat model describes.
- Attempted and could not refute:
  - pin test tautology: check (1) compares against `importlib.metadata.version`, so the test can't pass if the install doesn't match;
  - tree-sitter pins: unchanged, and checked against `requires("bashwalker")` at `tests/test_bashwalker_pin.py:32-33`;
  - escaped-backslash handling: `echo a\\⏎b` counts 2 in both oracle and walker, and `echo a\\\⏎b` counts 1 in both;
  - whether `re` is imported: yes, `tests/test_policy_gate.py:12`;
  - scope creep into `src/`: none.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — issue 289 / bashwalker 0.2.1

**Attacker-reachable inputs this diff touches:** model proposals (threat model "Where untrusted input enters" item 5) and anything typed or pasted that carries attacker text (items 1, 2, 6). All of these reach `nl_shell.gate.classify` through the parser the pin bump swaps out (`pyproject.toml:20`). The test change (`tests/test_policy_gate.py:337-338`) is not on a runtime path. It changes the oracle for property (2), "every simple command gives one invocation".

Rubric: `target/.oss-scanner/threat_model.md`, using its severity scale. AGENTS.md has no reviewer protocol that bears on this diff.

## What I checked (independently, without build-notes)

- **Verdict diff, 0.2.0 → 0.2.1.** I ran it with the instance venv (0.2.1) and with the cached 0.2.0 wheel (`~/.cache/uv/archive-v0/49uKY1JVuKgWG6nf`) against the patched `target/src`. The corpus was every string literal in `tests/` plus Rule 4 operator × descriptor × target after the five prefixes, under both `proposal` and `typed`, with `target_id="ubuntu-26.04"`. Result: 21216 classifications. 21212 unchanged, **4 stricter, 0 looser**. The 4: `sud\⏎o x` and `с\⏎url x` (Cyrillic `с`) go from `mutating` to `privileged` under both origins, because 0.2.1 now joins the split command word as bash does. So the new ADR sentence (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`, "also changed verdicts") is accurate.
- **Inputs aimed at the new pre-parse continuation removal** (all with 0.2.1). `s\⏎udo id >&3` and `e\⏎val id` are now `privileged` (0.2.0: `mutating`), which is stricter. `echo hi >\⏎&3`, `echo d 3\⏎>x`, `echo x >\⏎/dev/fd/3` and `echo x 3\⏎>&-` are still rejected, with the backslash-newline still flagged untrusted (property 1 holds). A comment ending in `\` followed by `sudo id` or `rm -rf x` still produces two invocations and the higher class, and bash agrees. A single-quoted `'a\⏎'` is not stripped. Reason strings escape the newline (`su\\\x0ado`), so property 6 holds.
- **#212 / #213 inputs:** the verdicts for all five are identical under 0.2.0 and 0.2.1. Nothing got looser, and nothing is claimed fixed.
- **`git log | $PAGER`:** still `privileged` under 0.2.1, so the claim at threat_model.md:234 still holds in substance.
- **Gate evidence:** C4 is red without the fix and green with it (`gate-logs/C4-verify.log`). T3: 2113 passed, 2 skipped. T2 is `unverifiable` (pyproject.toml touched with no threat-model update; see the last bullet).

No Critical, High or Medium finding is introduced by this diff.

## Findings

- NEEDS-HUMAN [impl] — **Low (test strength, property 2 oracle)**, `tests/test_policy_gate.py:338`. The oracle now applies `re.sub(r"(\\\\)|\\\n", r"\1", command)` everywhere in the text. Bash does not remove a backslash-newline inside single quotes, in a quoted here-doc body, or after a `#` comment. In those places the oracle now reads differently from bash, and it now copies the walker's own pre-parse step instead of checking it independently. Concrete input: `cat <<'E'\nx\\\nE\nsudo id`. Bash runs `cat` and then `sudo id`: I checked with `echo PWNED` in place of `sudo id`, and it printed. The patched `_tree_counts` returns **1**. 0.2.1 correctly returns 2 invocations (`cat`, `sudo`). None of today's corpus inputs hit this, so nothing is wrong at present. The risk is a future walker regression that over-strips the same way (losing the `sudo` invocation, which would let a typed privileged step be classed `mutating`, High on the scale): the oracle would agree with the regression and the test would pass. Fix: make the strip skip single-quoted spans, quoted here-doc bodies and comments, or add a case asserting that the oracle and bash agree on the input above.
- NEEDS-HUMAN [human] — **Low (docs accuracy)**, `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin", but the patch pins 0.2.1. The behaviour still holds under 0.2.1 (checked above). The brief says to name no version in the threat model, but it did not put this file in scope. Someone needs to decide whether to change this line to "the pinned bashwalker" as part of this PR. That also settles the T2 `unverifiable` row. Beyond this line, no new input, trust boundary or must-hold property changed.

## Pre-existing, not caused by this diff (for the record, not a finding here)

`cat <<'E'\n\\\nE\nsudo id` (here-doc body is a lone `\`) gives one invocation (`cat`), and typed origin classes it `mutating`, not `privileged`. 0.2.0 gives exactly the same verdict. The tree is flagged untrusted ("here-doc the parser did not place", "backslash-newline the walker could not remove"), so a proposal is rejected and typed input still needs a confirm. This may belong upstream as a getwyrd/bashwalker issue. It is outside #289's scope.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T2 Shape — `gate-logs/T2-threat-model.log` exits 77 as *unverifiable*: `pyproject.toml` changed without a threat-model update. **Decision owed:** `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin". I ran `shell_layer("git log \
- [ ] Validation — fitness-to-purpose — **Decision owed:** confirm ADR-0029's obligation is met before accepting. The new sentence at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61` says 0.2.1 "also changed verdicts, as listed in the PR for #289". I can't verify that: the verdict diff (0.2.0 vs 0.2.1 over the #280 corpus, both origins) is in build-notes, which I don't receive, and 0.2.0 is not installed for a re-run. Check four things at sign-off: (a) the PR body has the unchanged / stricter / looser counts; (b) every looser verdict is listed with a reason that shows 0.2.0 misread that line; (c) if the diff turned out empty, the ADR sentence says it did not change verdicts; (d) the #212/#213 inputs are only noted, with no claim that either issue is fixed. A bump that loosens a verdict without a listed reason breaks the ADR's MUST.
- [ ] `tests/test_policy_gate.py:337-338`: the new oracle comment says "Bash removes unescaped backslash-newlines before parsing", and the regex removes them everywhere, including inside a comment. Bash does not do that there. Failing case: `"# c \\\necho y"`. Real bash runs `echo y` (checked with `printf '# c \\\necho y\n' | bash`, which prints `y`). Production 0.2.1 `shell_layer` reports 1 invocation. The patched `_tree_counts` returns **0**, because joining the lines turns `echo y` into part of the comment. No input in the current corpus triggers this, so the suite is green. Still, the oracle now disagrees with both bash and the walker on a valid input, and the first time a corpus string contains `#…\⏎` the test will flag the walker as wrong when it is right. Fix: narrow the comment so it doesn't claim to match bash in every context, or skip `#`-comment spans. Single quotes, `<<'E'` bodies and `"…"` matched in my probe (oracle = walker), so this one context is the only mismatch I found.
- [ ] `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`: the patch says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) required "…or did not if the diff is empty". Nothing in my inputs (patch, brief, gates) shows the verdict-diff result; build notes are withheld from me. Before sign-off, check that the 0.2.0→0.2.1 corpus diff in build notes is non-empty and that every looser verdict is listed with a reason. If the diff is empty, this ADR sentence is false.
- [ ] **Low (test strength, property 2 oracle)**, `tests/test_policy_gate.py:338`. The oracle now applies `re.sub(r"(\\\\)|\\\n", r"\1", command)` everywhere in the text. Bash does not remove a backslash-newline inside single quotes, in a quoted here-doc body, or after a `#` comment. In those places the oracle now reads differently from bash, and it now copies the walker's own pre-parse step instead of checking it independently. Concrete input: `cat <<'E'\nx\\\nE\nsudo id`. Bash runs `cat` and then `sudo id`: I checked with `echo PWNED` in place of `sudo id`, and it printed. The patched `_tree_counts` returns **1**. 0.2.1 correctly returns 2 invocations (`cat`, `sudo`). None of today's corpus inputs hit this, so nothing is wrong at present. The risk is a future walker regression that over-strips the same way (losing the `sudo` invocation, which would let a typed privileged step be classed `mutating`, High on the scale): the oracle would agree with the regression and the test would pass. Fix: make the strip skip single-quoted spans, quoted here-doc bodies and comments, or add a case asserting that the oracle and bash agree on the input above.
- [ ] **Low (docs accuracy)**, `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin", but the patch pins 0.2.1. The behaviour still holds under 0.2.1 (checked above). The brief says to name no version in the threat model, but it did not put this file in scope. Someone needs to decide whether to change this line to "the pinned bashwalker" as part of this PR. That also settles the T2 `unverifiable` row. Beyond this line, no new input, trust boundary or must-hold property changed.
- [ ] T2 security-relevant change also updates the threat model unverifiable — security-relevant paths changed without a threat-model update: pyproject.toml — decide at sign-off whether .oss-scanner/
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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — `gate-logs/T2-threat-model.log` exits 77 as *unverifiable*: `pyproject.toml` changed without a threat-model update. **Decision owed:** `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin". I ran `shell_layer("git log \; `tests/test_policy_gate.py:337-338`: the new oracle comment says "Bash removes unescaped backslash-newlines before parsing", and the regex removes them everywhere, including inside a comment. Bash does not do that there. Failing case: `"# c \\\necho y"`. Real bash runs `echo y` (checked with `printf '# c \\\necho y\n' | bash`, which prints `y`). Production 0.2.1 `shell_layer` reports 1 invocation. The patched `_tree_counts` returns **0**, because joining the lines turns `echo y` into part of the comment. No input in the current corpus triggers this, so the suite is green. Still, the oracle now disagrees with both bash and the walker on a valid input, and the first time a corpus string contains `#…\⏎` the test will flag the walker as wrong when it is right. Fix: narrow the comment so it doesn't claim to match bash in every context, or skip `#`-comment spans. Single quotes, `<<'E'` bodies and `"…"` matched in my probe (oracle = walker), so this one context is the only mismatch I found.; **Low (test strength, property 2 oracle)**, `tests/test_policy_gate.py:338`. The oracle now applies `re.sub(r"(\\\\)|\\\n", r"\1", command)` everywhere in the text. Bash does not remove a backslash-newline inside single quotes, in a quoted here-doc body, or after a `#` comment. In those places the oracle now reads differently from bash, and it now copies the walker's own pre-parse step instead of checking it independently. Concrete input: `cat <<'E'\nx\\\nE\nsudo id`. Bash runs `cat` and then `sudo id`: I checked with `echo PWNED` in place of `sudo id`, and it printed. The patched `_tree_counts` returns **1**. 0.2.1 correctly returns 2 invocations (`cat`, `sudo`). None of today's corpus inputs hit this, so nothing is wrong at present. The risk is a future walker regression that over-strips the same way (losing the `sudo` invocation, which would let a typed privileged step be classed `mutating`, High on the scale): the oracle would agree with the regression and the test would pass. Fix: make the strip skip single-quoted spans, quoted here-doc bodies and comments, or add a case asserting that the oracle and bash agree on the input above.. Deferred, not addressed here: 3 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
