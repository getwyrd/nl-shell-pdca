# Adversarial review — issue 20 / filter-secrets-before-context

I tried to disprove the red→green evidence, the REPL wiring and the scrubber. The evidence and the wiring held up. The scrubber still leaks in a few places. One is an implementation defect. The others are scope limits that the ADR documents.

**Evidence (attempted to refute; could not).** In `gate-logs/C4-verify.log` the red leg fails 3 of 3 runs of `test_foreground_state_is_filtered_before_both_sinks`. They fail on the real `Repl.run()` → `_propose` path. Only `_state_items` is replaced, as in `tests/test_turn_pipeline.py`. On the pre-fix tree, `synthetic-captured-value` and `omit-this-item` leak to both the backend and `:context`. The 46 conformance vectors are skipped on the red leg, so the evidence does not depend on the new API being absent. The test is not a tautology. It pins the exact state JSON (`TOKEN=<redacted>` with the `untrusted` label kept) and checks that `:context` replays the same messages. It also checks that the user-typed `TOKEN=synthetic-user-text` is not scrubbed. The filter runs once at `src/nl_shell/repl.py:336-340`, before `_last_input` (`:345`). The clean-room retry (`:361`) only re-selects from those already-filtered items. A producer therefore cannot get around it. T3 shows 1493 passed.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/secret_filter.py:130` (`_TOKEN = [^\s,;)\]}]+`) versus `:131`/`:132` (the ASCII-only `_BARE` and `_BEARER_TOKEN` grammars). `_TOKEN` uses Unicode `\s`, so a bare value stops at a non-ASCII space. The code then redacts the prefix and keeps the rest, and the output looks fully redacted. Reproduced on the patched target:
  - `scrub_output("PASSWORD=a hunter2")` → `'PASSWORD=<redacted>\xa0hunter2'`
  - `"PASSWORD=a hunter2"` → `'PASSWORD=<redacted> hunter2'`
  - `"PASSWORD=a\x85hunter2"` → `'PASSWORD=<redacted>\x85hunter2'`
  - `"Authorization: Bearer abc hunter2"` → `'Authorization: Bearer <redacted>\xa0hunter2'`

  ADR-0030 promises ASCII matching (`docs/design/adr/0030-secret-filtering.md:30`). The previous round already rejected this class of bug: a token gets redacted while the real credential next to it survives. Suggested fix: end bare and bearer tokens only at ASCII whitespace, the listed separators, or the end of the item. Return `None` on any other non-ASCII character after the token. Add these four inputs as vectors.
- NEEDS-HUMAN [human] — `src/nl_shell/secret_filter.py:130` and ADR-0030 lines 38-39 ("Bare tokens stop at whitespace or `,;)]}`"). This is documented behaviour, but it leaks the tail of a recognized credential, and it is unclear whether it meets the brief's rule to "omit if the sanitizer cannot safely interpret it":
  - `PASSWORD=hun,ter2` → `PASSWORD=<redacted>,ter2`
  - `TOKEN=abc;hunter2` → `TOKEN=<redacted>;hunter2`
  - `PASSWORD=pa)ss2word` → `PASSWORD=<redacted>)ss2word`
  - `PASSWORD=correct horse battery` (an unquoted .env value) → `PASSWORD=<redacted> horse battery`

  These characters are legal in real passwords. A human should decide whether a separator directly followed by more value-like characters should cause omission instead.
- NEEDS-HUMAN [human] — `src/nl_shell/secret_filter.py:119-120`. The lookbehind `(?<![\w."'\-])` deliberately skips the most common real-world forms. Each of these is returned unchanged on the patched tree:
  - prefixed names: `DB_PASSWORD=hunter2`, `GITHUB_TOKEN=ghp_…`, `AWS_SECRET_ACCESS_KEY=…`
  - CLI flags: `mysql --password=hunter2`
  - quoted headers: `curl -H "Authorization: Bearer hunter2"`, `{"Authorization": "Bearer hunter2"}`
  - escaped JSON: `{\"api_key\": \"hunter2\"}`

  `tests/test_secret_filter.py:337-338` pins `X_TOKEN=value` as clean. ADR-0030 documents all of this ("whole identifier", "Unquoted `Authorization: Bearer`"). The brief asks for "at least" the listed names, and the threat-model Medium row (`.oss-scanner/threat_model.md`) now counts these as accepted residual risk. The tests don't show whether that is fit for purpose; a human must decide when signing off. A green suite does not mean these forms are covered.
- NEEDS-HUMAN [human] — `src/nl_shell/secret_filter.py:121`. `_PEM_MARKER` requires `PRIVATE KEY-----` with nothing after `KEY`. An armored `-----BEGIN PGP PRIVATE KEY BLOCK-----` … `-----END PGP PRIVATE KEY BLOCK-----` is therefore not recognized and passes through whole. It also does not trigger omission. The ADR says "PEM", so this is outside the documented scope, but the gap should be named so it is not assumed to be covered.

**Not refuted:** cross-header overlap (the iteration-1 finding is fixed at `:169-174`, and `PASSWORD="TOKEN" = …` and `TOKEN=a/PASSWORD=` both omit the item), nested or mismatched PEM markers, unterminated quotes, non-ASCII bare values, oversize items, secret, unknown and case-variant labels, and the clean-room path. I saw no catastrophic-backtracking risk in the regexes.

<!-- pdca:leaf-complete -->
