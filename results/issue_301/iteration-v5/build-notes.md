# Build notes: decision B′ partial evidence (#301), iteration 5

Line numbers are for the patched tree on base `dc9355e` (the wave's folded base). I started from
the iteration 4 patch, which the brief points at, and also read its build notes. The design, both
rules and the three iteration 3 fixes are kept. `rules.py`, `__init__.py`, the target files and
architecture §8.3 are the same as in iteration 4.

## Look at this first at sign-off
**Text in another command can still cost the evidence in one case, and plain ASCII is enough.**
In `x=1; bash -c 'sudo -S $x'; [ a ] \ ;` the first command keeps today's floor (`destructive`, not
rejected). The grammar reads no word after `]`, so the second walk cannot parse with anything in
place of that blank. `${y[1]\ }` does the same. A steered proposal could add such a text.

You allowed a documented limit for here-doc delimiters. Those are all fixed, and this limit is about
other constructs. It is stated in spec §4.1 (`docs/design/specs/policy-gate/v1.md:237`) and the
threat model (`.oss-scanner/threat_model.md:251`), and pinned in both origins
(`tests/test_gate_partial_evidence.py:167`). If you do not accept it, see "Ruled out", first item.

## The three carry-forward items
1. **Here-documents.** The grammar can only match an ASCII here-doc delimiter, and iteration 4 put
   non-ASCII marks into it. The marks are now ASCII words such as `A0_`, whose letters do not occur
   in the input (`_nothing_dropped`, `src/nl_shell/gate/parse.py:339`). The same text always gets the
   same mark, so a body ends on the same line as before. This needed two more changes:
   - An ASCII mark can look like a name. `\ y=2 cmd` would read as an assignment and `{a\ }>f` as a
     descriptor, which would hide an argument. A command with a mark in such a name gives no
     evidence (`parse.py:389`).
   - The `-` of `>&-` is now marked only when a skipped blank follows (`parse.py:336`). Before, a
     harmless `y=a>&-b` in another command also cost the evidence.

   The special handling of `$` is gone. With ASCII marks it had no effect: an exhaustive check of
   short `$` combinations against real bash gave no additional wrong result without it.
2. **Declaration operands.** Spec §4.1 names the exception (`v1.md:259`), and
   `test_declaration_operand_exception_is_an_under_raise` pins it for `export` and `declare -x`.
3. **Budget.** §4.1 now says the second walk can lead to decision C. The behaviour is unchanged and
   now has a test (`tests/test_gate_partial_evidence.py:576`).

## Ruled out
- **Proving each command by its position in the input.** This would remove the limit above. The
  walk publishes no position for a command, so it needs one extra walk per matching command (now one
  in total), plus a backwards match over assignments, redirects and reserved words (`then`, `{`,
  `!`, …). I estimate 40 or more new lines in place of about 45. It also replaces the proof you
  asked to keep, so I did not build it.
- **Control characters as marks** (a one-line change). There are only 23 usable ones, so an input
  can use them up, and `${x\ }` in another command would still cost the evidence.
- **Leaving delimiters unmarked.** The end line would have to be found by its text, and the same
  text can also be a real command later in the input.

## Refute-your-own-test
- **(a) Genuine red? Yes.** `run-verify.sh`: 347 of 632 tests fail with the production hunks
  reverted, with no import errors, and all 632 pass with the fix. The other 285 are near misses and
  controls that are green either way by design. With only iteration 4's `parse.py` put back, 152
  fail. I ran 15 mutants of the new code and each one turns tests red. One survived at first (the
  descriptor check), so I strengthened its test.
- **(b) Production path? Yes.** Verdicts come from the public `gate.classify` with the shipped Ubuntu
  policy. The allowance tests observe the real walker. The invalid-policy test uses an edited copy of
  the target.
- **(c) Fixture includes the fault? Yes.** The tests use the sign-off's exact here-doc delimiters,
  with the command after the here-doc and before it behind `x=1;`.

## Other evidence (one-off scripts, not shipped)
- **Argument proof against real bash**, with a stub `bash` function that logs its arguments: 540,000
  generated inputs, 16,767 of them usable. None of the 17,525 accepted commands was wrong. Earlier
  runs showed mismatches where bash never ran the command (a failed redirect, an uncalled function,
  an arithmetic error). I removed those pieces from the generator. With the name check switched
  off, the same method finds real errors.
- **Delimiters**: all combinations of 1 to 3 characters from a 15-character hostile alphabet, plus
  selected ones of 4. In the 4,718 inputs the first walk trusts, none lost the evidence.
- **Other constructs**: of 2,234 inputs that both bash and the first walk accept, 39 lose the
  evidence. With iteration 4's marks it was 154. The 39 are blanks after `]`, inside `${y[1]…}` or
  `${x@…}`, and `y=>&-\ b` (a close and a blank glued to a bare assignment).
- **Base against patched**: 240,000 results, 4,172 changed. None had a lower class, a lost rejection
  or a lost reason.
- **Near-limit inputs** (about 8 KiB): at most 0.18 s.

## Known under-raises that are not new
- `time bash -c 'sudo -S $x'` keeps the floor, because `SHELL` must be the command word itself.
- A here-doc the first walk does not read (non-ASCII or backslash in the delimiter, two on one line)
  makes the input unparseable, and B′ does not apply. A proposal is then rejected anyway.

## Not verified here
- **T3 is red in this sandbox**: 5 failed, 6477 passed, 2 skipped. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, where the sandbox refuses sockets. The
  same five fail on the unpatched base. The brief lists the listener requirement, so T3 needs a run
  where sockets work.
- The pre-commit hook itself was not run. Its gitleaks scan is clean on every changed file and on the
  patch. `git diff --check`, the docs link check and the ADR index check pass. The repo configures no
  formatter or linter.

## Left in the worktree
Untracked scratch files and folders named `.pdca-*`, including copies of the base. None are in
`patch.diff`.
