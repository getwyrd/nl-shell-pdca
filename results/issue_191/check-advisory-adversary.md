# Adversarial review — issue 191 / ast-policy-gate-mixed-script

I re-ran the evidence myself using the pinned `bashwalker==0.1.5` venv, with `PYTHONPATH=$PDCA_TARGET/src`:
- `tests/test_charsafety.py` and `tests/test_gate_words.py`: 106 passed.
- `gen_unicode_tables.generate(/usr/share/unicode, "16.0.0")` gives output byte-identical to the committed `src/nl_shell/_unicode_tables.py`, and all five input files have a 16.0.0 header.
- The C4 red leg (`gate-logs/C4-verify.log`) has 12 ordinary assertion failures, e.g. `Result(cls='mutating', reasons=('not allowlisted',), rejected=False)`. None are import or collection errors.
- The tests go through public `gate.classify`, so they exercise the production path. They are not a mirror of it.

## Refutation attempts

- NEEDS-HUMAN [human] — **Whitespace and ordinary punctuation inside a quoted argument do not split components, so normal multilingual prose in a proposal is rejected outright.**
  - Where: `src/nl_shell/gate/words.py:25` (`_SEPARATOR = [./]`) and `src/nl_shell/gate/words.py:67`, applied to every published literal word.
  - Verified rejected (`rejected=True`, mixed-script reason) as proposals:
    - `git commit -m "Fix опечатка in README"`
    - `echo "Привет, world"`
    - `grep -r "ошибка: file not found" .`
    - `echo 'Ελληνικά and English'`
    - `printf "%s\n" "Ü and Я"`
    - `cat Документы-v2`
  - Rejection is final: `src/nl_shell/confirm.py:87-88` prints "Command rejected." There is no confirm prompt.
  - This matches the letter of the brief and of `docs/design/specs/policy-gate/v1.md:136` ("dot/slash-delimited component"). But it applies a UTS #39 *identifier* check to free-text arguments. That is a fitness-to-purpose regression for Cyrillic and Greek users of an NL shell: commit messages, grep patterns and echo text are common model output.
  - No test covers a quoted message argument. The allowance rows are all filenames, so the reviewer and the C4 evidence could not see this.
  - A human needs to decide whether whitespace, other punctuation, or non-path argument positions should bound the comparison in this slice. That is a policy and scope choice, not a builder slip.

- **Not refuted — literal words the walker does not publish are still unchecked, and the docs now say so.**
  - Still non-rejected as proposals: `for f in сurl; do …`, `case x in сurl) …`, `[[ сurl == x ]]`, `arr=(сurl b)`, and a here-doc body.
  - Also non-rejected: `echo {сurl,b}`, `echo ~/сurl`, `cat сurl*`, `cat $'с'url`, `cat "$HOME/сurl"`. These are non-literal or expansion words, as `src/nl_shell/gate/words.py:64` intends.
  - The round-1 complaint was that the docs claimed more than this. That is fixed: the threat-model hunk and `v1.md:136-144` now limit the claim to words "published by the pinned walker" and exclude non-literal words. This is not new debt from this diff, and it sits with the deferred human findings.

- **Not refuted — nesting and composition.**
  - Words inside `bash -c '…'`, `eval '…'`, `$(…)`, `x=$(…)`, `(…)`, `{ …; }`, function bodies, pipelines, `time`/`!`, here-strings, `export`/`declare`/`local X=…` and `2>` targets are all caught.
  - The check runs once per layer (`src/nl_shell/gate/__init__.py:194-197`), only when `proposal` is true. It goes through `tally.verdict`, which only raises the class. `test_mixed_script_rejection_does_not_lower_the_class` shows `privileged` is kept.
  - Typed input gets no verdict from this stage.

- **Not refuted — script logic.**
  - `_incompatible` (`src/nl_shell/gate/words.py:39-51`) with the augmented groups handles every combination I tried correctly:
    - Allowed: Latn+Hani+Hira+Kana, Latn+Hani+Bopo, Latn+Hani+Hang.
    - Rejected: Latn+Bopo+Hang, Hang+Kana (`cat 한국어ファイル.txt`, which is correct under Highly Restrictive), and Latn+Cyrl.
  - U+30FC is resolved through Script_Extensions.
  - Unassigned code points (`Zzzz`) are treated as their own script. That is stricter, but `has_hidden` already rejects Cn earlier.

- **Minor, not a refutation — one guard cannot go red.** The `nl_shell.gate.words` entry added to the guard at `tests/test_charsafety.py:222-230` also passes on the pre-fix stub. It is a forward guard, not red→green evidence. The brief only asks for the guard to be extended, so this is acceptable.

Bottom line: I could not break the fix within the scope the brief defines. The one substantive issue is the free-text false-positive, which needs a human decision on policy scope.

<!-- pdca:leaf-complete -->
