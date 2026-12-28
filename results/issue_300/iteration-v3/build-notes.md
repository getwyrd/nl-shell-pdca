# Build notes: issue 300, runtime command forwarding (iteration 3)

Line numbers are in the patched tree unless marked "base" (the wave's folded base `755a059`,
which is main `931247c` + #295). I started from the iteration 2 patch. The rest of that approach
is unchanged, as the sign-off asked.

## What was wrong, and the fix

`sh -c '"$@"' \  sudo -S true` lost its `privileged` class and its rejection. Bash passes `\ ` as
an argument. The grammar skips it, and the walker trusts the tree.

- **The check:** `parse.py:254` `text_end` and `:278` `published_in_full`. A command counts only
  if its source text is exactly its published words and redirects, with spaces and tabs between.
- **Where it applies:** `gate/__init__.py:248` computes it for each command. `rules.py` uses it in
  three places: following a forwarding script (`:834`), the xargs proof (`:756`) and the end of a
  `find` batch (`:929`).
- **If the text does not match,** the verdict is the base verdict: same class, reasons and refusal.

Two things the sign-off did not list, both fixed and tested:

1. **`find . -exec echo {}\  + sudo -S true \;` lost its refusal without any forwarding shell.**
   Iteration 2 lets a bare `{}` before `+` end the action. Here find gets the braces plus a blank,
   so the `+` is an argument and the action goes on. Test `:621`.
2. **More text is skipped than escaped spaces and tabs.** The parser also drops bare and escaped
   vertical tab and form feed, and bare carriage return. It splits `x\<tab>y` into two words.
   Tests `:540`, `:594`.

## Decisions

- **Match the text from the start of the input.** The walker gives no word positions. Searching
  for the command instead would let a copy in a comment, a string or a here-doc body vouch for
  the wrong text. Test `:615`.
- **Cost: only a plain list of simple commands is proven** (`;`, `&`, `&&`, `|`, `||`, line breaks,
  comments, redirects). Iteration 2 also proved a forwarding shell inside a loop, `if`, group,
  subshell or `$(…)`, and after `x=1;`, `!`, a here-doc body or `<< 'E'` with a blank. Those now
  keep today's floor. No acceptance case in the brief uses them.

## Ruled out

- **A list of skippable characters** (one regex plus a rule for `x\ `, about 6 lines instead of
  about 55). It would keep loops proven. But it depends on knowing everything the grammar skips,
  and `x\<tab>y` shows how easily one is missed. The sign-off asked for full coverage.
- **Reading positions from the syntax tree.** ADR-0029 leaves the parse and walk to bashwalker,
  and the brief says to use its published words.
- **Requiring full coverage for every launcher form.** That would raise verdicts that #291 and
  #292 already settled, for example a clean launcher inside a loop.

## For the human to know

1. **Same gap outside forwarding, not fixed here:** with `L` as the clean launcher,
   `L \  -c 'true'` is `mutating` on the base and with this patch. Bash would run a script file
   named `" "`. `env -u \  sudo true` is the case the sign-off already put out of scope. Both fit
   one follow-up issue; the threat model names the residual gap.
2. **Any fully matched `find … {} +` now ends its action at the `+`.** The base did that only for
   a quoted `'{}'`; the brief says `main` already does it.
3. **`sh -c '"$@"' "$v" true` stays opaque.** A nameref to `a[@]` makes `"$v"` several arguments.
4. **Some verdicts drop from `privileged` to `mutating` by design:** `sh -c '$0' true sudo` never
   runs `sudo`.
5. **Existing gap from iteration 2's notes:** `xargs -I% --process-slot-var=SUDO_PROMPT sudo ls`
   replaces sudo's prompt and is not rejected. No forwarding shell is involved.

## Test evidence

- **C4** (`run-verify.sh`): 2035 pass with the fix; 791 of 2035 fail with it reverted.
- **T3** (`run-suite.sh`): 4573 passed, 2 skipped, **5 failed**, in `test_teacher_client.py` and
  `test_teacher_endpoint.py`, all with `PermissionError`: this sandbox blocks the sockets they
  need. The brief lists that dependency. T3 is not proven green here; Check must run it.
- **Against the base gate:** about 24,000 random inputs with skipped or unplaced text. None got a
  different verdict from the base.
- **Against iteration 2:** 2,546 fully matched random inputs, all with the same verdict.
- **Against real shells** (harmless `printf`): in 9,790 random forms the gate calls proven, the
  shell got the word the gate names as the command in all but one, where find refused to run.
  The same check on iteration 2's code finds 1,179 wrong commands in 12,000 inputs.
- **Each new guard is bound:** I broke them one at a time under the C4 runner. Two breaks went
  unnoticed. One guard was redundant and is gone; the other got a test (`2>&-#x`, `:671`), which
  now fails when that guard is broken.
- **Commit hooks:** gitleaks on the patch, the docs checker tests, the immutability check, the
  link check and the ADR index are clean. The target configures no formatter. I did not run the
  full `pre-commit`; its only other hook blocks machine-local file names, and the patch has none.

## Refuting the test

- (a) **Genuine red?** Yes. With the production hunks reverted, 791 tests fail while running, with
  no import error. With only the new check disabled (iteration 2's behaviour), 392 fail.
- (b) **Production path?** Yes. Every verdict comes from the public `gate.classify` with the
  shipped Ubuntu policy. The budget test lowers only the starting allowance.
- (c) **Fixture includes the fault?** Yes. Every input the sign-off named is tested in both
  origins, through sh, dash, the clean launcher, find (`;` and `+`) and xargs, next to controls
  that stay proven (`x\ `, `''`).
