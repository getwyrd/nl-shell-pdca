# Result — issue 299 / gate-arithmetic-and-names

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Pinned bashwalker 0.2.1 marks `let 'n=1+2'` and `declare -i 'n=1+2'` untrusted. It already distinguishes `test -v 'a[1]'` from `test -v 'a[$v]'`, but marks expression-index cases such as `declare 'a[1+2]=x'` and `unset -v 'a[1+2]'` untrusted. On `7269ca2`, the gate consumes these findings at `src/nl_shell/gate/__init__.py:197-213`.
- Success criterion: Pending a Plan decision. The proposed literal-acceptance criterion is for `tests/test_gate_arithmetic_names.py` to distinguish reviewed numeric-only `let` operands and reviewed constant-index name operands from unresolved forms while retaining every unrelated walker finding and direct §3 and §5 decision. Preserve proposal refusal of integer-attribute declarations while the later arithmetic effects of the persistent attribute remain unmodelled. No acceptance criterion is approved for Do on the current pin.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Hold the existing arithmetic and subscripted-name slice for scope confirmation. A candidate literal subset is one plain `name=decimal-expression` `let` operand with decimal literals and constant arithmetic only, plus constant numeric indexes in approved name positions. Exclude compound updates, names on the right, non-decimal bases, dollar or other expansions, indexed writes via `let`, and multiple `let` operands from literal acceptance. Preserve refusal of integer-attribute forms. New generic tracking of builtin destinations, new protected names, standalone arithmetic, `[[ -v ]]`, stored code and #206 remain outside this revision.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: wontfix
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

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (wontfix), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'wontfix' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Confirm the close disposition 'wontfix' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.
- [ ] **The invariant cannot be met with the facts the walker publishes.** The brief says "Evidence for one reviewed arithmetic operand cannot discharge unrelated walker findings". All arithmetic causes collapse into one string, "arithmetic on a value the walker cannot prove is a number", set once per input with no operand or location (`core.py:3339-3340`) and de-duplicated (`core.py:1531-1534`). So `let 'n=1+2'` and `let 'n=1+2'; echo $((X))` give the gate the same finding. To discharge one and keep the other, the gate must either re-walk the tree itself (against ADR-0029:36-40, where bashwalker owns untrusted-input detection) or the walker must change. A walker change is a second repository, a release and a pin bump, which ADR-0029:42-46 says is "its own change" with a corpus verdict diff. The brief must pick the mechanism, or declare the walker change as a prerequisite. `bashwalker-work-count` under External dependencies does not say what it supplies or whether it exists.
- [ ] **Dropping the refusal for `-i` opens a hole the brief does not mention.** The walker rejects every `-i` declaration whatever its value (`core.py:4334-4336`; the rule comment at `core.py:3783-3787` says this is deliberate). The integer attribute persists, so bash evaluates later writes to that name as arithmetic, including subscripts that run commands. In `declare -i n=1+2; read n`, the `-i` finding is the only thing that flags the input: `read n` is trusted by itself (`core.py:4229-4237`). Across commands, a later `read n` or `n=$X` on the session has no finding either, and §7 (spec v1.md:240-259) does not track integer attributes. "Retain their ordinary builtin policy and no unreadable-code reason" therefore turns a rejected proposal into a confirmable one with an unguarded delayed evaluation. The brief needs a rule for this, or should keep `-i` opaque and limit acceptance to `let`.
- [ ] **The subscript half of the defect is mostly already fixed on this target.** The brief says the gate "lacks a policy distinction between known and unresolved subscripted names". Walker 0.2.1 already makes that distinction for `test`/`[ -v`, `unset`, `read`, `printf -v`, `mapfile`, `getopts`, `wait` and declarations (`core.py:4164-4169`, `4215-4237`, `4352`). `test -v 'a[1]'` should already carry no unreadable-code reason, and `test -v 'a[$v]'` should already be refused. The proposed pair would pass with the production hunks reversed, so it is not red→green. By reading the code, the real gap is narrower: literal non-digit index expressions in `unset` and declaration operands (`declare 'a[1+2]=x'`, `unset 'a[1+2]'`), which are refused by `_NUMBER_SUBSCRIPT` (`core.py:2712-2714`, `2749-2750`, `2794-2797`). The brief should name these as the failing cases, or drop the subscript half.
- [ ] **A second change is hidden in the word "retain".** "Proved writes to existing session or protected names retain the corresponding assignment reason". For `printf -v PATH x`, `read IFS`, `mapfile PATH`, `getopts ab PATH`, `wait -p PATH` and `let PATH=1` there is no assignment reason to retain. `_assignments` reads only `layer.assignments` (`gate/__init__.py:227-242`), and builtin destinations and `let` targets are not recorded there. This is new write tracking for those builtins, a fix of its own that does not depend on arithmetic acceptance. Split it out, or state it as a second defect with its own red cases. "Protected names" is also undefined: `commands.toml:4` `forbidden_names` holds only the two `SUDO_*` names, the walker has separate code, mode, fd and integer variable lists, and spec §4.1 (v1.md:156-157) assigns protected-name analysis to #206.
- [ ] **The success criterion cannot be falsified in several places.** (a) "Include plain and compound arithmetic assignment or keep an unsupported form explicitly opaque" lets either outcome pass. Compound forms (`n+=1`, `n++`) also read the old value of `n`, which bash evaluates recursively, so they are not "proved literal". The brief should say they stay refused. (b) "Proved integer expressions" has no grammar. It should say whether names on the right-hand side, `$`, bases (`16#ff`), indexes on the left and several `let` operands are accepted. (c) "At least decision B" is not defined in the spec or ADR-0013 as read here (only decision C appears, spec v1.md:131). State the expected class and `rejected` value for each origin.
- [ ] **The brief does not acknowledge that it loosens a normative rule.** Spec §1.2 (v1.md:63-67) says any input bashwalker marks untrusted is at least `mutating` and unparseable, and v1.md:293 says lowering a class or removing a §2–§5 rule requires v2. Letting the gate overrule a walker finding turns rejected proposals into accepted ones. "Update spec" does not say whether this is a v1 change, a v2 change or an ADR, and a human should decide that before Do. ADR-0015, cited in the invariant, is the sudo ADR and does not support this.
- [ ] **The base and citations do not resolve on the target provided.** The brief cites `gate/__init__.py:265-280` on `7269ca2`, but the file here ends at line 263. `commands.toml:661-664` is the `mapfile`/`readarray` row; the declaration row is at 649-652. `rules.py:612-613` is option-value scanning, and declaration handling is at `rules.py:522-523`. The brief also names "`main`" as the branch, but relies on a "folded base" and "saved integration base" that include open PRs #293 and #294, with no `Depends on` or `Stacks on` line. Declare the real base, or re-cite against `main`.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: discontinued
- Iteration delta (if iterating): Discontinued on the maintainer's instruction during the Plan session for #295 and #305. No reason was given there. The brief was still pending a Plan decision, with no success criterion approved for Do.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
