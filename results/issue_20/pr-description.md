## Summary
**User impact:** nl-shell has no written rule for what it may pass on from your shell.
Nothing says which environment variables or which parts of a command's output may go
to the language models, appear in `:context`, or be saved to your session log. A
password or API token that shows up in your environment, in command output, or in a
command you type therefore has no defined protection. The upcoming state-capture and
session-log work also has nothing to test against.

This PR proposes that rule as ADR-0030. It is a design document only and changes no
code.

Reported in [#20](https://github.com/getwyrd/nl-shell/issues/20).

## What to look at
- **The new ADR:** `docs/design/adr/0030-env-and-output-secret-filtering.md`, status
  Proposed, and its row in the ADR index. It makes four decisions:
  1. Only two environment variables, `LANG` and `TERM`, are ever shown to a model. Both
     must be valid on the host, and users cannot add to the list.
  2. Recognisable credentials in command output, such as passwords, tokens, auth
     headers, passwords inside URLs, private keys and private file paths, are replaced
     with `[REDACTED]` before a model or `:context` sees them.
  3. Output that the sensitive-paths ADR (ADR-0025) already keeps on screen only stays
     that way.
  4. If a log entry would still contain a secret, it is reduced to metadata only. It
     keeps the record that the turn was untrusted and is never reused as history.
- **To evaluate it:** use the *Decision review* table near the end of the ADR. Each row
  takes an invented input, for example `export GITHUB_TOKEN=…`, a coloured `grep`
  hit, `git remote -v` with a token in the URL, `seq 1 200000` or a `sudo` prompt,
  and states the expected result. Check that the outcomes are what you would want.
- **Consequences** lists what the rules knowingly miss and the accepted false positives,
  for example `SECRETARY=alice` and `--tokenizer bert-base-uncased`. Weigh that
  trade-off before accepting the ADR.

## Root cause
The policy was deferred and never written. The architecture marks the environment
filter as **[OPEN]**, the session-log spec requires scrubbing but leaves the rules to
#20, and ADR-0025 leaves content-based detection to #20. Without the rules, #11 and #18
cannot write regressions that show a secret stays out.

## Fix
This adds one Proposed ADR and its index row. It also records the alternatives it
rejected:
- **Environment (§1):** a package-owned allowlist instead of a name denylist or a user
  setting. A denylist would admit unknown names by default, and an allowlist that users
  can extend would be a safety-affecting setting.
- **Output (§2–3):** matching on the visible text after removing terminal control
  codes, so a coloured match is still caught. Applied to the retained tail when output
  is truncated. Expected gaps (sudo passthrough, alternate screen, forwarded input) are
  not treated as failures.
- **Log (§4):** checking only `context` was rejected because a typed credential would
  remain in `input.text` and an executed one in `final`. Rewriting those fields would
  break their v1 meaning (the exact text). The ADR instead proposes a metadata-only v2
  record for these turns, which #18 must reconcile with the spec before implementation.
  Directory mode `0700` and file mode `0600` stay in place, and permissions do not
  replace scrubbing.

Not changed: production code, configuration, tests, existing ADRs, specs, the threat
model and the architecture text. The ADR does not claim that any of this is enforced
yet.

## Verification
- **Claim:** the ADR answers each open question with a concrete expected outcome, keeps
  ADR-0025 and ADR-0010 intact, names its residual risks and assigns the runtime
  regressions to follow-up issues.
- **Checked (gap exists on `main`):**
  - `docs/design/architecture/08-crosscutting-concepts.md:22`: the environment filter is
    `[OPEN]`.
  - `docs/design/specs/session-log/v1.md:25–29,57–62`: scrubbing is required but the
    rules are left to #20.
  - `docs/design/adr/0025-sensitive-paths.md:36–41`: screen-only output is defined, and
    content detection is left to #20.
  - `docs/design/adr/README.md:91`: the index ends at 0029.
- **Checked (current behaviour, for context):** `src/nl_shell/repl.py:316–345` captures
  only the exit status as state, and `src/nl_shell/repl.py:363–369` renders `:context`
  from the last model input. No captured output reaches a model today, so the lack of
  a leak now does not show that a filter works.
- **Checked (ADR answers them):** ADR-0030 §1–§4 and the *Decision review* table
  (post-patch lines 28–265) give an outcome for each case: unknown and secret-bearing
  environment entries, benign and secret output, ADR-0025 screen-only output, every
  JSONL text field, and the exact `input.text`/`final` fields.
- **Test:** none applies, because this is a docs-only design proposal with no runtime
  behaviour to fail before or pass after. The repo's docs checks pass with 84 links, no
  broken links, a 30-entry ADR index with no problems, and all checker unit tests
  passing. The pre-commit gitleaks hooks pass on both files. The runtime regressions are
  specified in the ADR's Consequences section: `tests/test_turn_pipeline.py` for #11,
  and `tests/test_session_log.py` for #18 and #79.

## Known gaps for the follow-up tests
These were reviewed and accepted as known limits of this proposal. The #11 and #18 test
vectors should settle them:
- A typed `curl -H "Authorization: …"` is stored verbatim.
- `$VAR` and redirection payloads (`--token "$GH_TOKEN"`, `--with-token < f`)
  over-match and produce a metadata-only record.
- URL userinfo over-matches on host:port followed by `@` in the path
  (`localhost:5173/@vite/client`), and the leftmost-colon case is ambiguous.
- The help-row exception misses long-only flags (`helm --password string`).
- It is unclear whether the `_FILE` exemption applies to YAML and JSON keys.
- The model's `TERM` can differ from the spawned `xterm-256color` default.
- JSON- or YAML-quoted `"Authorization"` and `Cookie` keys in output pass both
  matchers.
- Masking home-directory paths strips file locations from compiler and test
  diagnostics.

This is partial work toward #20. The issue should stay open until the M0.3 tests from
#11 land, so this PR references it without closing it.

Refs #20
