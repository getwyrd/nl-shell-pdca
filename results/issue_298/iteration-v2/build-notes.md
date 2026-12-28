# Build notes: issue 298, Ubuntu `env` split strings (iteration 2)

Line numbers are on the patched worktree (base `a3bec96`).

## What this iteration changed

**Tests only. The production, target and doc hunks are identical to iteration 1** (compared hunk
by hunk). The one build finding was that the single-quote escape rules had no test, although the
code was right. I did not touch the six findings held for the human; two of them are repeated
under "Open decisions" because this patch still contains the behaviour they ask about.

I first checked the rules again, in the tagged 0.10.0 source (`split_iterator.rs`, `env.rs`) and
with the installed uutils 0.10.0 `env` and `printf` payloads. The decoder agrees with both.

New in `tests/test_gate_env_split.py`:

- `test_single_quoted_text` (:115): `'r\<newline>m' -r x` must equal `env rm -r x`, and `'r\m'`
  must not be read as `rm`. These are the two cases the review asked for. It also covers `\_`,
  `\c`, `\'`, `\\` and `$` in single quotes.
- `test_single_quoted_launcher_text_is_decoded` (:293): `\'` and `\\` never change the class of a
  plain word, but they decide what is quoted in the text a decoded launcher gives to Bash.
- `test_no_split_after_a_tilde_command` (:123), plus rows in the existing tables for `--`,
  `--chdir`/`--unset`, `-vvS`, `-S=true`, backquotes and `*` as the string, `~/x` after a split,
  `env --bogus env -S`, and `PATH=/x` before an inner `/usr/bin/env -S`.

I found the extra rows by mutating the decoder, the new rules and the target row (51 mutants).
48 are now killed. The three survivors:

- `not elevated` (`rules.py:884`) and `direct` (`rules.py:900`): from reading the code, both
  repeat what another condition already ensures. Kept as a second guard.
- `forwarding=not expanded` (`rules.py:789`): only reachable through the stdin form of the
  launcher, which the brief says is not pinned. So I added no test for it.

## The change itself (from iteration 1)

- `src/nl_shell/gate/uutils_env.py` (new): `split` (:29) is the split grammar, `expand` (:88) is
  the single pass over the arguments of `env`. Anything not proven gives None.
- `src/nl_shell/gate/rules.py`: `split_string` (:875) decides whether the string may be read. If
  so, the resulting argv goes through the same `env` row, so options, assignments, stdin and the
  launcher proof use the existing code. If not, the unreadable-code floor is set and the old
  path runs unchanged.
- `targets/ubuntu-26.04/commands.toml:246-247`: the target row selects the grammar; shared code
  names no OS (ADR-0023).
- Seven vectors, spec §4.1 "Split strings", threat model, architecture §8.3.

Choices worth knowing:

1. The old whole-word check still runs on the unsplit words. That keeps the proposal refusal of
   `env -S sudo true`, and the typed rejection of `env -S sudo -S true`, which is conservative:
   uutils really runs `sudo true` there.
2. `env A=1 -S 'rm -r x'` is now `destructive`; it was `mutating`. uutils still splits after an
   assignment.
3. The floor stays where the direct form is weak today (`env 1A=x sh -c y`, `env - sh -c y`,
   `env -a rm coreutils x`, `env -f vars true`). The direct forms are out of scope and may
   deserve an issue.
4. `env` itself must be proven, so `nice env -S 'true'`, `sudo env -S 'true'` and
   `(env -S 'true')` are as strict as before. `env -i env -S …` also stays opaque, because spec
   §4.1 says a cleared environment does not prove the default `PATH`.

Ruled out: rewriting the command as Bash text and parsing it again (the grammars differ in `\_`,
`\c`, comments and `$`, so a quoting mistake becomes a policy mistake), and decoding inside
`scan` (it stops at the first operand, so it misses a split after an assignment).

## Open decisions for sign-off

- **Loader variable inside the string.** `env -S 'LD_PRELOAD=/x true'` went from `destructive`
  to `mutating`. That equals the direct `env LD_PRELOAD=/x true`, which the brief asks for, but
  it is a drop for unread code. Neither the spec nor the threat model names it.
- **Launcher script on stdin.** `/usr/bin/env -S '-i LC_MESSAGES=C /usr/bin/bash --noprofile
  --norc' <<< ':'` also went from `destructive` to `mutating`, like its direct form. The spec
  text promises only the literal `-c` operand (`v1.md:342`), so either the text or the code
  should change once you decide.
- This lowers what the gate says for some commands, so it needs your review (INTEGRATION §4).
- Nothing checks the installed uutils version; version pins are out of scope in the brief.

## Evidence from this iteration

- Bundle test: 233 passed with the fix; 129 failed and 104 passed with it reverted.
- Whole suite: 5739 passed, 2 skipped, **5 failed**, all in `test_teacher_client.py` and
  `test_teacher_endpoint.py`. The cause is a socket `PermissionError` from the build sandbox, and
  the same five fail there on the unmodified base. The brief lists this listener requirement, so
  T3 has to be confirmed by the Check run.
- **`run-verify.sh` and `run-suite.sh` were not run this time.** Reading them was denied in this
  session. I used `python3 -m pytest` from the target root (INTEGRATION §3) with a timeout, and
  reverted the non-test hunks by hand for the red leg.
- Not repeated, because the production code did not change: the fuzzing against the real `env`
  and the old/new verdict comparison of iteration 1.
- gitleaks finds nothing in the patch. The repo configures no formatter. The docs checker compares
  commits, so it was not run on this uncommitted tree.
- The worktree still holds three untracked helper files of mine (`.pdca_edit.py`, `.pdca_mut.py`,
  `.pdca_probe.py`). They are not in the patch.

## Refuting the test

- **(a) Genuine red? Yes.** With the fix reverted, 129 tests fail on assertions and none on
  collection. That includes the short, long and empty-string forms in both origins, and all 20
  cases of the two new single-quote tests.
- **(b) Production path? Yes.** Every verdict comes from `nl_shell.gate.classify` with the
  shipped target files. Nothing is mocked; the policy-validation test uses an edited copy of the
  shipped file.
- **(c) Fixture includes the fault? Yes.** The inputs are the failing strings themselves, with
  unterminated quotes, runtime values, loader variables and real budget exhaustion. Both
  single-quote mutations from the review now make a test fail. The 104 tests that also pass on
  the base pin floors and refusals that must not drop.
