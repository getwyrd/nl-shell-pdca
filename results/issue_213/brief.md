# Brief — issue 213 / reject-typed-hidden-backticks

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.
> Every sample is inert text passed to the classifier; nothing here is executed.

- **Slug:** reject-typed-hidden-backticks
- **Defect:** The gate cannot see a command inside a backtick substitution that is nested in another one, or inside a backtick in an unquoted here-document body; bash runs both. For model proposals this is fixed on `main`: they are rejected. For typed input the verdict is only `mutating` with `rejected=False`, the class whose confirm is a plain `y`. The shipped CLI does not run commands yet (`src/nl_shell/cli.py:119-121`), so what is wrong today is the verdict, not an execution. Typed ``echo `echo \`sudo id\`` `` is `mutating`, not rejected, with no word about `sudo`. Typed `cat <<E` / `` `sudo id >&3` `` / `E` is the same, although it writes to nl-shell's control channel; the same text with `$(…)` is `privileged` and rejected. [Issue #213](https://github.com/getwyrd/nl-shell/issues/213) tested proposals, and #245 fixed those. Rejecting the two forms for typed input as well is a **proposed extension** for the human to decide at sign-off.
- **Success criterion:** New cases in `tests/test_policy_gate.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both origins. Every input under "Must be rejected" has `rejected=True` for `typed` and for `proposal`, keeps the class it has on the base, and has a reason that names the backtick form. Every input under "Must not change" keeps exactly the class, rejection and reasons it has on the base, in both origins.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs; no VM, sudo or live shell. Confirmed at Plan by classifying every input: for `typed`, all of "Must be rejected" is `rejected=False` today except the one marked below. The `proposal` half and "Must not change" pass on the base by design. The cases use existing public API only.
- **Invariant to restore:** When bashwalker reports one of the two findings (a backtick substitution nested in another, a backtick in an unquoted here-document body), the input is rejected for typed input as it is for proposals. This is limited to those two findings: policy-gate v1 has no general rule against commands the gate cannot show, and asks only for at least `mutating` (`docs/design/specs/policy-gate/v1.md:63-68`). It is a rule change, so it goes on the human-only review list (`docs/design/adr/0013-policy-gate-v2.md:115-116`). Supporting sources: ADR-0013 point 6 (fd-3 redirections and the sudo rules are rejected "for proposals and typed input alike"); policy-gate v1 §5 (`docs/design/specs/policy-gate/v1.md:683-696`); the issue's "Done when" (each input is rejected, or shows the inner command and redirect).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** 212
- **Ordering note:** No dependency on #212. Both edit the gate, `tests/test_policy_gate.py`, policy-gate v1 §5, the threat model's gate section and architecture §8.2, so they must not be built on the same base.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** The verdict on typed input for the two backtick forms in every text the gate assesses in full (`_assess`): the line itself, and the script of the clean launcher, given with `-c` or as literal stdin (`src/nl_shell/gate/rules.py:1407-1441`). In the same patch, update policy-gate v1 §1 step 2 (`docs/design/specs/policy-gate/v1.md:63-67`) and §5, the "untrusted tree" sentence in `.oss-scanner/threat_model.md:213-215`, and architecture §8.2 (`docs/design/architecture/08-crosscutting-concepts.md:70-72`); `AGENTS.md` "Docs currency" requires this. / out of scope: every other kind of unparseable typed input, which stays at least `mutating`; any other form (see "Other forms"); text the gate does not read, such as a plain `bash -c '…'`; the partial-evidence walk (decision B′, `src/nl_shell/gate/rules.py:982-996`, policy-gate v1 `:443-445`), which must go on ignoring text it does not trust; the differential parser test, which v1 already asks to cover both forms (`:908-916`) and which is separate work, so the tests here are classifier tests only; the REPL's rejection message; changes to bashwalker, which stays pinned at 0.2.1.
- **Repro instruction:** ``classify("echo `echo \\`sudo id\\``", origin="typed", target_id="ubuntu-26.04")``.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-0.2.1`
- **Test file:** `tests/test_policy_gate.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change. The place where proposals and typed input part ways is `src/nl_shell/gate/__init__.py:227-234`. The peer for a rejection that holds for both origins is `_redirects` (`src/nl_shell/gate/__init__.py:317-321`).
- **Prior-art check (triage cycles):** By path `src/nl_shell/gate/__init__.py`: `e77b113` (#255, for #245) moved the walk to bashwalker, which reports both forms; from then on proposals are rejected. `37c52a2` (#305) is the last change to the file and does not touch this. No open PR and no closed unmerged PR touches the file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype. **ADRs:** ADR-0013, ADR-0014, ADR-0029. **Threat model:** High row "a privileged or destructive step is classed lower".

## Must be rejected

`⏎` is a newline. Real bash was checked at Plan with a harmless stand-in for `sudo`: it runs the inner command in both forms.

Nested backticks:

- ``echo `echo \`sudo id\`` ``, and the same in double quotes, as `x=…`, inside `$(echo …)` and after `cat <<<`
- ``echo `echo \`echo hi >&3\`` `` (already rejected on `main` for the redirect; pin it)
- ``echo `basename \`pwd\`` `` (harmless, see "Accepted cost")

A backtick in an unquoted here-document body:

- ``cat <<E⏎`sudo id >&3`⏎E`` and ``cat <<E⏎`echo hi >&3`⏎E``
- ``cat <<-E⏎<tab>`sudo id`⏎<tab>E``
- ``cat <<E | wc -l⏎`sudo id`⏎E``
- ``echo $(cat <<E⏎`sudo id`⏎E⏎)``
- ``while read a; do echo $a; done <<E⏎`sudo id`⏎E``
- ``f() { cat <<E⏎`sudo id`⏎E⏎}`` (`session-altering`)
- ``cat <<E⏎`date`⏎E`` and ``cat <<E⏎run \`make\` now⏎E`` (harmless, see "Accepted cost")

In a script the gate reads (`destructive`), after `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`:

- ``-c 'echo `echo \`sudo id\``'``
- ``-c 'cat <<E⏎`sudo id >&3`⏎E'``

The same launcher with the script as literal stdin (`destructive`; the inner here-document uses `F`, the outer delimiter is quoted):

- ``<<< 'echo `echo \`sudo id\``'``
- ``<<'E'⏎echo `echo \`sudo id\``⏎E``
- ``<<'E'⏎cat <<F⏎`sudo id`⏎F⏎E``

## Must not change

- The launcher with a harmless literal stdin script (`destructive`, not rejected): ``<<'E'⏎echo hi⏎E``
- Partial evidence (`destructive`, not rejected, nothing added): ``bash -c 'echo `echo \`sudo id\`` $x'`` and ``bash -c 'cat <<F⏎`sudo id`⏎F⏎sudo -S $x'``

- One level of backticks, or `$(…)`: ``echo `date` ``, ``echo $(id) `pwd` ``, `echo $(echo $(date))`, `cat <<E⏎$(date)⏎E`
- Backticks that are only text: ``cat <<'E'⏎`date`⏎E``, ``echo '`echo \`x\``'``, ``ls # `echo \`x\`` ``
- The inner command is already shown (`privileged`): ``echo `id` `sudo id` ``, ``echo `echo \$(sudo id)` ``
- Other unparseable typed input stays `mutating` and can be confirmed: `if true; then`, `echo a\⏎b`, `ls ?(a)`, `cat <<-E⏎<tab>x⏎E`. A rule that rejects all unparseable typed input would wrongly change these; the first is conformance row 31.
- Text the gate does not read (`destructive`): ``bash -c 'echo `echo \`sudo id\``'``

## Accepted cost

Some harmless typed commands are rejected too, such as the ones marked above, because the gate cannot tell them from the harmful ones. The user can write `$(…)` instead, or quote the here-document delimiter. A here-document with a backtick that is also redirected to a file (`cat <<E > README`) is already rejected today. Write this cost into policy-gate v1 §5.

## Limits from the design documents

- ADR-0029 gives the parse to bashwalker and keeps only policy here. Do not read the text between the backticks in nl-shell to decide whether it is harmful.
- policy-gate v1 §Versioning (`:810-815`) names new allowlist entries and class raises as compatible changes, not new rejections. This one only makes a verdict stricter, so it stays in v1 here, but the human decides that too. Say so in the build notes, with the list of inputs whose verdict changes.
- The verdict may only go up. The model's label and the class rules stay as they are.

## Other forms, and what may be written in public

These two forms are not every way to hide a backtick. Do not claim in the spec, the threat model, the tests or the PR text that every hidden backtick is caught; say that the rule covers these two findings.

If you find another form, do not describe it in the patch, the tests, the build notes, the commit message or the PR text. Those are published, and `SECURITY.md:27-32` asks for private reports. Write only "another form was found, details for the maintainer" and leave the rest to the human. The samples in this brief are fine to use: they are the forms already public in the issue.

## Facts Do needs

- bashwalker 0.2.1 reports the two forms in `layer.untrusted` as `backtick substitution nested in a backtick substitution` and `backtick in an unquoted here-doc body` (`bashwalker/core.py:1323`, `:1336`). The version is pinned exactly, but a later bump that renames a finding must not silently switch the rejection off; the new tests have to catch that.
- With both forms rejected for typed input in a scratch copy, every input above behaved as listed, and the existing gate, REPL and turn tests passed (6539 passed, 1 skipped).

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: all five findings accepted. The defect is stated as a verdict; the typed refusal is marked as a proposed extension limited to the two findings; the scope is every full `_assess`, with literal-stdin cases and the partial-evidence rule pinned; the differential test is named as separate work; the details about other forms are taken out of this file. The added inputs were classified on `main` and in a scratch copy with the rule: the three stdin scripts change from `rejected=False` to `True` for typed input, and the three "Must not change" inputs stay as they are.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — `docs/design/specs/policy-gate/v1.md:724-734`: the new §5 text is wrong for correctly escaped backticks. It says of both findings that "Bash runs the command between those backticks", and offers `$(…)` or a quoted delimiter as the way out. Concrete case: ``cat <<E⏎Hi $USER, use \`make\` now⏎E``. Typed, this goes from `rejected=False` on the base to `rejected=True`. In real bash, a here-document with escaped backticks (``use \`date\` here``) only prints them and runs nothing. Neither way out helps here: there is no command to rewrite as `$(…)`, and quoting the delimiter stops `$USER` from expanding. ``echo `echo '\`'` `` is newly rejected too, and bash prints one backtick. Suggested fix: say that the findings also cover escaped, text-only backticks, name this as part of the accepted cost, and pin one such case beside the harmless ones in `tests/test_policy_gate.py:357-360`. `docs/design/architecture/08-crosscutting-concepts.md:72-75` makes the same claim. The code should not change for this: the brief forbids reading the text between the backticks.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — `docs/design/specs/policy-gate/v1.md:741`: "the user can quote the delimiter" is not true for every quoted delimiter. Concrete case: ``cat <<\E⏎use `make` now⏎E`` (also `<<-\E`). Bash treats this body as literal text; I ran it, and it prints the backticks and runs nothing. Typed, it goes from `rejected=False` on the base to `rejected=True` with the patch, with the reason `backtick in an unquoted here-doc body`, although the user did quote the delimiter. `<<E"F"` and `<<$'E'` also change to rejected. `<<'E'` and `<<"E"` work as the spec says. The accepted-cost text (`v1.md:734-743`) does not mention this, and no test in `tests/test_policy_gate.py:341-371` pins it. Suggested fix: say that the whole delimiter must be in plain quotes (`'E'` or `"E"`), name `\E` as an accepted cost, and pin ``cat <<\E`` with a backtick body beside the harmless cases at `tests/test_policy_gate.py:361-364`. The code need not change.; `docs/design/specs/policy-gate/v1.md:728-729`: "The parser does not read such backticks", and that neither class nor reasons show the command, is too broad for the here-document finding. bashwalker reports it for a backtick anywhere in the body, including inside a `$(…)` that the gate does read. Concrete case: ``cat <<E⏎$(echo `sudo id`)⏎E``. The base already gives `privileged` with `requests elevation` for typed input, so the inner command is shown; the patch now also rejects it. ``cat <<E⏎$(echo `date`)⏎E`` is newly rejected too. The comment at `src/nl_shell/gate/__init__.py:72-73` makes the same claim. The rejection itself follows the brief's rule. Suggested fix: write "may not read" and name this case as part of the cost; one pinned test would settle it.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
