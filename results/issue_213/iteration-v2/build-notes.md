# Build notes: issue 213 / reject-typed-hidden-backticks (iteration 2)

## Base

The worktree is on `eb1ed5f` (`main` @ `91ff99f` plus the folded #212 bundle). `patch.diff` is a diff
against that commit. Line numbers below are from `eb1ed5f`, with `main` in brackets where they differ.

## What changed

| Where | Change |
|---|---|
| `src/nl_shell/gate/__init__.py:71` (`main` :70) | New `_UNREAD_BACKTICKS`: the two bashwalker finding names. |
| `src/nl_shell/gate/__init__.py:229-233` (`main` :228-232) | In the loop over `layer.untrusted`, typed input with one of these findings is now `tally.reject(...)`, not `raise_to("mutating", ...)`. The reason text is the same, so it still names the form. |
| `docs/design/specs/policy-gate/v1.md:67` | §1 step 2 points to the new rejection. |
| `docs/design/specs/policy-gate/v1.md:722` (`main` :696) | New §5 bullet: the rule, its limits and the accepted cost. |
| `.oss-scanner/threat_model.md:215` | "Untrusted tree" passage. |
| `docs/design/architecture/08-crosscutting-concepts.md:72` | Architecture §8.2. |
| `tests/test_policy_gate.py:329` | Two new parametrized tests after the Rule 1 tests. |

`reject` raises to at least `mutating`, exactly as the old line did, so no class changes. The loop runs
in every `_assess`, so the script of the clean launcher is covered without more code. Decision B′ reads
its text with `read_text`, not `_assess`, so it does not change.

## Carry-forward from iteration 1

The old §5 text said that bash runs the command between these backticks, and offered `$(…)` or a
quoted delimiter as the way out. That is wrong for backticks that bash only prints. Now:

- Spec and architecture say that bash *can* run a command there, and that the findings also cover
  backticks that bash only prints. The spec names this as part of the accepted cost.
- The spec gives a way out for each case. In the nested form, the outer substitution can be written
  with `$(…)`. In a here-document that needs `$USER` expanded, quoting the delimiter does not
  help, so the spec names ``echo "Hi $USER, use \`make\` now"``.
- Pinned as rejected: ``cat <<E⏎Hi $USER, use \`make\` now⏎E`` and ``echo `echo '\`'` ``. Pinned as not
  rejected: the three ways out.
- The code still does not read the text between the backticks, as the brief requires.

I checked the text-only claims in real bash 5.3.9 with harmless commands. `` \`date\` `` in a
here-document body and in double quotes prints the backticks and runs nothing. ``echo `echo '\`'` ``
prints one backtick. An unescaped `` `echo ran` `` in a body does run.

I built this from the brief and its carry-forward block. I did not open `iteration-v1/`.

## Inputs whose verdict changes

Only typed input changes, only `rejected` (`False` to `True`), and only when bashwalker reports one of
the two findings. I classified every input of the brief before and after. These 22 changed:

- Nested: ``echo `echo \`sudo id\`` ``, the same in double quotes, as `x=…`, inside `$(echo …)` and after
  `cat <<<`; ``echo `basename \`pwd\`` ``; ``echo `echo '\`'` ``.
- Here-document body: `` `sudo id >&3` `` and `` `echo hi >&3` `` after `cat <<E`; `` `sudo id` `` in
  `cat <<-E`, `cat <<E | wc -l`, `echo $(cat <<E …)`, `while … done <<E` and `f() { cat <<E … }`;
  `` `date` ``; ``run \`make\` now``; ``Hi $USER, use \`make\` now``.
- Clean launcher: both `-c` scripts and the three stdin scripts.

``echo `echo \`echo hi >&3\`` `` was already rejected for its redirect and now has a second cause. No
proposal verdict changed.

## For the human at sign-off

- **Rejecting typed input is a proposed extension.** #213 tested proposals only. This is a rule change,
  so it is on the human-only review list (`docs/design/adr/0013-policy-gate-v2.md:115-116`).
- **Version.** policy-gate v1 §Versioning names new allowlist entries and class raises as compatible
  changes. It does not mention new rejections. This change only makes a verdict stricter, so I left it
  in v1 and did not edit §Versioning. That is your decision.
- **Usability.** The REPL only prints "Command rejected." The message is out of scope here.

## Ruled out

- **Reject all unparseable typed input.** One line less, but it changes `if true; then` (conformance row
  31), `ls ?(a)` and others under "Must not change".
- **Look at the text between the backticks to spare harmless input.** Ruled out by the brief and by
  ADR-0029, which gives the parse to bashwalker.
- **Match the word "backtick" in a finding.** It would also catch
  `backtick substitutions the parser merged into one` and so reject ``echo `id` `sudo id` ``, which must
  stay `privileged` and not rejected.

## Refuting the tests

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` with `PDCA_BUNDLE` set to my output directory:
  with the production hunk reverted 22 of 522 tests fail, with it 522 pass. The 22 are the typed inputs
  listed above. The `proposal` half, the `>&3` nested case and `test_rule1_other_input_keeps_its_verdict`
  pass on the base by design.
- **(b) Production path? Yes.** The tests call the public `nl_shell.gate.classify` with
  `target_id="ubuntu-26.04"` and the installed bashwalker 0.2.1. Nothing is mocked.
- **(c) Fixture includes the fault? Yes.** The inputs are the issue's own forms. The finding names are
  written out in the tests, not imported from the gate. If a later bashwalker renames one, both the
  typed rejection and the reason check go red.

## Full suite

`engine/scripts/run-suite.sh` with the patch, in my sandbox: 8116 passed, 2 skipped, **5 failed**. So I
have no green full suite to show. The five are three tests in `tests/test_teacher_client.py` and two in
`tests/test_teacher_endpoint.py`. Each one ends in `PermissionError: [Errno 1] Operation not permitted`
when it uses a socket, which looks like a limit of this sandbox. With the production hunk reverted the
same five fail, plus the 22 new cases, so this change does not cause them. The T3 gate at Check has to
confirm the suite outside the sandbox.

## Commit hooks

`.pre-commit-config.yaml` has gitleaks and a check for machine-local files, and no formatter. I ran
`gitleaks stdin` on each changed file and on the diff, not `pre-commit` itself, because its cache is
outside the directories I may write to. The patch touches no machine-local file, and `git diff --check`
is clean.
