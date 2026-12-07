# Adversarial review — issue 20 / allowlist-captured-context

**Evidence attacked, and it held up.** The C4 red leg (`gate-logs/C4-verify.log`) shows the REPL boundary cases failing on real `AssertionError`s. This happens on the production `Repl._propose` path at `src/nl_shell/repl.py:338-342`, driven through `Repl.run()` via `session()`. No mirror implementation is involved. The `ModuleNotFoundError` failures are confined to the environment test body at `tests/test_secret_filter.py:164`, which is what the brief allows. The secret, unknown and unlabelled cases pass before the fix, as expected. Retry (`repl.py:365`) and replay (`_last_input`) both derive from the admitted `items`, so I found no bypass through derivatives. The whole matrix corpus is omitted or admitted as required.

I ran `admit_captured` from the target source against the probes below. The gaps sit outside the fixed corpus.

- NEEDS-HUMAN [impl] — The test fixture for Git is a truncated message, so it would pass even though real Git output is dropped. `tests/test_secret_filter.py:23` uses `"fatal: not a git repository"`. Git actually prints `fatal: not a git repository (or any of the parent directories): .git`, and `admit_captured` **omits** that because of the second colon. The rule is at `src/nl_shell/secret_filter.py:77`, and the ADR states it at `docs/design/adr/0030-secret-filtering.md:72`. The brief lists Git severity prefixes as an admitted form, so the positive test proves a string Git never emits. The same thing happens to `ValueError: invalid literal for int() with base 10: 'abc'` and `FileNotFoundError: [Errno 2] No such file or directory: '/tmp/x'`. In those, the "bad input" fixture at `tests/test_secret_filter.py:26` hides the problem. Suggested fix: use real tool output in the admitted fixture, and either admit a trailing `: <path-or-quoted-token>` form or record the loss in the ADR.
- NEEDS-HUMAN [human] — For a shell, whole-item omission on any unaccounted colon or `=` throws away the most common diagnostics. All of these are omitted:
  - `bash: foo: command not found` (a tool prefix with no severity word)
  - `ls: cannot access 'x': No such file or directory`
  - any line containing a URL (`https://`)
  - any traceback whose source line contains an assignment (`    x = run()`)
  - `warning: basic block is unreachable` (`secret_filter.py:25` matches `basic` case-insensitively in ordinary prose, while the ADR at line 51 says "standalone Basic or Bearer scheme markers")

  The brief warns against a policy that "would block ordinary diagnostics the shell needs to interpret". A human should decide whether this level of over-omission fits the purpose before #11 wires real capture. The tool-prefix and lowercase `basic` cases could be tightened in the implementation.
- NEEDS-HUMAN [impl] — Header-shaped values get through behind a tool/severity prefix. `X-Api-Key: warning: CANARY-HDR` is **admitted**, because `_TOOL_SEVERITY` at `secret_filter.py:29` takes any `[\w.+/-]+` as the "tool". Separately, `secrets.txt:1:ghp_CANARYTOKEN` (grep `-n` output) is **admitted** through the path/location form at `secret_filter.py:71`, with a body containing no colon. Neither case is in the corpus. The first one contradicts the brief's rule that headers are "reserved … independently of whether a credential name matches".
- NEEDS-HUMAN [impl] — An option given without `=` is not reserved. `--token CANARY-OPT-SPACE` is **admitted**. The brief reserves "option … forms" of machine-looking assignments, but `_RESERVED` at `secret_filter.py:25` only keys on `=`, so only the `--token=` spelling in the corpus is caught. If the space-separated form is meant to be allowed, the ADR should say so.
- NEEDS-HUMAN [impl] — The ADR overstates what the NFKC check covers. At `docs/design/adr/0030-secret-filtering.md:73-75` it claims compatibility spellings "cannot hide a reserved delimiter". However, NFKC (`secret_filter.py:99`) leaves these lookalikes unchanged, and every one of them is **admitted**:
  - `TOKEN꞊CANARY` (modifier-letter equals)
  - `TOKEN≔CANARY` (≔)
  - `X-Trace꞉ CANARY` (modifier-letter colon)
  - a PEM fence made of `‐` or `−` repeated five times

  Real credential leaks don't use lookalikes, so the risk is low. The fix is either to narrow the ADR's claim or to add a confusables check.
- Note (no action): The 4-hyphen fence `----BEGIN PRIVATE KEY----` is admitted. CRLF is omitted (`\r` is not printable). The ADR text matches this, but under #11 PTY capture CRLF will omit every item unless the producer converts line endings first. This belongs in the #11 contract, not in this diff.

I could not refute the core claims:
- source-label exclusion is applied before admission
- SGR is stripped before the structure check (including the split-token case)
- the 65,536-code-point limit is checked before stripping
- the retry uses only admitted clean items, and replay shows only the retry
- the environment policy is exact (65 characters and `TERM=xterm@alt` are rejected; `@` is accepted only for `LANG`)

<!-- pdca:leaf-complete -->
