# Build notes: issue 213 / reject-typed-hidden-backticks (iteration 3)

Line numbers are from the worktree base `eb1ed5f`, which is `main` @ `91ff99f` plus the integrated
issue 212. "New" numbers are from the patched tree.

## What changed

| File | Base line | Change |
|---|---|---|
| `src/nl_shell/gate/__init__.py` | after 71 (new 72-80) | `_BACKTICK_FINDINGS`: the two bashwalker findings, by their exact names |
| `src/nl_shell/gate/__init__.py` | 229-233 (new 241-242) | Typed input with one of them goes through `tally.reject`. The reason text is the same as before |
| `docs/design/specs/policy-gate/v1.md` | 66-67 | §1 step 2: names the rejection of unparseable proposals and points to §5 for the two findings |
| `docs/design/specs/policy-gate/v1.md` | after 722 | §5: the rule, its limits, the accepted cost and what to write instead |
| `.oss-scanner/threat_model.md` | 215 | The "untrusted tree" passage |
| `docs/design/architecture/08-crosscutting-concepts.md` | 72 | The gate section. The brief calls it §8.2; the heading in the file is 8.3 |
| `tests/test_policy_gate.py` | after 331 | 30 rejected inputs and 18 unchanged ones, each in both origins, plus one test for reasons that are kept |

`_assess` is the one place where the two origins part, and the line, a `-c` script and a literal
stdin script all go through it. So one branch covers the whole scope. The partial-evidence walk
(decision B′) does not go through `_assess` and still adds nothing from a text it does not trust.
`_Tally.reject` raises to at least `mutating` and never lowers, so every class stays as it was.

## The carry-forward findings

Iteration 1:

- Escaped backticks that are only text: §5 now says that bash runs no command for them and lists
  them as accepted cost. Pinned: `` use \`make\` now `` with and without `$USER`, and
  ``echo `echo '\`'` ``. §5 also says that neither way out helps a body that needs an expansion and
  a backtick as text.
- The architecture text no longer says that bash always runs a command there.

Iteration 2:

- Delimiters: §5 says that the whole delimiter must be `'E'` or `"E"`, and lists `<<\E`, `<<E"F"` and
  `<<$'E'` as cost. Pinned: those three and `<<-\E` as rejected, `<<'E'` and `<<"E"` as unchanged.
- "Does not show the command" was too broad. The spec, the threat model, the architecture text and
  the code comment now say "may". §5 lists the backtick inside a `$(…)` in a body. Pinned:
  ``$(echo `date`)`` and ``$(echo `sudo id`)``; the second stays `privileged`, keeps "requests
  elevation" and is rejected.

The code rule is the one the brief asks for. Both rounds said that the code should not change.

I built this from the brief and did not read the archived attempts.

## Inputs whose verdict changes

Typed input only. Each goes from `rejected=False` to `rejected=True` with the same class and the same
reasons. Verdicts for proposals do not change.

- Nested backticks: every form in the brief except the one with `>&3`, which was already rejected.
  Harmless ones too: ``echo `basename \`pwd\`` ``, ``echo `echo '\`'` ``.
- A backtick in an unquoted here-document body: every form in the brief. Harmless or already shown
  ones too: `` `date` ``, ``run \`make\` now``, bodies after `<<\E`, `<<-\E`, `<<E"F"` and `<<$'E'`,
  and a backtick inside a `$(…)` in the body.
- The clean launcher with such a script, given with `-c`, `<<<` or `<<'E'`.

`cat <<E > README` with a backtick in the body was already rejected for its redirect.

## For the human to decide

- Rejecting typed input for these findings is a **proposed extension**, not part of what the issue
  tested. It is a rule change, so it goes on the human-only review list (ADR-0013 `:115-116`).
- policy-gate v1 §Versioning names new allowlist entries and class raises as compatible changes. It
  does not mention new rejections. This one only makes verdicts stricter, so it stays in v1 here. I
  did not edit §Versioning.
- The patch is stacked on issue 212. It does not apply to plain `main` @ `91ff99f`: the hunks in the
  architecture file and in spec §5 have lines from 212 as context. If 212 does not land first, those
  two need a rebase.

## Ruled out

- **Reject every unparseable typed input.** It would change `if true; then` (conformance row 31) and
  the other inputs under "Must not change".
- **Read the text between the backticks**, to spare the harmless cases. ADR-0029 leaves the parse to
  bashwalker, and the brief forbids it.
- **Exempt `<<\E`, `<<E"F"` and `<<$'E'` in nl-shell.** The gate only gets the name of the finding, so
  it would have to parse delimiters itself. The cause is in bashwalker 0.2.1: `_quoted_heredoc`
  (`core.py:1203-1211`) counts a delimiter as quoted only when it starts with `'` or `"`. A fix belongs
  there, and bashwalker stays pinned in this slice.
- **Match on the word "backtick".** It would also catch "backtick substitutions the parser merged into
  one", which must stay as it is. With exact names, a renamed finding makes the tests fail.

## Evidence

- `run-verify.sh` (C4), with this output directory as the bundle: green with the fix (534 passed), red
  with the production hunks reverted (29 of 534 failed).
- `run-suite.sh` (T3) in my sandbox: 8128 passed, 2 skipped, **5 failed**, so the script itself
  reported FAIL. The five are three tests in `test_teacher_client.py` and two in
  `test_teacher_endpoint.py`. The sandbox refuses to create Unix sockets (`PermissionError: Operation
  not permitted`), and the same five fail on the base without the patch. Check's own T3 run has to
  confirm the suite outside this sandbox. After that run I changed only one sentence in the spec.
- Real bash 5.3.9, with harmless `echo` commands: it runs the command in a nested backtick, in a
  backtick in an unquoted body and in a backtick inside `$(…)` in a body. It runs nothing for escaped
  backticks in a body, for ``echo `echo '\`'` ``, and for bodies after `<<\E`, `<<-\E`, `<<E"F"`,
  `<<$'E'`, `<<'E'`, `<<"E"` and `<<-'E'`.
- Host docs checks: immutability OK, links OK, ADR index OK, and the checkers' own tests pass.
- Commit hooks: gitleaks finds nothing in the five files, with the hook's
  `--ignore-gitleaks-allow` flag. I ran gitleaks directly, not through `pre-commit`. No file matches
  the machine-local rule. The repo configures no formatter.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production hunks reverted, 29 tests fail, all of them `typed`: 28
  of the 30 rejected inputs and the test for kept reasons. The other two inputs (`>&3` in a nested
  backtick, `> README`) are already rejected on the base for their redirect and are there as pins. The
  `proposal` half and the unchanged inputs pass on the base by design.
- **(b) Production path?** Yes. Every case calls the public `nl_shell.gate.classify` with
  `target_id="ubuntu-26.04"`, the pinned bashwalker and the real target files. Nothing is mocked.
- **(c) Fixture includes the fault?** Yes. The inputs are the issue's forms, with `sudo` and `>&3` in
  them, in the line and in both kinds of launcher script. I also renamed both findings in memory to
  imitate a later bashwalker: all 30 typed cases then fail, so the rejection cannot switch off
  silently.
