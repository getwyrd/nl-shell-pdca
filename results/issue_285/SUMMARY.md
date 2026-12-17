# Result — issue 285 / gate-classify-text-operands

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Reviewed Ubuntu 26.04 command forms still receive an unreadable-code fallback or lack an independently supported policy decision. The last sign-off identified four separately reviewable changes after two rebuilds.
- Success criterion: Four GitHub sub-issues of #285 each have a child brief naming an independently testable public-classifier regression for C4. Together they cover reviewed `env` split strings, arithmetic and subscripted names, runtime command forwarding, and raises-only B′ partial evidence under the existing work bounds.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Decompose the tracker scope into four independently tested child briefs. Out of scope are a combined implementation in this bundle, standalone walker changes, dependency pinning, file-backed script contents, and #206's stored code and additional protected names.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: split
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.
- [x] C1 Spec — The brief is specific and falsifiable. Its acceptance cases match the tests one for one (`tests/test_gate_text_operands.py:30-184`). The open question is prior art. The brief asks for prior art to be rechecked by path on the effective base, which contains #291 and #292. `$PDCA_TARGET` holds only one squashed commit (`97d7aba pre-fix base 7269ca2e…`), so I could not rerun that history check on gate/rules.py, text_operands.py, commands.toml, gate-vectors.toml, v1.md or threat_model.md. The human should confirm that no merged or closed PR after #255/#267/#268/#281/#282 already covers these grammars. Otherwise this cycle may duplicate or conflict with that work.
- [x] T5 Judgment — The patch deliberately relaxes some existing verdicts, and one relaxation deletes an existing safety assertion. The human must accept these. (1) `"env -S sudo true"` is removed from the `test_possible_elevation` list (`tests/test_gate_commands.py`, previously asserted privileged and rejected for proposals). It is now privileged but **unrejected** for proposals, matching a direct `sudo true` (`tests/test_gate_text_operands.py:50`). (2) `__init__.py:205-209` drops the walker's "arithmetic on a value the walker cannot prove is a number" finding when the whole input is one reviewed numeric `let`/`declare -i`. That removes a proposal rejection, and the guard is tight: a single invocation, no redirects or functions, and a full-source match. (3) `sh`/`dash -c '$0' word` falls from destructive to mutating. All three follow the brief's invariant. They still lower the gate's verdict on proposal input, so sign-off should be explicit.
- [x] **New rows for name-writing builtins still leave protected names unchecked.** The new rows at `targets/ubuntu-26.04/commands.toml:699-711` (and `read`/`printf -v`) parse the name operand but only resolve subscripts (`rules.py:723-734`). As a result, `read SUDO_PROMPT`, `read 'SUDO_PROMPT[0]'`, `printf -v SUDO_PROMPT %s x` and `printf -v 'SUDO_PROMPT[0]' %s x` are `mutating`/unrejected in both origins, while `declare SUDO_PROMPT=x` rejects. This is unchanged from base and the brief defers "additional protected-name rules" to #206. I raise it because the patch now has a parsed name in hand at exactly these sites. A human should confirm the deferral is intended rather than an oversight.
- [x] external dependency: local-sockets — the sandbox denies IPv4 and Unix-domain socket creation for reader and teacher integration tests, blocking a green whole-suite T3 result
- [x] **The tracker record is missing, so the problem statement can't be checked.** My cwd has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. I couldn't check the brief's claims against the thread: "The tracker entry has no comments, and the parent notes record the maintainer's triage" (brief:31), the #205 operand-family list, and the "reserved for #285" split (brief:6). The human should confirm the thread before sign-off. Acceptance case 2 depends on it ("Cover each reviewed arithmetic/name operand family from #205"), and so does acceptance case 3.
- [x] **A prerequisite is used but not declared.** `Depends on: 292` (brief:9) is the only declaration, and `dependency-state.json` lists only `"292": {"exists": true, "state": "PLANNED"}`. But the brief also needs #291 for several things: the nested-Bash classification path, the "classification-wide work bound", and "the public verdict's budget evidence from #291" (brief:7, 10, 18, 29). #291 is reached only transitively through #292, and the driver isn't shown resolving it. On the target base, the only budget is the per-instance `remaining: int = 32768` / `spend()` in `src/nl_shell/gate/rules.py:295-307`, and I found no nested `bash -c` classification. So acceptance case 5 and every "nested Bash" assertion would be uneven if #291 isn't folded in. Either declare #291 explicitly or confirm the driver folds transitive prerequisites. Also, #292 is still `PLANNED`, so this bundle can't leave Do until #292 is accepted. The brief's "hold" clause (brief:6) covers this, but it should be stated as a blocking precondition.
- [x] **The scope is several policy changes, not one fix.** brief:12 bundles four separately reviewable policy extensions:
- [x] **The brief doesn't address a spec MUST in §4.** `docs/design/specs/policy-gate/v1.md:124-125` says: "`xargs` and `find -exec` with a non-literal inner command are at least `destructive`." Acceptance case 3 has an "established value" forwarded by `find`/`xargs` get "its direct policy outcome with the wrapper floor", which can be below `destructive`. The brief only lists updating "spec §4.1" (brief:12). Say whether §4 :122-125 is amended. If it isn't, state that `find`/`xargs` forwarding never drops below `destructive`. Also, `xargs` inner arguments come from stdin, so explain how a value is ever "established" there. Separately, §4.1 :156 currently says "The command layer does not perform executable-text interpretation (#205)". The brief should name that line as one it rewrites, so the threat-model touch check has a concrete target.
- [x] **Parts of the success criterion are open-ended and can't be checked.** "Cover each reviewed arithmetic/name operand family from #205" (brief:26) and "For each reviewed row that can forward a command word" (brief:27) don't list their cases, and neither does any file in the bundle. A reviewer can't check completeness, and C4 can only show that *some* cases go from red to green. List the concrete families (e.g. `unset -v`, `declare -i`, `let`, `((…))`, `[[ -v ]]`, `printf -v`, `read -a`…) and the forwarding rows (`sh -c`, `bash -c`, `env`, `xargs`, `find -exec*`, …) in the brief, with one literal and one unresolved case each.
- [x] **One acceptance case has unclear semantics.** For GNU `env -S`, `\_` is a space escape, so `env -S '\_true'` may produce argv `" true"` (leading space, not the command `true`) rather than `true`. The expected `mutating`/unrejected outcome (brief:25) passes either way, because an unknown command is also `mutating` "not allowlisted" (`rules.py:360-361`). That means the case doesn't show the grammar decodes `\_` correctly. Specify the expected decoded argv, or assert a reason that tells the two readings apart.
- [x] **The brief's red baseline isn't the base C4 runs on.** The reproduction (brief:11) is pinned to #204 head `57b742b…`. C4 runs on the folded base with #291 and #292, which adds bounded nested `bash -c` classification and may already change `sh -c '$0' true` or the B′ examples. The brief admits this ("verify the red outcomes on the exact effective base… and hold", brief:6), but gives no red outcomes on that base. Make Do record per-case red results on the effective SHA, and drop any case that is already green there rather than keep it as decoration.
- [x] T5 Judgment — **Decision owed:** accept one intentional relaxation and three remaining conservative gaps. (1) The patch deletes `"env -S sudo true"` from `test_possible_elevation` (`tests/test_gate_commands.py`, was ~line 332). A **proposal** `env -S sudo true` is now `privileged`, **unrejected** and goes to privileged confirmation instead of being rejected. That matches direct `sudo true` and the spec's "equivalent literal argv gets the same policy" (`v1.md:154-155`), but it lowers a proposal's outcome from rejected to confirmable. (2) Unquoted `sh -c '$0' 'sudo -i'` (word-split into a root shell) stays `destructive`, **unrejected**, under decision B. This is not a regression (the pre-fix tree is identical), but B′ does not catch it. (3) Arithmetic writes outside the numeric grammar, such as typed `let 'SUDO_PROMPT=x'`, `let 'y,SUDO_PROMPT=1'`, `let 'x=(SUDO_PROMPT=1)'` and `declare -i 'n=x,SUDO_PROMPT=1'`, rise to `destructive` but stay **unrejected** without the protected-name reason. The spec scopes this to "the reviewed numeric assignment grammar" (`v1.md:208`), and these forms were weaker before the patch (`mutating`/`session-altering`). This matters because typed input has no parse-refusal rejection as a backstop. Decide whether (2) and (3) belong to #206 or a follow-up, or must block.
- [x] **B′ only covers the `bash` grammar.** `shell_text` applies `immediate_argv` only when `grammar == "bash"` (`src/nl_shell/gate/rules.py:772`). So these proposals stay `destructive` and unrejected, although the established command identity is `sudo -i`:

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
