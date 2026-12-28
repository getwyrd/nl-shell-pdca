# Build notes: issue 213, reject typed hidden backticks

Line numbers are from the build base `eb1ed5f`, which is `main` with #212 folded in. The brief's
numbers are from `91ff99f`.

## Change

- `src/nl_shell/gate/__init__.py:71`: new `_HIDDEN_BACKTICKS`, the two bashwalker findings word for
  word (`bashwalker/core.py:1323`, `:1336`).
- `src/nl_shell/gate/__init__.py:229-233`: in the §1.2 loop, typed input with one of the two calls
  `tally.reject` instead of `raise_to("mutating", …)`. The reason text stays as it was. The
  proposal branch and the `nested` raise to `destructive` are unchanged.
- `docs/design/specs/policy-gate/v1.md:66-67` (§1 step 2) and before `:723` (§5): the rule, its
  limits and the accepted cost.
- `.oss-scanner/threat_model.md:213-215` and
  `docs/design/architecture/08-crosscutting-concepts.md:72`: the same rule in short.
- `tests/test_policy_gate.py`, after `test_rule1_untrusted_redirects`: two tests, 38 inputs, each
  for both origins.

`reject` can only raise the class to `mutating`, which these inputs already have, so no class
changes. `_assess` also runs on the clean launcher's script (`-c` and literal stdin), so this one
place covers the whole scope. Partial evidence does not go through `_assess` and is unaffected.

## For the human to decide

1. **The rule itself.** Refusing these forms for typed input is a proposed extension. #245 already
   fixed the proposals the issue tested. It is a gate rule change, so it is on the human-only
   review list (ADR-0013, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
2. **Staying in v1.** The spec's Versioning section names new allowlist entries and class raises as
   compatible changes, not new rejections. This only makes verdicts stricter, so it stays in v1
   here. That is a judgement, not something the spec says.

Verdicts that change. All are `typed`, `rejected` goes from `False` to `True`, and the class and
reasons stay the same (`⏎` is a newline, `LAUNCH` is
`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`):

- ``echo `echo \`sudo id\`` ``
- ``echo "`echo \`sudo id\``"``
- ``x=`echo \`sudo id\`` ``
- ``echo $(echo `echo \`sudo id\``)``
- ``cat <<<`echo \`sudo id\`` ``
- ``echo `basename \`pwd\`` `` (harmless)
- ``cat <<E⏎`sudo id >&3`⏎E``
- ``cat <<E⏎`echo hi >&3`⏎E``
- ``cat <<-E⏎<tab>`sudo id`⏎<tab>E``
- ``cat <<E | wc -l⏎`sudo id`⏎E``
- ``echo $(cat <<E⏎`sudo id`⏎E⏎)``
- ``while read a; do echo $a; done <<E⏎`sudo id`⏎E``
- ``f() { cat <<E⏎`sudo id`⏎E⏎}``
- ``cat <<E⏎`date`⏎E`` (harmless)
- ``cat <<E⏎run `make` now⏎E`` (harmless)
- ``LAUNCH -c 'echo `echo \`sudo id\``'``
- ``LAUNCH -c 'cat <<E⏎`sudo id >&3`⏎E'``
- ``LAUNCH <<< 'echo `echo \`sudo id\``'``
- ``LAUNCH <<'E'⏎echo `echo \`sudo id\``⏎E``
- ``LAUNCH <<'E'⏎cat <<F⏎`sudo id`⏎F⏎E``

These are the tested samples. Any other typed input with one of the two findings changes too.
``echo `echo \`echo hi >&3\`` `` was already rejected for its redirect and is only pinned.

## Ruled out

- **Reject every unparseable typed input** (drop the `if proposal` split, about 3 lines less). It
  would reject `if true; then` (conformance row 31), `ls ?(a)` and others the brief keeps.
- **Match on a substring such as "backtick"**. It would survive some renames, but it also catches
  two other findings ("the parser merged into one", "backslash bash removes…"), which must keep
  their verdict.
- **Read the text between the backticks**, to spare harmless input. ADR-0029 leaves parsing to
  bashwalker.

A bashwalker bump that renames a finding would switch the typed rejection off without an error.
The tests catch it: they assert both the rejection and the exact finding.

No row was added to `gate-vectors.toml` or the spec's conformance table; the brief did not ask for
one, and a new row binds every other target.

## Refuting the test

- **(a) Genuine red? Yes.** The project's `engine/scripts/run-verify.sh`, run on this patch, reverted
  the production hunks: 20 of 512 failed. With the fix all 512 passed. The 20 are the `typed` cases
  listed above. The other 56 new cases pass on the base by design: the `proposal` half, the
  already rejected redirect sample, and "must not change".
- **(b) Production path? Yes.** Every case calls the public `nl_shell.gate.classify` with the
  `ubuntu-26.04` policy and the real bashwalker 0.2.1. Nothing is mocked.
- **(c) Fixture includes the fault? Yes.** The inputs are the issue's failing forms, including the
  `>&3` and launcher variants. They are only classified, never executed.

## Checks

- Full suite: 8106 passed, 2 skipped, 5 failed. The five are in `tests/test_teacher_client.py` (3)
  and `tests/test_teacher_endpoint.py` (2). They fail the same way without this patch, with
  `PermissionError: [Errno 1]`, because the build sandbox forbids Unix sockets. They should be
  confirmed green by the suite run at Check, which this sandbox could not show.
- The repo configures no formatter or linter. Its commit hooks are gitleaks and a file-name rule:
  `gitleaks stdin` on the diff found nothing, and no changed file matches the name rule. The hook
  itself was not run, because that needs staging or a commit.
