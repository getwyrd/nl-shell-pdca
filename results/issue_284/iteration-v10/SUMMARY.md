# Result — issue 284 / gate-classify-literal-bash-text

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The command layer sends even proven literal Bash operands to the unreadable-code floor. Its option and interpreter paths converge on `_Assessment.code`, which assigns that floor without classifying the text. `_stdin` reduces walker-proven literal stdin to a feed flag. The shell adapter uses a default allowance for its walk, and the command layer starts a fresh allowance for each invocation. See `src/nl_shell/gate/rules.py:263`, `:295`, `:304`, `:374`, `:420`, `:504`, `:641` and `src/nl_shell/gate/parse.py:212`.
- Success criterion: `tests/test_gate_text.py` proves through public `gate.classify` that the supported Bash forms below receive the policy decisions of their immediate text with the original target, origin and proven stdin, while preserving outer floors and rejections. Decision B covers unresolved execution context or executable input, including unproven startup state. Each classification has one shared walker allowance and one shared command-assessment allowance across root and nested work. Exhausting either returns decision C with the corresponding budget reason.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Assess the supported command-string, immediate `eval` and literal stdin forms defined below. Preserve decision B when startup, parsing options, executable input or the source of inherited code cannot be established. Bound root and nested work within the existing walker and command-assessment ceilings. Align the relevant `env`, Bash and `eval` rows, vectors, spec §4.1, threat model and existing assertions. Out of scope are dependency or walker changes, other grammars, file-backed code including `source /dev/stdin`, runtime command-word handling, decision B′, #206's stored code and protected-variable work, and implementation of the live-session and sensitive-path stubs. Spec §4 keeps its `sh -c` MUST. Document that this slice still leaves its implementation pending and that `sh`, `dash` and `su -c` keep the opaque fallback.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (67 of 377 failed), green with it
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

**Task under review (issue #284):** the gate sent proven-literal Bash text to the unreadable-code floor without reading it. This patch classifies the reviewed clean launcher's `-c` operand, its literal stdin script, and a sole literal `eval` through the full policy, keeping the original target, origin, elevation and proven stdin. Both work budgets are shared across all root and nested work in one classification.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief's defect, success criterion, supported forms and regression assertions are concrete and falsifiable. The iteration 8 and 9 carry-forwards (stream consumed/replaced; output redirect may modify the script) define a clear bar. No decision is owed. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself in `$PDCA_TARGET` with pinned bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. I reverted only the `src/` and `targets/` hunks and kept both test files: 67 of 377 tests failed, all in `tests/test_gate_text.py`. Every failure is a real `AssertionError` (e.g. `('destructive', False) == ('mutating', False)`), not a collection or import error. This matches `gate-logs/C4-verify.log`. |
| C3 Change | PASS | The change set is confined to brief scope: `gate/__init__.py`, `parse.py`, `rules.py`, three `immediate_prefix` rows (`targets/ubuntu-26.04/commands.toml:231,398,579`), vectors 53–57, spec §4.1 and the threat model. There are no dependency or walker changes, and `sh`/`dash`/`su -c` stay opaque as required. |
| C4 Verification (red→green) | PASS | I reproduced green independently: 983 passed across `test_gate_text.py`, `test_policy_gate.py` and `test_gate_commands.py`. Red is 67 of 377 with production reverted. The tree was confirmed byte-identical to `patch.diff` after the round trip. The walker-budget test checks the limits passed to `walk` (`[4096, 4075, 2037]`), not only the verdict. |
| C5 Causal adequacy | PASS | The fix removes the cause rather than guarding it. Proven text now goes through `immediate()` (`src/nl_shell/gate/rules.py:468`) onto a worklist that is re-classified by `_assess_text` (`src/nl_shell/gate/__init__.py:173`), instead of going to `code()`'s floor. The per-invocation allowance is replaced by shared `CommandWork` and `WalkBudget` (`parse.py:261,265`). There is no capability probe or symptom guard, so the smell-test does not fire. |
| T1 Structure | PASS | No gate is configured. The worklist refactor keeps the outer classifier's stage order and applies the §1.7 label once, at the end (`__init__.py:161-171`). Target data drives the reviewed prefixes and is validated at load (`rules.py:158`). Minor: `_assess_text` has no type hints. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows the security-relevant paths were touched and the threat model updated. The diff updates `.oss-scanner/threat_model.md` and spec §4.1, notes that the `sh -c` MUST is still pending, and adds rows 53–57. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log` shows exit 0 with 2310 passed and 2 skipped. My own run of the three gate test files was green. Probes: `Limits(max_work=0)` and a negative remaining budget both fail closed as `GateFailure: work budget exceeded`, which is decision C. |
| T4 Contribution | PASS | `gate-logs/host-docs.log` is green (docs immutability OK, 0 broken links, ADR index has 0 problems). The `T4-contribution` row is `deferred` because `pr-description.md` is not drafted yet. That audit runs at publish, so it is N/A here and not a finding. The prior-art check is recorded by affected path in the brief (#203, #255, #282, #290, closed #227). |
| T5 Judgment | NEEDS-HUMAN | Decision owed: sign off on the soundness of the security model for removing the opaque floor. It rests on three hand-written proofs: (1) `parse.literal_list` (`parse.py:213`), a token-gap matcher that proves "these commands run once, in order"; (2) the input-independent allowlist `: true false echo read -r` (`rules.py:314`); and (3) `_may_write_input` (`rules.py:291`), which decides whether a redirect can alias the script stream. Any gap in these lowers a verdict on a security gate. My adversarial probes held: verdicts for the wrapped and direct forms matched on 17 bodies. These stayed opaque: `$'…'`, `"$(…)"`, `0<&3`, `1<&0` after a feed, `. /dev/stdin`, `exec`, `cat`, and `>/dev/stdin`/`>&0`. Accepted residual: any output redirect other than `/dev/null` in a stdin script keeps the floor. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: is this narrow launcher (the exact `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc` prefix only) useful enough to ship? Plain `bash -c`, `sh -c` and relative `bash` still get `destructive`/opaque, so most real model proposals see no change. Separately, the claim that this prefix gives a fresh, default-parsing Bash rests on the reviewed Ubuntu 26.04 binaries and bashwalker's startup contract. It is asserted in target data and was never exercised on a real 26.04 host, since the fixtures are classifier inputs only by design. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 284 / gate-classify-literal-bash-text

**Bottom line:** I tried hard to refute the fix and found no input that gets past it. The red→green evidence holds and exercises the production path. One small finding: the patch makes one no-op command more conservative than it needs to be.

## Evidence

- **The red→green proof reproduces.** I re-ran `tests/test_gate_text.py` at `$PDCA_TARGET` with the harness venv (bashwalker 0.2.1): all 187 tests pass. In `gate-logs/C4-verify.log`, all 67 red-leg failures are assertion failures in `tests/test_gate_text.py`. None are import or collection errors.
- **The tests use the real classifier.** They call public `gate.classify` with `target_id="ubuntu-26.04"`, not a copy of the logic.
- **The walker-budget test can't pass for the wrong reason.** It records the `max_work` limit actually handed to the walker (`tests/test_gate_text.py:240-259`, expecting `[4096, 4075, 2037]`). A fix that charged the full nested walk only after it finished would fail it.
- **The changed legacy tests are not weakened.** The edits to `tests/test_policy_gate.py` only add `**kwargs` to three fake classifiers and tighten one expected reason.
- **Minor gap in the evidence (no action needed).** No red-leg failure comes from `tests/test_policy_gate.py`. So the C4 log does not show the new vector rows 53–57 (`targets/ubuntu-26.04/gate-vectors.toml:175-213`) going red. Most likely the red leg reverted that data file along with the production hunks. The brief only requires red from the new test file, and that is met.

## What I attacked, all of which stayed conservative (opaque, rejected, or ordinary as appropriate)

I ran every case below through `gate.classify` for both origins, typed and proposal.

- **Bypassing the launcher prefix.** Rows at `targets/ubuntu-26.04/commands.toml:231,398`; match at `src/nl_shell/gate/rules.py:456-460`. Tried:
  - extra `PATH=`, `BASH_ENV=` or `LC_ALL=` assignments;
  - positional words after `-c`, `-c -- x`, `-s`;
  - `rbash` and other paths for `env` or `bash`;
  - brace, glob and `$'…'` operands.

  The walker marks brace, glob and `$'…'` words non-literal. Wrappers with options (`timeout 5`, `xargs`, `sudo -u`) lose `direct`. Bare `nice`, `nohup`, `exec`, `command` and `sudo` still resolve, and they keep their own floors and the elevation.
- **Consuming or replacing the script stream** (`rules.py:314` `_input_independent`; the protect check at `src/nl_shell/gate/__init__.py:207-213`). Tried:
  - `exec </tmp/evil`, `read`, `read -r x <<< y`, `read -r -u 0`, `cat`;
  - `$(cat)` and backticks, `<(cat)`;
  - a bare nested launcher;
  - `CLEAN -c 'cat'` and `eval 'cat'` inside a stdin script.

  All keep the unreadable-code floor.
- **Output redirects that could write the script stream** (`rules.py:291` `_may_write_input`). Tried `>&0`, `1<&0`, `1>&0-`, `>&0-`, `2>&0`, `2<&0`, `>/dev/stdin`, `>/dev/fd/0`, `>>/proc/self/fd/0`, `5>&0`, `<>`. Also tried launcher-level `CLEAN <<< x 1>&0`, `CLEAN <<< x 1<>/dev/stdin`, and the same nested through `-c` and `eval`. All stay opaque and/or rejected. Harmless cases stay ordinary: `0>&1`, `0<&1`, `2>&1`, `>/dev/null`, `<&0` on a `-c` child.
- **Inheriting fd 0** (`rules.py:328` `_stdin`). Tried:
  - `cat; CLEAN`, `echo; CLEAN`, `echo hi | CLEAN`;
  - `sudo -S CLEAN <<< …`, where the password read consumes part of the stream;
  - redirect order before and after the here-feed.

  All are handled. The redirect-order case is also covered by `test_redirect_order_on_launcher`.
- **`eval` in a context not proven sole** (`src/nl_shell/gate/parse.py:213` `literal_list`). Tried top-level `eval`, `set -o posix; eval`, loops, `command eval`, `eval eval true`, multiple operands, `"$1"`. All stay opaque.
- **Elevation through nesting.** Tried `sudo CLEAN -c '…'` with `rm -rf /`, `reboot`, `sudo -S`, `$x`, `echo $(id)`. Class, reasons and proposal rejection match direct `sudo …`.
- **Budget edge cases** (`parse.py:262-271`). An exhausted allowance makes the walker raise `ParseRefused`, which the gate maps to decision C. It does not crash on `Limits(max_work=0)`. Deep nesting stops at the 8 KiB input cap with decision C.

## Findings

- NEEDS-HUMAN [impl] — **`eval --` became opaque, with no regression assertion.** `src/nl_shell/gate/rules.py:645-646` adds `or words and row.attrs.get("immediate_prefix")` to the text/stored branch. As a result, a typed or proposed `eval --` (a no-op in Bash) goes from `session-altering` to `destructive` with "runs code the gate cannot read". On the base it was `session-altering` with only "session builtin"; I confirmed both. This fails safe, so it is not a security bypass. But it is an unrequested change of verdict outside the brief's supported forms. Either narrow the clause to the case it was meant for, or add a regression assertion documenting the new verdict.

## Note on my own actions

To get the base verdicts for `eval --` and related cases, I briefly ran `git stash` / `git stash pop` in `$PDCA_TARGET`. Afterwards the working tree matched its earlier state exactly: same `git status`, and the untracked `tests/test_gate_text.py` was untouched. Nothing else was written outside my cwd.

## Verdict

I tried to refute it through launcher-prefix spoofing, stream consumption, stream replacement, output aliasing of the script fd, redirect order, unproven sole `eval`, elevation propagation and the budget edges, and could not. The only finding is the over-conservative `eval --` change above.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — issue 284 (gate-classify-literal-bash-text)

**Attacker-reachable inputs touched:** the model's proposal (threat model input 5) and typed command text. Both now reach the shell layer and command layer twice: once as the outer command, and once as the literal `-c` operand, here-string or here-document script, or sole `eval` operand that `rules.py:468` `immediate()` queues. That nested text is classified in place of the old `runs code the gate cannot read` floor.

I checked every probe below with the patched `nl_shell.gate.classify` (target `ubuntu-26.04`, both origins). I also ran the same probes against the pre-patch `src/` + `targets/` from `HEAD`.

## Findings

- NEEDS-HUMAN [impl] — **High** ("a privileged or destructive step is classed lower"). The code path is `src/nl_shell/gate/rules.py:468-492` (`immediate`, which drops the opaque floor and queues the text) together with the `trap` row at `targets/ubuntu-26.04/commands.toml:550` (`operand_role = "stored-code"`, class `session-altering` only). The input is a model proposal (untrusted) or typed text whose clean-launcher `-c` operand sets a trap. In the live session, trap "stored code" is a known gap awaiting #206 because it runs later. In the fresh `env -i … bash --noprofile --norc` that this patch now trusts, an `EXIT` trap runs **immediately, as part of the same confirmed command**. Removing the opaque floor therefore pushes past the #206 gap instead of leaving it covered. Reproducer, proposal origin:
  - `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'trap "sudo rm -rf /" EXIT'` gives `session-altering`, reasons `('not allowlisted','session builtin')`, not rejected. Before the patch it was `destructive` / `runs code the gate cannot read`.
  - `… -c 'trap "rm -rf ~" EXIT'` and `… -c "eval 'trap \"rm -rf ~\" EXIT'"` give the same `session-altering` result. Note that the direct `eval 'trap …'` is still `destructive`.
  - `sudo /usr/bin/env -i … -c 'trap "rm -rf /" EXIT'` as a proposal: before the patch it was rejected (elevated proposal + opaque). Now it is `privileged` and **not rejected**.
  - `… -c 'trap "sudo -S true" EXIT'` also escapes the `forbidden stdin option` rejection that a direct `sudo -S` would get. That rejection exists because the password must stay in the PTY (ADR-0015). Whether a real password could leak this way is **unconfirmed**: no PTY run was done.

  A privileged step classed `session-altering` also skips clean-room re-derivation for a tainted proposal, which runs only at `privileged`. The new `tests/test_gate_text.py` has no stored-code payload (`grep trap` finds nothing), so it tests only friendly nested text. Fix options the builder can apply:
  - keep the opaque floor (and the elevated-proposal reject) when a nested fresh-shell text (`text.stdin is not None`) contains a stored-code operand row with operands. At minimum this covers `trap`, with `ERR`/`DEBUG`/`RETURN` included;
  - or treat those operands as immediate text.

  Either way, add these reproducers for both origins.

- Observation (not tagged; parity the brief asks for): nested text whose walk is untrusted under Rule 1 now gets direct-input parity instead of the opaque floor. Typed `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'hash -p /usr/bin/rm ls; ls -rf ~'` changes from `destructive` (before the patch) to `session-altering`. The direct top-level form already gets `session-altering`, so the gap existed before; proposals are still rejected (`unparseable proposal: hash -p …`). The brief explicitly asks for this parity (the `true &&` assertion), so I'm only noting it here, not filing it.

## Checked, no finding

- **Launcher identification (`rules.py:456-466`, `commands.toml:231,398`).** Each of these keeps the opaque floor:
  - bare `env`
  - bare `bash`
  - `rbash`
  - `env -i -i`
  - `BASH_ENV=` before bash (proposal also rejected)
  - `-O`, `--posix`, `--rcfile`, `-x`, `-s`, `-i`, a repeated `--norc`
  - extra `-c` positional words
  - `timeout` wrappers

  `/usr/bin/env -i LC_MESSAGES=C -- /usr/bin/bash …` and `-u X` / `-C /tmp` variants are classed by their real child (`--` or `-u`). I confirmed against real GNU `env` that it runs `--` and fails with exit 127, so nothing is hidden. The pre-patch code gives the same result.
- **Composition.** Elevation (`sudo` outside or inside) stays `privileged`. Each of these survives nesting:
  - `>&3` descriptor rejection
  - hidden-character check (runs on the decoded nested text)
  - `forbidden stdin feed` for a nested `sudo` reading an inherited literal or feed
  - `recursive removal`
  - `signals all processes`
  - `BASH_ENV`/`PS4` code-variable warnings
  - alias/function/`enable`/`shopt` untrusted-tree flags
- **Stdin-script integrity (`__init__.py:207-213`, `rules.py:290-358`, `:790`).** Each of these keeps `destructive` / opaque:
  - competing readers (`true; cat`, `read -r x; …`)
  - `exec 0<…`
  - `eval` in a stdin script
  - `>&0`, `1<&0`, `>>/dev/stdin`, `>/dev/fd/0`, `<>`
  - `source /dev/stdin` / `. /dev/stdin`
  - nested `bash` / clean launcher on an inherited feed

  An inner here-string supersedes the inherited stream as intended.
- **Budgets (`parse.py:262-271`, `rules.py:280-289`).** One `WalkBudget` and one `CommandWork` are created per top-level `_classify`, so they cannot leak across calls. bashwalker 0.2.1 returns `ParseRefused` for `max_work` of 0, 1 and -1, so an exhausted remainder fails closed (decision C) and never means "unlimited". `Limits(max_work=…)` keeps the 8 KiB input and depth-100 limits for each nested walk. The nested queue is bounded by both allowances.
- **Gates.** C4 passed (67/377 red before the fix, green after) and the T3 suite passed (see `gate-logs/`); I did not re-run them.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Decision owed: sign off on the soundness of the security model for removing the opaque floor. It rests on three hand-written proofs: (1) `parse.literal_list` (`parse.py:213`), a token-gap matcher that proves "these commands run once, in order"; (2) the input-independent allowlist `: true false echo read -r` (`rules.py:314`); and (3) `_may_write_input` (`rules.py:291`), which decides whether a redirect can alias the script stream. Any gap in these lowers a verdict on a security gate. My adversarial probes held: verdicts for the wrapped and direct forms matched on 17 bodies. These stayed opaque: `$'…'`, `"$(…)"`, `0<&3`, `1<&0` after a feed, `. /dev/stdin`, `exec`, `cat`, and `>/dev/stdin`/`>&0`. Accepted residual: any output redirect other than `/dev/null` in a stdin script keeps the floor.
- [ ] Validation — fitness-to-purpose — Decision owed: is this narrow launcher (the exact `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc` prefix only) useful enough to ship? Plain `bash -c`, `sh -c` and relative `bash` still get `destructive`/opaque, so most real model proposals see no change. Separately, the claim that this prefix gives a fresh, default-parsing Bash rests on the reviewed Ubuntu 26.04 binaries and bashwalker's startup contract. It is asserted in target data and was never exercised on a real 26.04 host, since the fixtures are classifier inputs only by design.
- [ ] **`eval --` became opaque, with no regression assertion.** `src/nl_shell/gate/rules.py:645-646` adds `or words and row.attrs.get("immediate_prefix")` to the text/stored branch. As a result, a typed or proposed `eval --` (a no-op in Bash) goes from `session-altering` to `destructive` with "runs code the gate cannot read". On the base it was `session-altering` with only "session builtin"; I confirmed both. This fails safe, so it is not a security bypass. But it is an unrequested change of verdict outside the brief's supported forms. Either narrow the clause to the case it was meant for, or add a regression assertion documenting the new verdict.
- [ ] **High** ("a privileged or destructive step is classed lower"). The code path is `src/nl_shell/gate/rules.py:468-492` (`immediate`, which drops the opaque floor and queues the text) together with the `trap` row at `targets/ubuntu-26.04/commands.toml:550` (`operand_role = "stored-code"`, class `session-altering` only). The input is a model proposal (untrusted) or typed text whose clean-launcher `-c` operand sets a trap. In the live session, trap "stored code" is a known gap awaiting #206 because it runs later. In the fresh `env -i … bash --noprofile --norc` that this patch now trusts, an `EXIT` trap runs **immediately, as part of the same confirmed command**. Removing the opaque floor therefore pushes past the #206 gap instead of leaving it covered. Reproducer, proposal origin:
- [ ] external dependency: local-sockets — sandbox socket permissions prevent a green full-suite result for the reader and teacher transport tests.
- [ ] **Code from Bash startup files is a hidden uncertainty, and the brief would downgrade it.** The base gives every `bash -c` the OPAQUE floor, and that floor currently covers code bash runs *before* the `-c` text. The scope (brief line 10) and the invariant ("proven immediate executable Bash text participates…", line 7) only cover the operand text. After the fix:
- [ ] **Stdin inheritance into nested text is in the invariant but not in any test.** Line 7 promises the original "execution context". No regression assertion covers a nested invocation that consumes the *outer* stdin as code, for example `bash -c 'bash' <<< 'rm -rf x'` or `bash -c 'source /dev/stdin' <<< …`. An implementation that walks the inner text with `stdin="terminal"` or a fresh stdin would pass every listed assertion and still treat a destructive payload as harmless. Today `_stdin` collapses literal contents to `"feed"` (`rules.py:267-268`), so the planner has to say how the literal stdin bytes reach the nested walk. The brief also needs an assertion that the outer stdin reaches nested walks.
- [ ] **There are two budgets, and the brief makes only one of them shared.** The criterion and regression assertion 3 are about the *walker* visit allowance (4,096 per walk, aggregated). The command layer has its own `_Assessment.remaining = 32768` with `spend()`, which raises "command work budget exhausted" (`rules.py:295,304-307`). If each nested text gets a new `_Assessment`, that budget resets at every nesting level, and the "one bound per top-level classification" invariant (line 7; spec `policy-gate/v1.md:131` "an exhausted work budget … yields decision C") does not hold for command-layer work. The brief should say that nested assessments share `remaining` or explicitly accept per-level budgets.
- [ ] **The shared walker allowance depends on a walker API that this review could not verify.** The brief puts "dependency or walker changes" out of scope (line 10). Yet `shell_layer` calls `walk(source)` with no budget or count parameter (`parse.py:212-215`), and the pin is `bashwalker==0.2.1` (`pyproject.toml:20`). Sharing one allowance across root and nested walks needs either a work count returned by the walker (the "#290 work-count pin") or an allowance passed into it. The brief does not name which 0.2.1 API carries this. If the answer is "neither, at 0.2.1", the fix needs a walker change that is out of scope, or it only measures after the fact, in which case a single nested walk can still use its full 4,096 before the aggregate check. The planner should cite the exact bashwalker 0.2.1 symbol in "Citations expected".
- [ ] **Options that change how bash parses or runs the text are not addressed.** `bash -O <shopt> -c …`, `bash -o posix -c …`, `-n` (noexec) and `-r`/`--restricted`/`rbash` all accept `-c` text (`commands.toml:396-399`). The nested walk uses bashwalker's default grammar, so `-O`/`-o` can make the "proven" parse disagree with what bash actually runs. The brief should keep the opaque floor when there are parse-altering options (non-literal or unrecognised `-O`/`-o` values), or state why the default grammar is sound for them.
- [ ] **Smaller scope and spec gaps.**
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Decision owed: are the reviewed "stock shell" assumptions acceptable? (1) `sh`/`dash` `-c` text is parsed with the Bash grammar (`commands.toml` `sh`/`dash` row, `grammar = "bash"`), and dash's syntax differs from Bash's. (2) The `target-shell` rows for `script`, `unshare` and `chroot /` assume `$SHELL` is Bash-compatible, and `sg`/`newgrp` assume the user's login shell from `/etc/passwd` is. The gate only sees a `SHELL` assignment written in the command itself (`__init__.py:214-216`; `rules.py` `SHELL` tracking), not the session's environment or passwd. A user whose shell is fish or zsh would have fish/zsh code classified as Bash. I probed: an in-command `SHELL=/usr/bin/fish` override correctly falls back to opaque. Minor: tab-stripping `<<-'EOF'` and backslash-quoted `<<\EOF` stay opaque. That is conservative, not unsafe.
- [ ] **The "stock shell" assumption is not visible to the gate.** The spec text added in `docs/design/specs/policy-gate/v1.md` (patch hunk at `@@ -145`) says the `target-shell` rows hold "under the target's stock shell assumptions". The only thing that turns this off is a `SHELL` assignment inside the classified text (`src/nl_shell/gate/__init__.py:214-216`).
- [ ] **Medium, unconfirmed** (zsh is not installed here and I did not execute the payload). `src/nl_shell/gate/rules.py:419` and `src/nl_shell/gate/__init__.py:214`. Input: the session's exported `SHELL`, which a repository's direnv or a sourced script can set (item 3). `target-shell` support is turned off only when `SHELL` is assigned in the classified text itself. `SHELL=/x script <<<'true'` and `export SHELL=/x; chroot / <<<'true'` correctly fall back to opaque `destructive`. The live session value is never consulted. `script`, `chroot /`, `unshare`, `sg` and `newgrp` run `$SHELL`, so after an earlier `export SHELL=/usr/bin/zsh` (zsh installed) the gate parses stdin as Bash while zsh runs it. An interactive zsh does not treat `#` as a comment by default. For example, `script <<<'true #; sudo -i'` returns `mutating, rejected=False`, yet zsh would run `sudo -i`, a privileged step classed lower. Likewise `SHELL=$PWD/tool` (set by direnv) makes `chroot / <<<'true'` run an unread program as `mutating`. For `script` / `chroot` / `unshare` this is not a class regression: the base also gives `mutating`. For `sg adm <<<'true'` / `newgrp adm <<<'true'`, the proposal moves from rejected (`privileged`, opaque) to `privileged, rejected=False`, which still needs the typed privileged confirm. The spec now says these rows hold "under the target's stock shell assumptions", but the live-session `SHELL` is never checked. A human should decide whether `target-shell` rows wait for the §7 live snapshot (or #206), or whether the threat model's "Known gaps" should record the assumption explicitly.
- [ ] **Reviewer side effect, not a patch finding.** While probing, one of my shell heredocs ended early because a sample input contained the terminator line. The remaining sample lines then ran as real commands in `$PDCA_TARGET`:
- [ ] external dependency: loopback-tcp — the execution sandbox denies AF_INET sockets, blocking the reader HTTP fixture and a green T3 whole-suite result.
- [ ] **The target source does not match the base the brief describes, so the defect cannot be grounded.** The brief's falsifiability check uses "saved base `eff3be440408`". The target worktree resolves to `0085a2d6b1813cf2826b0a46dda76d2255113382` (`.git/worktrees/target/HEAD`). On that tree the command layer is still the #196 stub: `src/nl_shell/gate/rules.py:26-28` returns `Verdict("mutating", ("not allowlisted",))` for every simple command. That gives `true` and `bash -c 'true'` the same verdict, so the precheck ("`bash -c 'true'` reaches the unreadable-code floor, while `true` gets its ordinary verdict") cannot be reproduced. A grep of `src/` and `docs/` finds no "unreadable-code floor" and no decision B text. Either the driver resolved the wrong base, or the brief assumes work (#197/#198, #204/PR #282) that the effective base does not contain. Pin the exact base SHA in the brief and confirm it contains that work before Do starts.
- [ ] **The brief's citations and its reproduction API do not exist on the target.** These are not just shifted line numbers, as the hedge "Recheck line numbers on the effective base" suggests. `classify` takes no `target_id` (`src/nl_shell/gate/__init__.py:147`: `classify(command, *, origin="typed", label=None)`), yet the Reproduction line calls it with `target_id="ubuntu-26.04"`. `tests/test_gate_commands.py` does not exist (Glob `tests/test_gate*.py` finds only `test_gate_words.py`), so the citation `tests/test_gate_commands.py:9-12` points at nothing. `_classify` is at `__init__.py:159-214`, not `134-208`. Only `parse.py:212-229` (`shell_layer`) matches. Each citation needs a SHA on which it resolves.
- [ ] **The success criterion conflicts with the spec's wrapper rule.** The criterion and the Falsifiability line imply that once fixed, `bash -c 'true'` should get the same "ordinary verdict" as `true`. But `docs/design/specs/policy-gate/v1.md:122-125` says wrappers including `bash -c` and `sh -c` are "classed by their inner command" and "**Each is at least `mutating` itself**". The brief must state the expected result as max(inner verdict, `mutating`) for `bash -c`, with the same treatment for shell stdin. Otherwise Do may write a red→green test that breaks §4. The invariant citation `v1.md:53` is only the "### 1. Decision procedure" heading and does not support the claim; cite §4 (lines 122-125) instead.
- [ ] **An undeclared, out-of-scope prerequisite can strand the bundle mid-run.** `Depends on: 204` resolves (`dependency-state.json`: exists, COMPLETE). The Ordering note also requires "the standalone nl-shell pin update for bashwalker #91", and Scope lists that pin update as out of scope. It has no dependency id, so the dependency check cannot see it. The current pin is `bashwalker==0.2.0` (`pyproject.toml:20`, asserted in `tests/test_bashwalker_pin.py:34`). The external dependency `bashwalker-work-count` (needed for "a single work budget covers the top-level walk and every nested walk") presumably needs a later bashwalker version, but the brief does not name it. "Plan exit stays blocked until the new dependency check passes" refers to a check the brief never defines. Declare the pin update as a tracked prerequisite with its exact target version, or the C4 red leg ("keeps both prerequisites on the red leg") cannot be built.
- [ ] **The scope holds more than one logical fix.** It bundles three separate behaviours: (a) recursively classifying literal `bash -c` text, (b) classifying literal shell stdin (`echo … | bash`, here-docs into `sh`), and (c) a new aggregate work budget across nested walks, with its own decision C reason. On top of that it adds "Update the pertinent rows, vectors, spec, threat model, and tests". Item (c) can be tested separately and has its own failure mode. "Pertinent rows" names no rows. With Difficulty set to high, consider splitting out the budget, or at least listing which vector or spec rows change.
- [ ] **Some criterion terms cannot be checked as written.** "Proven literal Bash command text", "supported literal shell stdin" and "a benign workload fits on its own" have no concrete forms. Without an example list, a reviewer cannot tell an unsupported form (which should keep the decision B fallback) from a missed one. "Confirm the aggregate budget check can also fail on that base" is ambiguous: it does not say which test, with what input, should fail. Name each form or test command and its expected `Result` (`cls`, `reasons`, `rejected`).
- [ ] **The tracker record is missing.** The bundle contains no `notes.json` and no `sources/` (Glob of the cwd shows only `brief.md`, `dependency-state.json` and `.claude/`). I could not check the problem statement against the issue thread, or look for a maintainer constraint or failed attempt it might mention. The brief also never names its own issue number (the run is issue #301). The human should confirm the framing against the thread.
- [ ] T5 Judgment — Decision owed: should direct input with no nested text lose its old per-invocation command budget? The patch replaces that 32,768-unit budget (base `rules.py:295`) with the single 4,096-unit walker allowance (`parse.py:84`). Re-derived: typed `echo` + 2,700 words (5.4 KB, under the 8 KiB cap) is now `privileged`, `rejected=True`, `could not class`/`work budget exceeded`; before the patch it was `mutating`, not rejected. The spec (`v1.md` §4.1) and the threat model both document this. It fails closed, but it is a usability regression on long direct commands beyond what the brief's "outer and nested walks share one allowance" requires. Also decide whether proposal `sudo bash -c 'true'` may now reach privileged confirmation instead of hard rejection. That matches direct `sudo true` (the invariant), but it relaxes the base.
- [ ] **Environment state set earlier in the session is invisible to a classification that now reads `bash -c` text as transparent.** `src/nl_shell/gate/__init__.py:214` checks only the current command. If an earlier typed turn ran `export BASH_ENV=~/x` (or set `PS4`, `SHELLOPTS`, or an exported `BASH_FUNC_true%%` function), a later `bash -c 'true'` classifies as `mutating`, not rejected, while bash actually runs the startup or overriding code. Before this patch, `bash -c` was always opaque (`destructive`), so session-level environment poisoning was covered without anyone relying on it. Whether reading nested bash text is safe when the session's environment is unknown is a scope decision for the spec (§4.1) and the threat model. The builder cannot fix it locally.
- [ ] **A stored-code `trap` inside a literal program loses its `destructive` floor.** For example, `bash -c 'trap "sudo -i" EXIT'` (`targets/ubuntu-26.04/commands.toml:577-582`, `operand_role = "stored-code"`) is now `session-altering`, not rejected, for both origins. The base gave `destructive`. This matches the direct result for `trap 'sudo -i' EXIT`, so it meets the brief's "same as direct input" invariant. The practical difference: the child's EXIT trap fires immediately, so the elevation runs in this same command and is never classified. Stored code belongs to #206 (out of scope), but this patch is what removes the opaque cover. A human should decide whether to accept that or keep `bash -c` opaque when it contains stored-code builtins until #206 lands.
- [ ] **Medium** (a command that runs unreadable code is classed as only `mutating`). Location: `src/nl_shell/gate/__init__.py:214` and `src/nl_shell/gate/rules.py:619`.
- [ ] external dependency: local-stream-sockets — The configured suite cannot create IPv4 or Unix stream sockets in this sandbox. With the session tests deselected, the 52 existing failures matched by test ID on the base and patched trees. The socket fixtures are at `tests/test_reader.py:291`, `tests/test_teacher_client.py:158-161`, and `tests/test_teacher_endpoint.py:185`. The literal-text criterion has separate passing C4 evidence.
- [ ] **An elevated readable program no longer rejects a proposal. Neither the vectors nor the spec explain this verdict change.** On the base, `sudo -u root bash -c 'true'` and `sudo eval 'true'` were rejected for proposal: elevated opaque code rejects a proposal (`rules.py:404-406`, `code()`). After the patch both are `privileged` and not rejected, so the proposal goes to privileged confirmation instead. `test_enclosing_elevation_survives` (`tests/test_gate_text.py:85`) locks this in for proposal. This follows from making the text readable and may be intended. However, the brief requires "Explain any existing verdict changes against the reviewed rules" and "preserving … origin-specific rejections". `targets/ubuntu-26.04/gate-vectors.toml` and the spec hunk do not mention that a proposal running an elevated readable shell is now accepted. A human should confirm this policy outcome.
- [ ] **Medium (not confirmed by execution; trust-boundary question)**, `src/nl_shell/gate/__init__.py:160-164`. The nested text is assessed as if it ran in the session's own shell. In fact it runs in a new non-interactive `bash` that reads several settings from its environment:
- [ ] external dependency: ipv4-loopback-listener — the full-suite reader test cannot create its local HTTP server in this sandbox, so a green full-suite result could not be established here
- [ ] **The budget arithmetic contradicts itself, and the green case depends on which reading is right.** Regression evidence says "The two outer lines cost 11 units each". It then says "the two 680-statement bodies total 4,093 with the outer walk". But 2×2,041 + 11 = 4,093, so that total counts the outer walk as 11 units in all, not 22. If each outer line really costs 11 (22 for the joined command), the 680 case totals 4,104. That is over the 4,096 limit, so the "must classify normally" assertion would fail. The 681 case would be 4,110, not 4,099. The margin is only 3 units in both directions. The brief should say what the outer walk of the joined `…; …` command actually costs on the pinned walker, and state the totals to match. Better still, it could choose body sizes with a wider margin, so the red/green pair does not depend on one counting convention.
- [ ] **The walker API the fix needs is not checked against the pin, and a pin change is out of scope.** The fix requires passing a remaining allowance into each walk and reading back the work spent. The brief says the adapter "calls the walker with its default allowance and discards the work count" (`parse.py:215`: `walked = walk(source)`). It also lists `bashwalker-work-count` as an external dependency. It never cites the `bashwalker==0.2.1` signature (`pyproject.toml:20`) showing that `walk` accepts a limit and returns a count. It does not cite the "effective default walk limit is 4,096" either. The target checkout has no installed walker to check against. Scope excludes "dependency pin changes", so if 0.2.1 does not expose both a limit and a count, Do has no path forward. The brief should cite the exact bashwalker 0.2.1 symbol or line for both before Do starts.
- [ ] **No regression covers §5 feed rejection, which the stdin change most directly risks.** Today `_stdin` returns `"feed"` for `literal` stdin (`rules.py:267-268`). `evaluate` uses that value to reject feeds to elevating rows (`rules.py:396-397`; the `feed = true` rows are at `commands.toml:42…145`). Spec §5 (`policy-gate/v1.md:170-174`) requires rejecting "a walker-established pipe, here-document or here-string feeding `sudo`, `su`, `pkexec`, `doas` … including through an argv wrapper that passes stdin on". The brief changes how literal stdin to `bash` is treated. Its regressions cover only a "§5 rejection through a nested assessment" in general terms. It names no control such as `sudo bash <<<'true'`, `echo true | sudo bash` or `env sudo bash <<'END'…` for both origins. These should stay rejected with "forbidden stdin feed". The brief should add them, so the change cannot reclassify a feed to `sudo` as readable code.
- [ ] **The dependency gate in the thread is replaced by an unverified claim.** The issue's ordering note says: "Plan exit stays blocked until the new dependency check passes and the effective base contains both changes". The brief declares no `Depends on`. It says instead that #204 (PR #282) and #289 (PR #290) "are ancestors of the verified main base" `a9af7af6ebe3`. This run had no `dependency-state.json`, and the target's `.git` is a worktree pointer, so I could not check ancestry here. The human should confirm that the dependency check the thread asks for actually ran against `a9af7af6ebe3`. The issue's own base was `eff3be440408`. Without that check, the claim stands on the planner's word.
- [ ] **One success-criterion clause is not a pass/fail condition.** "Benign workloads within that allowance return their policy verdict" does not say which verdict. The criterion should name it for the 680-statement case: the class and reasons that the full policy gives for two literal `bash -c ':;…'` bodies, which is `mutating`, not rejected, with "not allowlisted" for `:` if `:` has no row. Otherwise a gate cannot tell "classified normally" apart from "some non-C verdict". It is also worth saying that the decision-B controls (nonliteral text, pipe, file stdin, expanding heredoc) already pass on base. The test file's red leg therefore rests entirely on the literal-text, literal-stdin and aggregate cases. The criterion should require each of those to fail individually on base, not just the file as a whole.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): The size backstop and repeated retries show that this slice is too broad. Split literal Bash command-string assessment from stdin-script assessment and stream integrity. Require shared walker and command-assessment budgets in the first slice that enables nested assessment. Keep the conservative verdict when unresolved stored code, including exit traps, can run before the fresh Bash process returns. Preserve hard rejection for elevated proposals in those cases and cover the behavior for typed input and proposals.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
