# Adversarial review: issue 213 / reject-typed-hidden-backticks

**Result:** I could not refute the code change or the red→green proof. I did refute part of the new §5 text: its way out for here-documents fails for a common quoting style, and that input is newly rejected.

## Findings

- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:741`: "the user can quote the delimiter" is not true for every quoted delimiter. Concrete case: ``cat <<\E⏎use `make` now⏎E`` (also `<<-\E`). Bash treats this body as literal text; I ran it, and it prints the backticks and runs nothing. Typed, it goes from `rejected=False` on the base to `rejected=True` with the patch, with the reason `backtick in an unquoted here-doc body`, although the user did quote the delimiter. `<<E"F"` and `<<$'E'` also change to rejected. `<<'E'` and `<<"E"` work as the spec says. The accepted-cost text (`v1.md:734-743`) does not mention this, and no test in `tests/test_policy_gate.py:341-371` pins it. Suggested fix: say that the whole delimiter must be in plain quotes (`'E'` or `"E"`), name `\E` as an accepted cost, and pin ``cat <<\E`` with a backtick body beside the harmless cases at `tests/test_policy_gate.py:361-364`. The code need not change.
- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:728-729`: "The parser does not read such backticks", and that neither class nor reasons show the command, is too broad for the here-document finding. bashwalker reports it for a backtick anywhere in the body, including inside a `$(…)` that the gate does read. Concrete case: ``cat <<E⏎$(echo `sudo id`)⏎E``. The base already gives `privileged` with `requests elevation` for typed input, so the inner command is shown; the patch now also rejects it. ``cat <<E⏎$(echo `date`)⏎E`` is newly rejected too. The comment at `src/nl_shell/gate/__init__.py:72-73` makes the same claim. The rejection itself follows the brief's rule. Suggested fix: write "may not read" and name this case as part of the cost; one pinned test would settle it.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:237-243`: another form was found, details for the maintainer. bashwalker reports a different finding for it, so typed input stays `mutating` and `rejected=False`, on the base and with the patch alike. Real bash runs the inner command (checked with a harmless stand-in). It is not a regression, and the patch's "these two findings only" wording stays true. It is not described here because the brief and `SECURITY.md` ask for private handling. Decide whether to open a private report.

## What I attacked and could not refute

- **Red→green evidence.** I re-ran `tests/test_policy_gate.py` in a fresh environment with the pinned dependencies: 522 passed with the patch, and 22 failed / 500 passed with the new tests on the base source. This matches `gate-logs/C4-verify.log`. All 22 failures are typed cases of the new rejection test, failing on `rejected`. The 23rd typed case (``echo `echo \`echo hi >&3\`` ``) passes on the base, as the brief says it should.
- **Production path.** The tests call the public `classify` through a thin helper (`tests/test_policy_gate.py:56-59`), with no mocks. The finding names are written out in the test (`:334-335`), so a renamed bashwalker finding turns them red.
- **Nested contexts.** Nested backticks in `[[ … ]]`, `case`, `$((…))`, an array subscript, a process substitution, a redirect target, and `exec` or a second launcher inside the clean launcher's `-c` script are all rejected for typed input.
- **Text outside the scope.** Plain `bash -c`, `env bash -c`, `eval`, `sudo bash -c`, `xargs … sh -c`, `trap` and `bash <<'E'` keep their base verdict.
- **Verdict only goes up.** In my probe of about 40 typed inputs, every change from base to patch was `rejected` going from `False` to `True`.

I did not re-run the full suite (T3); I only read the end of its log (8121 passed, 2 skipped).

<!-- pdca:leaf-complete -->
