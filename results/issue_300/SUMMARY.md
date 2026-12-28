# Result — issue 300 / gate-runtime-command-forwarding

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Reviewed shell forwarding stays opaque even when runtime argv is known. The earlier #285 attempt dropped the unreadable-code reason when the discarded zero slot could change argv cardinality and when a batched find terminator was mistaken for a forwarded word. On `931247c` the opacity is committed in three places: the text effect calls `code()` for every `-c` value (`src/nl_shell/gate/rules.py:498-501`), `code()` applies the unreadable-code floor (`:448-450`), and the clean Bash route accepts only an exact argv with no positional arguments (`:619-642`). The find action parser already leaves a batched `+` out of the argv it dispatches (`:656-667`), so the batched-find case below guards against bringing a terminator back into argv. It is not a defect on `main`.
- Success criterion: `tests/test_gate_runtime_forwarding.py` proves that reviewed `sh` and `dash -c`, clean Bash `-c`, and proven literal Bash stdin assess the effective argv at the wrapper floor. The concrete cases below cover the command-string boundary, positional field counts, find and xargs provenance, direct policy reasons and rejection, stored-code opacity and shared work limits. Unproved effective argv retains at least `destructive` and `runs code the gate cannot read` (decision B), including when the wrapper is already destructive.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The reviewed positional grammar below, its `find` and `xargs` boundaries, corresponding vectors, and documentation for those boundaries only. In §4.1 define positions by proven runtime argv and state when cardinality or filename/stdin-derived uncertainty keeps decision B. Preserve the §4 nonliteral-inner-command floor. In the threat model’s command-layer guarantee, state that filename and stdin words remain unresolved and that a find terminator supplies no forwarded word. Out of scope are file-backed code, other positional grammars and interpreter modes, new stored-code rules, and B′. Read the script text through the pinned walker's published words and parts; do not re-lex it. This is v1 work: §4 already requires these wrappers to be classed by their inner command, and §4.1 lists the remaining command-text grammars as pending (`docs/design/specs/policy-gate/v1.md:122-125,186-187`). Update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) in the same PR if its description of the gate changes, as `AGENTS.md` (Docs currency) requires. ADRs are not edited and the walker pin does not change (ADR-0029).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (942 of 2968 failed), green with it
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

Review issue #300’s runtime forwarding policy for sh, dash, and clean Bash, including when find or xargs supplies arguments and when uncertain argv must retain the unreadable-code floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The reviewed forms, direct verdicts, and opaque cases distinguish a proved command from unresolved runtime argv, including when both cases have the same wrapper floor. `brief.md:23`, `docs/design/specs/policy-gate/v1.md:230`. |
| C2 Reproduction (red pre-fix) | PASS | The frozen run records assertion failures for both origins because the folded base classed the forwarded `true` as destructive and the direct command as mutating. `tests/test_gate_runtime_forwarding.py:73`, `gate-logs/C4-verify.log:119`, `gate-logs/C4-verify.log:375`. |
| C3 Change | PASS | The patch delivers the reviewed `-c` and literal-stdin forms and tests both the proved and uncertain cases, including find’s batch terminator and xargs’s unresolved input. `tests/test_gate_runtime_forwarding.py:363`, `tests/test_gate_runtime_forwarding.py:424`, `tests/test_gate_runtime_forwarding.py:492`. |
| C4 Verification (red→green) | PASS | The frozen log shows 942 assertion failures with the production change reverted and all 2,968 tests passing with it. Local pytest stopped at collection because `bashwalker` was unavailable. `gate-logs/C4-verify.log:53`, `gate-logs/C4-verify.log:29308`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve loading of existing v1 command policies when positional stdin forwarding is unspecified. The prior decoder accepted the previous Ubuntu policy and the patched decoder rejects it as `invalid literal stdin fields`, so classification with that policy fails closed for every command. `src/nl_shell/gate/rules.py:198`, `src/nl_shell/gate/rules.py:286`. |
| T1 Structure | PASS | The shell walk supplies evidence and the command rules assess forwarded argv using the same walker and command allowances as siblings. `src/nl_shell/gate/__init__.py:240`, `src/nl_shell/gate/rules.py:831`, `tests/test_gate_runtime_forwarding.py:851`. |
| T2 Shape | PASS | The changed security paths have corresponding spec, architecture, and threat-model updates. The docs describe argv provenance, the opacity floor, and the known live-session limits. `.oss-scanner/threat_model.md:261`, `docs/design/architecture/08-crosscutting-concepts.md:82`, `gate-logs/T2-threat-model.log:10`. |
| T3 Runtime | PASS | The frozen full suite passed 5,511 tests with two skips. The passing suite includes the dependency-pin checks and both forwarded work-budget checks. `gate-logs/T3-suite.log:98`, `tests/test_bashwalker_pin.py:28`, `tests/test_gate_runtime_forwarding.py:835`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish. The separate host docs gate passed, and immutability, checker tests, links, and the ADR index passed locally. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:20`. |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art search covered every changed path, including the architecture document, so conflicting merged or rejected work can be identified. The brief records path groups and a negative closed-PR search, and the supplied single-commit target cannot corroborate that search. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the reviewed Ubuntu 26.04 launchers and the user-facing confirmation changes are acceptable, including the deliberately narrow stdin case and the live-session assumptions tracked in #192. `docs/design/specs/policy-gate/v1.md:222`, `.oss-scanner/threat_model.md:276`. |

The applied patch matches the supplied diff in the disposable target. On this host, `/usr/bin/sh` resolved to dash, both shells forwarded a harmless `printf` command, and clean Bash’s positional stdin form exited successfully with `/usr/bin/true`. These probes checked shell behavior. The frozen pytest logs supply the classifier evidence. The local dependency download hit a DNS error, and the escalated retry could not run because the approval request failed.

The local policy check exercised the decoder definitions on the base and patched Ubuntu TOML. Both matching pairs accepted 152 command names. The patched decoder rejected the prior policy before the command table could load.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: runtime command forwarding (round 4)

**Result: I tried to refute the fix and could not.** No input lost a rejection or landed below the class of the command it runs, apart from the harmless `.` case below. No finding needs a human.

## Evidence

- **The red→green proof reproduces.** `tests/test_gate_runtime_forwarding.py` gives 2968 passed on `$PDCA_TARGET`, and 942 failed / 2026 passed on an export of its HEAD (`e1aaade`, the pre-fix base). This matches `gate-logs/C4-verify.log`. The failures are assertion failures, not import or collection errors. The tests call the public `gate.classify`, not a copy of it.
- **The 2026 tests that pass before the fix are preservation guards.** They are not proof of the new behaviour. The brief says the same about the #285 cases.

## Finding, minor (no action needed to accept)

- `src/nl_shell/gate/rules.py:637`: forwarded `.`/`source` with no file operand loses the unreadable-code reason that the direct command keeps.
  - `sh -c '"$@"' _ . --help` is `destructive` without `runs code the gate cannot read`; direct `. --help` has it.
  - `sh -c '"$@"' _ .` and `_ . --` are `session-altering`; the base gives `destructive` with the reason.
  - This departs from the literal text of `docs/design/specs/policy-gate/v1.md:298` ("Forwarded stored code … keeps it as well").
  - I found no spelling that also runs code. dash and bash 5.3 both refuse `. --help` and `. -x`. The forms that do source a file (`. x`, `. -- -x`, `. -`, `. -p /x f`, `find … _ . {}`) all keep the reason.

## Refutation attempts that failed

- **Text the parser hides** (`src/nl_shell/gate/parse.py:272`, `:302`). I classified all 1,600 or so two-piece spellings of the discarded slot, built from about 40 quotes, escapes, blanks, redirect operators, here-doc openers, globs, braces and control characters. I read through the accepted ones and found none where bash would run a different word. An oversized descriptor (`99999999999999999999>/dev/null`), which bash reads as a word, stays opaque and rejected.
- **dash and bash reading the script differently** (`rules.py:355`). dash 0.5.12 does not support `$'…'`, so `$0 $'\' ; rm -r x ; : '\'''` is one argument to bash but three commands to dash. The gate treats `$'…'` and `$"…"` in the script as non-literal, so the floor stays.
- **Forwarded against direct.** I compared about 100,000 classifications: every command name in the policy, 33 argument tails, five stdin/redirect contexts, both origins, `sh` and the clean launcher. Besides `.`/`source`, the differences are:
  - command words that are not literal, which keep the floor;
  - `declare<<<x`, where the direct form is a syntax error to the parser;
  - `time`, which is a reserved word when direct but a program when forwarded;
  - a different reason, not a lower class, for operands that mention `PATH`.
- **Changing what a bare `sh` runs** (`parse.py:449`). `BASH_CMDS[sh]=/x` does redirect a bare `sh` in bash 5.3, and `may_change_path` does not name it. Every spelling I tried (assignment, `declare`, `read`, `printf -v`, `wait -p`, `${…:=}`) still keeps the floor. So do `BASH_ALIASES`, `hash -p`, `enable -n`, `read {P,Q}ATH`, `read "$v"` and `((PATH=1))`.
- **`xargs` and `find`.** Abbreviated long options (`--process-slot=PATH`), an empty or repeated `-I`, `-I` with `-n1`, a marker equal to the shell name, embedded braces and a second action after the terminator all keep the floor or the inner refusal.
- **History expansion** (`sh -c '"$@"' !! true`). `src/nl_shell/session.py:175` turns it off, so `!!` is one ordinary argument.

## Limit of this review

- I did not run a wider random comparison against real shells: this session's permission check blocked executing randomly generated command lines. The slot enumeration above is classification only, judged by reading. The shipped comparison test (`tests/test_gate_runtime_forwarding.py:755`) did run and pass here. It covers `-c` through `sh`, `dash`, the launcher, `xargs` and `find … \;`, but not `find … +` or the launcher's stdin form.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched — model-proposed command and script text, command output read by `xargs`, file names enumerated by `find`, and shell state and environment affecting command lookup and startup.

- NEEDS-HUMAN [impl] — High (coverage of privileged-step classification), `tests/test_gate_runtime_forwarding.py:751`. The real-shell comparison gives `xargs` only empty stdin and never enables replacement mode. The replacement tests at `tests/test_gate_runtime_forwarding.py:468` check the classifier alone. Command output controlled by an attacker can supply the discarded `$0` slot, whose cardinality determines which word becomes the executable. A harmless runtime check is to pipe `one two\n` into `xargs -I@SLOT@ dash -c 'printf "slot=<%s>\narg=<%s>\n" "$0" "$1"' @SLOT@ fixed`. It reports one slot containing `one two` followed by `fixed`. Add that populated-input case to the runtime comparison and assert the slot and the following argument separately.

The source review found no confirmed implementation regression. The frozen C4 and T3 results passed. The review checked the source coverage guards, command lookup and loader guards, `find` terminators, sudo refusals, and shared work limits.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Preserve loading of existing v1 command policies when positional stdin forwarding is unspecified. The prior decoder accepted the previous Ubuntu policy and the patched decoder rejects it as `invalid literal stdin fields`, so classification with that policy fails closed for every command. `src/nl_shell/gate/rules.py:198`, `src/nl_shell/gate/rules.py:286`.
- [x] T5 Judgment — Confirm the prior-art search covered every changed path, including the architecture document, so conflicting merged or rejected work can be identified. The brief records path groups and a negative closed-PR search, and the supplied single-commit target cannot corroborate that search. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`.
- [x] Validation — fitness-to-purpose — Confirm the reviewed Ubuntu 26.04 launchers and the user-facing confirmation changes are acceptable, including the deliberately narrow stdin case and the live-session assumptions tracked in #192. `docs/design/specs/policy-gate/v1.md:222`, `.oss-scanner/threat_model.md:276`.
- [x] High (coverage of privileged-step classification), `tests/test_gate_runtime_forwarding.py:751`. The real-shell comparison gives `xargs` only empty stdin and never enables replacement mode. The replacement tests at `tests/test_gate_runtime_forwarding.py:468` check the classifier alone. Command output controlled by an attacker can supply the discarded `$0` slot, whose cardinality determines which word becomes the executable. A harmless runtime check is to pipe `one two\n` into `xargs -I@SLOT@ dash -c 'printf "slot=<%s>\narg=<%s>\n" "$0" "$1"' @SLOT@ fixed`. It reports one slot containing `one two` followed by `fixed`. Add that populated-input case to the runtime comparison and assert the slot and the following argument separately.
- [x] Confirm which issue this brief serves. The review is for #301, while `brief.md:19` links to #300 and `brief.md:10–11` treats #301 as a separate overlapping child. The supplied workspace has neither `notes.json` nor `sources/`, so the tracker match and the parent sign-off claimed at `brief.md:36` cannot be verified. Supply the tracker snapshot for the intended issue before carrying these acceptance cases forward.
- [x] Pin the defect to where the target commits to opacity. `brief.md:4` points at the scanner and find action parser, but `src/nl_shell/gate/rules.py:656–667` already excludes the batched `+` from the dispatched argv. The text effect calls `code()` unconditionally (`rules.py:498–501`), and `code()` applies the opaque floor (`rules.py:448–450`). The clean Bash path separately requires an exact argv shape (`rules.py:623–636`). Name those proof boundaries in the defect statement and describe the batched-find case as a guard against reintroducing a terminator into argv.
- [x] Specify the opacity assertion for the privileged Bash stdin case. `brief.md:26` requires opacity when stdin preservation is unproved, while `brief.md:31` groups the Bash stdin case with feed refusals that survive dropping opacity. The current proof accepts `/usr/bin/true` as the reviewed external leaf (`targets/ubuntu-26.04/commands.toml:407–415`), and `src/nl_shell/gate/__init__.py:187–191` records opacity on failed proof while continuing to assess independent refusals. State explicitly whether the Bash stdin case must report both `runs code the gate cannot read` and `forbidden stdin feed` in both origins.
- [x] Define which shell invocations may use the new proof. `brief.md:25–26` checks script shape and argument positions, but the selected policy shares one row across `sh`, `dash`, `zsh`, `ksh`, `fish` and `static-sh` (`targets/ubuntu-26.04/commands.toml:417–425`), and lookup uses the basename (`src/nl_shell/gate/rules.py:383–386`). A rule attached to that row could pass the named positives while broadening eligibility to other shells or unreviewed paths. Specify the executable boundary and add opacity controls for an excluded shell and an unreviewed path.
- [x] Make #295’s role in the test base explicit. `brief.md:11,32` expects #295 on the folded base and ties an acceptance case to its environment rule. `brief.md:9–10` declares it only as a conflict, and `dependency-state.json:1–12` verifies only #291 and #292. The declared repo and `main` resolve at `931247c` and contain both of those merges. Declare the required folded-base relationship for #295 or spell out how the acceptance case runs when that wave is absent.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm prior-art coverage includes the changed architecture path and closed or rejected work. The brief records searches by affected gate, target, spec, threat-model, and test paths, and the review target contains one snapshot commit (`brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`).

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
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Add a populated-stdin `xargs -I` case to the real-shell forwarding test (`tests/test_gate_runtime_forwarding.py:751`); a manual probe at sign-off behaved as the gate assumes.
- `<<<$ sudo true` is `mutating` and not rejected with or without #300 (bashwalker 0.2.1 swallows the next word into the redirect); file an issue and report upstream.
