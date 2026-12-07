# Adversarial review: issue 20 / filter-secrets-before-context

**Evidence attack.** I re-ran the C4 evidence and could not refute it. In `gate-logs/C4-verify.log`, both `test_foreground_state_disclosure` params fail on the pre-fix tree, and the failure is the raw `ACCESS_TOKEN=synthetic-foreground-value` reaching the backend and `:context`. The test drives the real `Repl.run()` and replaces only `_state_items` (`tests/test_secret_filter.py:311`). The filter runs inside `_propose` before `json.dumps` and `_last_input` (`src/nl_shell/repl.py:339-348`), so the test exercises the production path, not a copy of it. The `screen_only` assertion is not part of the red: the `PROMPT_LABELS` filter already dropped secret-labelled items before this patch. This is acceptable because the credential assertion carries the red. No other model sink uses `_state_items()`: `Diagnosis.state_item` (`src/nl_shell/reader.py:165`) is not wired in yet. T3 is green.

**Fix attack.** I ran `scrub_output` directly against the patched `$PDCA_TARGET/src` with these inputs:

- NEEDS-HUMAN [impl] — The overlap guard has a gap, and a recognized field leaks. At `src/nl_shell/secret_filter.py:85-88`, a header that starts inside the previous *quoted* value is skipped with `continue`. The code assumes that header lies entirely inside the redacted span, but a quoted key can share its closing quote with the value. Two concrete inputs:
  - `scrub_output('PASSWORD="TOKEN" = hunter2')` returns `'PASSWORD="<redacted>" = hunter2'`.
  - `scrub_output("PASSWORD='TOKEN'\t: sk-live-abc")` returns `"PASSWORD='<redacted>'\t: sk-live-abc"`.

  `"TOKEN" = hunter2` is itself a covered form under ADR-0030 (paired-quoted name, optional horizontal whitespace, `=`). Its value is now disclosed when the ADR says an ambiguous recognized value should cause omission (ADR lines 98-104 of the new file). Fix: in the `quoted` branch, return `None` whenever `header.end() > cursor`, as the bare branch already does. Add both inputs to the `None` vectors in `test_foreground_output_policy`.
- NEEDS-HUMAN [human] — The field-boundary rule leaves out the most common real-world credential spellings. The lookbehind `(?<![A-Z0-9_-])` at `src/nl_shell/secret_filter.py:20`, pinned by the ADR and by the `MY_TOKEN=ordinary` control at `tests/test_secret_filter.py:361`, means all of these pass through unchanged:
  - `DB_PASSWORD=hunter2`
  - `GITHUB_TOKEN=ghp_abc`
  - `export SECRET_KEY=abc`
  - `mysql --password=hunter2`
  - `curl -H "X-Auth-Token: abc123"`
  - `Proxy-Authorization: Bearer abc123`
  - `X-API-KEY: abc`
  - `aws_secret_access_key = …`

  This matches the ADR, so it is not a defect in the code. But `.oss-scanner/threat_model.md:382-384` (patched) now describes the residual risk as "arbitrary or encoded secrets". Prefixed and hyphenated field names are neither arbitrary nor encoded. A human should decide whether the boundary rule, or the threat-model wording, is fit for purpose. The brief itself says sign-off must review exactly which forms are retained.
- Minor, not a leak: `_scrub_pem` uses `str.splitlines` (`src/nl_shell/secret_filter.py:51`), which also splits on `\x85`, ` ` and ` `. `_UNSAFE` (`:31`) does not reject those characters. So `'x\x85-----BEGIN PRIVATE KEY-----\n…'` is accepted and redacted to `'x\x85<redacted>'`. Per the ADR, a marker that does not occupy its own LF/CRLF line should cause omission. The result fails safe because the key body is still removed, so I am not escalating it.
- Other attacks that held up:
  - unterminated and missing values (`TOKEN: "unterminated`, `TOKEN=` at end of text) return `None`
  - NBSP and ` ` adjacent to values return `None`
  - malformed or tab-separated PEM markers return `None`
  - consecutive PEM blocks are redacted
  - an encrypted PEM with headers is redacted
  - a header inside a quoted value (`PASSWORD="x TOKEN=y" leak`) is handled correctly
  - a bare value overlapping another field returns `None`
  - Basic auth and URL userinfo pass through unredacted, which the ADR documents as out of scope.

**Verdict attack.** The `check-gates.json` T2 row says the threat model was updated, and it was. My only objection to the verdict is the threat-model wording covered by the [human] bullet above. Apart from the overlap leak ([impl]), the C4 and T3 pass claims hold.

<!-- pdca:leaf-complete -->
