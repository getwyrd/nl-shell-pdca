# Result — issue 305 / gate-inherit-stdin-feed-in-nested-script

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: When the gate reads a script that a shell gets on its stdin, the commands in that script inherit the same feed, but the nested walk starts afresh and does not know about it. The §5 rejection of a feed into an elevating command therefore never fires: `L <<< 'sudo ls'` is `privileged` but not rejected, while `sudo ls <<< x` is rejected with `FEED`. The same happens for a feed into `bash -c TEXT` when decision B′ reads the text. This is a missed hard rejection, not a regression. [Issue #305](https://github.com/getwyrd/nl-shell/issues/305).
- Success criterion: New cases in `tests/test_gate_bash_stdin.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both the `typed` and `proposal` origin. Every input under "Must be refused" gives `privileged`, `rejected=True`, with `FEED` and `requests elevation` among its reasons (for the two end-of-options cases, `FEED` and `OPAQUE`). Every input under "Must not gain the refusal" has no `FEED` reason and keeps the class and rejection it has on the base. Every input under "Already refused" stays so. On all of them, every reason the input has on the base is still present.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Apply the invariant to scripts read from a here-string or here-document by `L`, to further `-c` strings and stdin scripts inside them, to the split strings and forwarding scripts read there, and to a feed into `bash -c TEXT` whose complete text decision B′ reads. For the last one, a pipe and an expanding here-string or here-document count as well as a literal one, and the end-of-options cutoff of B′ does not hold the feed refusal back. Update in the same patch: policy-gate v1 §4.1 and §5, the matching paragraphs of `.oss-scanner/threat_model.md`, and architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md:70`), as `AGENTS.md` (Docs currency) requires. / out of scope: what the direct form of a command does today, including `sudo ls &`, `which sudo <<< y` and `L -c 'sudo ls' <<< x` in the root input; which scripts count as stream-preserving (#306); reading any text the gate does not read today; the expanding-text form of B′ (`bash -c "sudo ls $x" <<< y`), where only completed options count; changing or re-implementing the pinned walker; ADR edits; the wider test backlog (#304).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (578 of 989 failed), green with it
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

Review of issue #305, which makes the policy gate refuse inherited stdin feeds to elevating commands in nested shell text, including the final brace-range cases.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which inputs must gain a hard refusal for both origins, which proofs can clear it, and how the final round bounds the brace-range check (`brief.md:11`, `brief.md:239`, `docs/design/specs/policy-gate/v1.md:216`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed, the typed nested elevation case stayed confirmable and the suite exposed the missing feed refusal (`tests/test_gate_bash_stdin.py:731`, `gate-logs/C4-verify.log:43`). |
| C3 Change | PASS | The four long-range cases retain their folded-base reasons and add the refusal for both origins, and the spec records the limit on sampling long ranges (`tests/test_gate_bash_stdin.py:289`, `tests/test_gate_bash_stdin.py:522`, `docs/design/specs/policy-gate/v1.md:370`). |
| C4 Verification (red→green) | PASS | Independently reproduced 578 failures with the production changes stashed and 989 passes after restoring them, using bashwalker 0.2.1, the pinned tree-sitter parser and Bash 5.3.9 for the range comparisons (`tests/test_gate_bash_stdin.py:1089`, `gate-logs/C4-verify.log:16465`). |
| C5 Causal adequacy | PASS | Carrying the enclosing shell's feed to the invocation that receives it closes the missing-context defect at the §5 decision, with independent refusals preserved in the focused tests (`src/nl_shell/gate/__init__.py:207`, `src/nl_shell/gate/rules.py:1095`, `tests/test_gate_bash_stdin.py:289`). |
| T1 Structure | PASS | Target-specific stdin proofs can be audited in the target policy, and the extra brace reads share the classification budget so the recursive analysis remains bounded (`targets/ubuntu-26.04/commands.toml:37`, `src/nl_shell/gate/rules.py:629`, `tests/test_gate_bash_stdin.py:1007`). |
| T2 Shape | PASS | The spec, architecture and threat model describe the new refusal and its limits, and an independent path comparison matched all six security-relevant paths named by the touch check (`docs/design/specs/policy-gate/v1.md:216`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `.oss-scanner/threat_model.md:283`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 7,789 passed and 2 skipped. The local rerun had 7,736 passed and 3 skipped, with 52 failures caused by sandbox socket restrictions in reader and teacher tests (`gate-logs/T3-suite.log:130`, `review-suite.log:2373`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and audited at publish. The separate host docs gate passed an independent rerun of checker tests, immutability, links and ADR indexing (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN | Confirm that the dedicated security review covers this revision before sign-off — the brief requires it for the revised hard refusal, and the supplied T2 evidence establishes the threat-model update (`brief.md:243`, `gate-logs/T2-threat-model.log:10`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the conservative refusals and documented residual feed paths are acceptable on Ubuntu 26.04 — they determine which legitimate inputs are refused and which remaining cases can still be confirmed (`docs/design/specs/policy-gate/v1.md:344`, `.oss-scanner/threat_model.md:310`). |

The prior-art entries cover all nine affected paths across the original and carry-forward checks. They identify merged work and record the closed-unmerged search. The disposable target contains one folded commit, so the history evidence comes from those entries (`brief.md:24`, `brief.md:221`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305, iteration 10

**Result: I could not refute the fix.** One gap that already exists on the base needs a human scope decision. It does not make any verdict worse than on the base.

## Finding

- NEEDS-HUMAN [human] — `target/src/nl_shell/gate/__init__.py:254-256`: a common root check in a **here-string** script still hides the elevation and the feed. `L <<< '[ "$(id -u)" = 0 ] || sudo ls'` and `L <<< '[[ $(id -u) != 0 ]] && sudo ls'` give `destructive`, `rejected=False` for typed input. They show neither `requests elevation` nor `forbidden stdin feed`.
  - **Contrast:** the same script in a `<<'EOF'` here-document is correctly `privileged`, rejected, with `FEED`. `L <<< '[ x ] || sudo ls'` is refused too. Bash runs the same script either way.
  - **Cause:** the walker marks the *outer* quoted word as untrusted ("quoted text holding a subscript with a substitution bash may evaluate"). `launch` then stays `None` and the script is never read. `L <<< 'PS4=x; sudo ls'` takes the same path.
  - **Why this is not `[impl]`:** the verdict is identical on the base, and the brief puts "reading any text the gate does not read today" out of scope.
  - **Decision:** accept it as residual and open a follow-up issue, or not. The residual list (`target/.oss-scanner/threat_model.md:317-320`) covers it only in general terms. Its example, `[ x =; sudo ls`, looks like malformed input and does not suggest that an everyday `id -u` guard has this effect.

## Attempts that did not refute it

- **Red→green evidence** (`target/tests/test_gate_bash_stdin.py:289`): reproduced. The test file gives 989 passed on the target and 578 failed, 411 passed on the base source, the same as `gate-logs/C4-verify.log`. The tests call the public `classify`. `assert_refused` compares the exact reason set, so a lost or an extra reason would fail.
- **Only raises** (`target/src/nl_shell/gate/rules.py:802`): I classified about 6,000 random commands on base and target, for both origins, then repeated the script cases as here-documents. No class dropped, no reason or rejection was lost, and the only new reason was `FEED`. No root input without a feed changed, apart from the intended `bash -c TEXT <<< y` form. In separate hand-made long inputs, reasons were lost only when the command allowance ran out, which `policy-gate/v1.md` documents.
- **Iteration 10, long range numbers** (`target/src/nl_shell/gate/braces.py:165`): the four required inputs are refused with `FEED`, and so are a negative and a 20-digit step. The `{a,b} -name sudo` group of "do not overreach" cases keeps its base verdict.
- **Iteration 10, real-bash comparison** (`target/tests/test_gate_bash_stdin.py:1089`): it covers 17, 18, 19, 40 and 5,000 leading zeros with every sign. It also asserts how many words the gate follows, so refusing everything would not pass.
- **Iteration 10, docs** (`target/.oss-scanner/threat_model.md:337`): the sentence "A brace list cannot hide…" is gone, and the `run{-10..10}` gap is named there and at `target/docs/design/specs/policy-gate/v1.md:371`.
- **Rule 1, own redirects** (`target/src/nl_shell/gate/parse.py:182`): tried `00<&3`, `<&03`, `<$'/dev/stdin'`, `</dev/null/../stdin`, `<>/dev/stdin`, `{x}</dev/null` and globbed targets. None removes the refusal wrongly.
- **Rules 2 to 4, trusted names** (`target/src/nl_shell/gate/rules.py:843`): tried replacing `which` and `xargs` through `BASH_CMDS`, `printf -v`, `read`, `declare -n`, `set -k`, `enable -n` and `env PATH=`. Where the gate reads the script, all are refused. Real bash does honour the `BASH_CMDS` replacement.
- **Stalls** (`target/src/nl_shell/gate/rules.py:820`): nested braces, chained wrappers, repeated `$z-exec` and 1,000-command scripts, each up to about 8 KB. None took more than 0.5 s for typed input.

## Limits of this review

- I wanted to run random scripts in real bash with a harmless stand-in for `sudo`, to find feeds that the gate misses. The session's permission check blocked that run, and I did not work around it. So the search for *missed* feeds rests on hand-picked cases, not on a broad comparison with bash.
- I did not re-run the full suite (T3). I read its log: 7,789 passed, 2 skipped.
- The brief asks for a completed security review before sign-off. This report does not replace it.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched — model-proposed Bash source, command output piped into nested Bash, and attacker-influenced redirect paths, file names, environment variables, and shell state that affect stdin or command resolution.

- No in-scope security finding. Checked that inherited stdin reaches the §5 refusal in nested launchers, split strings, and forwarding scripts, including when the walker reports unknown stdin. Reviewed the redirect and wrapper exceptions against the target’s rules for argument boundaries, command lookup, and replacement stdin. Both `typed` and `proposal` tests exercise these cases, including hidden arguments, loader settings, and `find` action boundaries. `src/nl_shell/gate/__init__.py:266`, `src/nl_shell/gate/parse.py:182`, `src/nl_shell/gate/rules.py:871`, `tests/test_gate_bash_stdin.py:730`.
- Checked that brace expansion shares the command work budget and that oversized lists and long range operands fail closed. The frozen C4 log records 989 passing tests with the patch and 578 failures with the production changes reverted. The frozen full suite records 7,789 passed and 2 skipped. Seven standalone checks also passed, covering expansion parity with Bash 5.3.9 for ordinary ranges and refusal for oversized lists and long range operands. `src/nl_shell/gate/braces.py:160`, `src/nl_shell/gate/rules.py:820`, `tests/test_gate_bash_stdin.py:1007`, `tests/test_gate_bash_stdin.py:1089`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm that the dedicated security review covers this revision before sign-off — the brief requires it for the revised hard refusal, and the supplied T2 evidence establishes the threat-model update (`brief.md:243`, `gate-logs/T2-threat-model.log:10`).
- [x] Validation — fitness-to-purpose — Decide whether the conservative refusals and documented residual feed paths are acceptable on Ubuntu 26.04 — they determine which legitimate inputs are refused and which remaining cases can still be confirmed (`docs/design/specs/policy-gate/v1.md:344`, `.oss-scanner/threat_model.md:310`).
- [x] `target/src/nl_shell/gate/__init__.py:254-256`: a common root check in a **here-string** script still hides the elevation and the feed. `L <<< '[ "$(id -u)" = 0 ] || sudo ls'` and `L <<< '[[ $(id -u) != 0 ]] && sudo ls'` give `destructive`, `rejected=False` for typed input. They show neither `requests elevation` nor `forbidden stdin feed`.
- [x] size backstop — this slice is behaving oversized: 6 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- File an issue: a here-string script with a root check (`[ "$(id -u)" = 0 ] || sudo ls`) is not read, so typed input shows neither the elevation nor the stdin feed; the here-document form is refused.
