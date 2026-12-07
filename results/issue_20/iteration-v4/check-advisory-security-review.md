# Advisory security review — issue 20 / filter-secrets-before-context

**Attacker-reachable inputs touched:** threat model "Where untrusted input enters" item 1, command output (stdout/stderr). It reaches `Repl._propose` as `StateItem.text` and passes through the new `secret_filter.disclose` (`src/nl_shell/secret_filter.py:104`, called at `src/nl_shell/repl.py:339-343`). From there it goes to the backend request, the `:context` replay and the clean-room retry. Today the only producer is the trusted exit-status item (`src/nl_shell/repl.py:324-328`), so every finding below is **latent**. It becomes live when #11 feeds captured output into this boundary. The user-typed request is trusted and the ADR leaves it unscrubbed on purpose, so it is not a finding.

## Findings

- NEEDS-HUMAN [impl] — **Low** (availability; the threat model's scale has no denial-of-service row, so this is the closest rating) — `src/nl_shell/secret_filter.py:26`. **Input and who controls it:** captured command output, controlled by the text-only attacker (any program or file content the user prints). **What goes wrong:** in `_OPTIONS`, the pattern `(?<![\w-])-+` is followed by a prefix alternative `[A-Z0-9_-]+[-_](?:TOKEN|…)` that can also consume hyphens. On a long run of hyphens the two backtrack against each other, so the cost grows with the square of the run length. `_disclose_line` runs this regex on every line (`:61`), and the 64 Ki code-point cap (`:106`) does not stop it, because a single line under the cap is already slow enough. Every `@` request blocks the REPL thread again for each such item. **Reproducer** (measured on the patched tree, CPython ≥3.12): `secret_filter.disclose("-" * 65536)` takes **33.7 s**. A run of 16 000 hyphens takes 2.0 s, and 8 000 takes 0.5 s, which matches quadratic growth. `printf '%065536d' 0 | tr 0 -` produces such an output. Other shapes I tried stay under 10 ms each: `"_"*n`, `"a-"*n`, `"-"+"_"*n`, `"Bearer"+" "*n`, `"TOKEN "*n`. `_FENCE_START`/`_NAMES` are linear. **Fix:** make the hyphen run atomic or bounded, for example `-++` (possessive; Python ≥3.11 is fine since `requires-python >= 3.12`) or `-{1,4}`. Also drop `-` from the option prefix class or make it non-overlapping. Add a test that checks a 64 Ki-hyphen item is disclosed within a small time budget. The patch's tests cover only the friendly size path (`test_label_and_code_point_admission` uses `"é"`, which never reaches the slow branch).

- NEEDS-HUMAN [human] — **Medium if a human decides it is covered, otherwise out of scope** — `src/nl_shell/secret_filter.py:24-25`. Field recognition accepts only the underscore spelling of `API_KEY`. So `api-key: CANARY`, `Api-Key: CANARY` and `apikey=CANARY` are **passed verbatim** to the model and to `:context` (confirmed: `disclose` returns them unchanged). Hyphenated siblings such as `client-secret:` and `access-token:` happen to be omitted, because the bare `SECRET`/`TOKEN` names match. `api-key` is the odd one out, because `KEY` alone is not a name. The brief and ADR-0030 count hyphenated spellings only for long options and leave out "unlisted key/header names", so the patch follows its spec. A human should decide whether the `Api-Key` header and the `api-key:` config key belong on the covered list. Adding them would be a one-line change to `_key`/`_FIELDS`, plus a test row.

## Checked, no finding

- **Clean-room retry** (`src/nl_shell/repl.py:337-365`): `items` is filtered once, before the loop. The privileged retry takes its subset from the already-disclosed list, so a trusted credential is not restored on retry, and the labels stay the same (`StateItem(item.label, disclosed)`). The `untrusted` positions shown in the consent UI index the items that were actually sent. `test_clean_room_uses_disclosed_items_and_replays_latest_request` covers both backend calls and the replay.
- **Fail-closed paths I probed** (all return `None`):
  - `TOKEN=x\r` on the last line;
  - `PASSWORD=x\x1b[K` (non-SGR CSI);
  - an OSC prefix;
  - a ZWSP suffix;
  - `password: x  # comment`;
  - an indented continuation after a blank line;
  - `TOKEN=a<SGR>\n<more>`;
  - a second, truncated PEM block after a complete one;
  - `MY-PASSWORD=` style keys that are recognized but don't parse.
- **Quoted values:** a quoted value followed by a less-indented or tab-indented line keeps that next line. The quoted value itself is fully closed and redacted, so no fragment of the credential survives.
- **Out of scope as written:** one-hyphen pseudo-fences (`-BEGIN RSA PRIVATE KEY-`) and a bare `PRIVATE KEY` header without `--` are not recognized, so their bodies pass through. ADR-0030 explicitly excludes lookalike spellings and non-SGR obfuscation, so these are not findings.
- **Threat-model edit** (`.oss-scanner/threat_model.md:386-394`): it keeps ADR-0025 source exclusion at High and filter misses at Medium, which matches the brief's required distinction. It does not lower the rating of any screen-only (secret-labelled) leak.
- **ADR-0016 row change:** this tightens things. It goes from six exempt names to validated `LANG`/`TERM` labelled `untrusted`, and nothing is promoted.
- **Gates:** C4 is red→green (52/52), T3 passes in full (1496 passed), and host docs/ADR index are OK.
<!-- pdca:leaf-complete -->
