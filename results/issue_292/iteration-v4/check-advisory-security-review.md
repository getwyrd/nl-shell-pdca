# Security review (advisory): gate-classify-literal-bash-stdin (#292)

**Attacker-reachable inputs this diff touches:** the command text the gate classifies (threat model "Where untrusted input enters" item 5 for model proposals, and typed text through the same gate). In particular, the clean Bash launcher's here-string or quoted here-doc body, and the outer redirects around it, which can now lower the verdict from `destructive`/unreadable-code to the nested script's own class (`src/nl_shell/gate/rules.py:298-318`, `:590-606`, `:728-740`; `src/nl_shell/gate/__init__.py:199-200`, `:248-279`).

## Findings

No finding at any threat-model severity. The patch keeps "The gate assumes nothing is safe until it has proof" in every case I tried. I found no way to get a privileged or destructive step classed lower, and no way to make what runs differ from what is classified.

## What I checked

I ran the patched classifier (`gate.classify(..., target_id="ubuntu-26.04")`, both origins) against the harness venv with bashwalker 0.2.1 installed:

- **Which feed gets classified, and redirect order** (`rules.py:298-318`). Only `herestring_redirect`/`heredoc_redirect` on fd 0 or no fd count as the feed, and the last one wins. Any non-§2-exempt redirect drops the proof. The only exempt forms (`parse.py:121-142`) are `2>&1`, `1>&2`, `>&2` and output to `/dev/null`:
  - `<<< 'true' 2>/dev/stdin`, `<<< ':' 0<&0`, `<<< 'true' > out.txt` and `<<< 'true' 0>/dev/null` all keep `destructive` plus the unreadable-code reason.
  - `0>/dev/null <<< 'true'` is rejected as unparseable.
  - The `/dev/stdin` case matters most. Because Bash 5.1+ pipes small here-strings, it would let stderr write back into the script stream. It is not exempt, so it stays opaque.
- **Exported names that change how Bash reads the rest of the script** (`__init__.py:248-279`):
  - `POSIXLY_CORRECT`, `BASH_COMPAT`, `SHELLOPTS`, `BASH_ENV`, `ENV`, `PS4` and `UID` all keep the floor. The walker flags them as untrusted and `_preserves_script_stdin` rejects any `layer.untrusted`.
  - `LANG`, `LANGUAGE` and `LC_*` are blocked by `_stream_safe_export`, including the `$'true\nexport LC_ALL=C'` spelling.
  - `TEXTDOMAINDIR` and `IFS` come out `session-altering`, the same as direct, which is harmless: `LC_MESSAGES=C` and only literal words follow.
- **Commands that could read the stream.** The allowlist is only `:`, `true`, `false` and `export` with literal operands, plus a single whole-script `env -i … true` chain. Readers, external commands, internal redirects, functions and process substitution keep the floor, and the bundle tests cover them (`tests/test_gate_bash_stdin.py:538-566`).
- **How the walker decodes the feed vs. what Bash runs:**
  - `$'…\x00…'` (where Bash truncates at the NUL) keeps the floor.
  - `"true\\"` and a here-doc body ending in a backslash (backslash-newline continuation) are untrusted, so they keep the floor.
  - Text after the here-doc terminator is classified as outer commands (`rm -rf x` gives `destructive`).
- **Wrapper and elevation context** (`rules.py:728-740`, `:530-538`):
  - `sudo` keeps `privileged`, rejected, with `forbidden stdin feed`. A vector covers it.
  - `exec`, `command`, `time`, `nohup`, `X=1` prefixes and function bodies keep the floor.
  - A subshell, a `;` list, `&` and an outer pipe (where the here-string overrides the pipe) are ordinary verdicts matching direct `true`. That is correct: the walker gives the effective stdin.
  - `-c` together with a here-string stays opaque, because `literal_script` takes only the stdin path once a literal feed exists.
- **Resource use.** `<<< 'while true; do :; done'` is `mutating`, the same as the direct command, so there is no new exhaustion path. The shared walker and command budgets work across `-c` and stdin (`test_stdin_and_c_share_allowances`), and I re-ran both mixed pairs as decision C.
- **Test coverage.** The bundle test checks the attacker-reachable negative cases, not just the friendly path. That includes unproven feeds and streams, locale exports, the descriptor rejection, forbidden elevated feeds and budget sharing.
  - One small gap: `<<< 'true' 0>/dev/null` (exempt operator on fd 0, opaque today because the walker drops the literal stdin fact) has no assertion. It is not attacker-exploitable: at worst Bash reads an empty script and runs less than was classified. So I am not filing it as a finding.

The threat model (`.oss-scanner/threat_model.md:244-250`) and spec §4.1 are updated to match the new behaviour, and T2 passed. AGENTS.md has no reviewer deferral protocol that applies here.

<!-- pdca:leaf-complete -->
