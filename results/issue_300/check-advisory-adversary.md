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
