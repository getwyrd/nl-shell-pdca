# Adversarial review: issue 20 / filter-secrets-before-context (iteration 3)

**Bottom line:** the red→green evidence holds up. The scrubber still has one gap inside the grammar it claims to cover: a quoted option-prefixed credential leaks raw. Advisory only; this does not gate.

## Evidence (attempted to refute; could not)

- I could not show the red→green proof was fake. `gate-logs/C4-verify.log` shows both `test_foreground_state_disclosure` params failing on main at `assert credential not in payload` and passing with the fix. That test drives the real `Repl.run()`, and the only thing it replaces is `_state_items` (`tests/test_secret_filter.py:391`). The filter runs on what `_state_items()` returns, before `json.dumps` and `_last_input` (`src/nl_shell/repl.py:336`–341). The clean-room retry reuses that filtered tuple (`src/nl_shell/repl.py:357`), and `:context` renders the same `_last_input` (`src/nl_shell/repl.py:367`). So it is the production path, not a parallel copy. The 38 conformance vectors are skipped on the red leg (the `policy` fixture, `tests/test_secret_filter.py:419`–426), which is the honest outcome, and the brief says they are not the C4 oracle. Locally I could not re-run pytest because `bashwalker` is not installed (collection `ModuleNotFoundError`). That is an environment gap, not a refutation. I ran `scrub_output` directly instead. T3 shows 1484 passed (`gate-logs/T3-suite.log`).

## Refutations

- NEEDS-HUMAN [impl] — **A quoted option-prefixed credential leaks raw. This is the round-2 `"PASSWORD=…"` defect again, through the new `--` branch.** At `src/nl_shell/secret_filter.py:27`, the option alternative `(?<![^ \t\r\n])--?` needs whitespace or start-of-text before the hyphen. The bare-key alternative `(?<![\w.-])` rejects the key because a `-` comes right before it. So when a quote, `[` or `=` sits before `--`, no header matches at all. The quote-wrap fail-closed check at `:144` never runs, because it only fires on a matched `key` header. Reproduced on the patched target:
  - `scrub_output('"--token=hunter2"')` returns the input unchanged.
  - `scrub_output("+ mysql '--password=hunter2'")` (a `set -x` trace quoting an argument) returns it unchanged.
  - `scrub_output('args: ["--password=hunter2"]')` (`docker inspect` / k8s `args`) returns it unchanged.
  - `scrub_output("['--api_key=hunter2']")` returns it unchanged.
  - The unquoted twin `mysql --password=x` is redacted (`tests/test_secret_filter.py:444`), and `"PASSWORD=hunter2"` is omitted (`:449`). So the output looks scrubbed when it isn't.
  - **Fix:** after a quote, fail closed (omit) the same way the `:144` check does. One way is to let the option alternative also accept a `["']` lookbehind and route it to the `:144` omit. Add these vectors. ADR-0030 line 38–39 limits the option prefix to start of text or after whitespace, so the ADR wording also needs to say what happens with a quote before the prefix.

- NEEDS-HUMAN [impl] — **Minor variants of the same gap.** At `src/nl_shell/secret_filter.py:27`, `x=--token=hunter2` (for example `ARGS=--token=…` in an env dump or a unit file's `ExecStart=--token=…`) and `---token=hunter2` both pass unchanged. So does `\x0b--token=hunter2` (vertical tab), even though `\x0cPASSWORD=hunter2` is redacted. These are lower-likelihood, but they are the same "recognized key, silent pass" class. Cover them with whatever change fixes the quoted case, or name them as exclusions in the ADR.

- NEEDS-HUMAN [human] — **The ADR contradicts itself on multi-word values, and `password = correct horse battery` gives `password = <redacted> horse battery`.** ADR-0030 `docs/design/adr/0030-secret-filtering.md:44`–45 says whitespace ends an unquoted token. `:62` says "Do not retain a suffix that might be part of a secret." INI, `.properties` and YAML plain scalars often hold space-containing passwords, and here the output looks redacted while 2/3 of the passphrase stays. The implementation (`src/nl_shell/secret_filter.py:35` `_BARE`) follows line 44, so this is not a slip the builder made. A human has to decide between redacting to end of line (which breaks the `Password : demo; retry later` and `TOKEN=demo ACCESS_TOKEN=demo` vectors at `tests/test_secret_filter.py:435`/`:437`) and dropping or softening the `:62` promise.

- NEEDS-HUMAN [human] — **Common real-world credential spellings fall outside the grammar.** These are documented limits, not defects, but sign-off should see them concretely, as `docs/design/adr/0030-secret-filtering.md:36` and the brief's "Impact" ask:
  - `GITHUB_TOKEN=ghp_…`, `AWS_SECRET_ACCESS_KEY=…` and `DB_PASSWORD=…` are not matched. A prefixed key counts as "part of a word" (`src/nl_shell/secret_filter.py:27`).
  - `Proxy-Authorization: Basic …` is not matched (hyphenated key).
  - `--password hunter2` and `-p hunter2` are not matched (no `:`/`=`).
  - All of these pass verbatim. The threat-model Medium line (`.oss-scanner/threat_model.md`, patch hunk at 383) covers them only as "arbitrary or encoded secrets". The human should decide whether the prefixed `*_TOKEN` / `*_PASSWORD` forms need to be in scope before ratification.

- Checked and found no break:
  - the clean-room path (filtered subset);
  - `:context` / backend parity;
  - secret and unknown labels (dropped before inspection);
  - PEM truncated, nested and mismatched blocks;
  - a PEM block after a bare value (`PASSWORD=x -----BEGIN…` gives two redactions);
  - empty quoted values;
  - backslash in a bare value (omitted);
  - VT/FF after a bare value (omitted via `_separated`);
  - the 64 Ki bound;
  - ReDoS in `_QUOTED` and `_PEM` (linear, no nested ambiguity).
<!-- pdca:leaf-complete -->
