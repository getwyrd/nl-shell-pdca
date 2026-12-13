# Issue #198 build status

The requested red leg is blocked by the folded #204 contract on the assigned base `eff3be440408dfd979a51e3826074b782ac94358`. The base carries the required bashwalker 0.2.0 and tree-sitter-bash pins (`pyproject.toml:17–22`). The brief requires the literal no-keyword call `classify("foo <<<x")` to return a behavioral verdict without Decision C on that base (`brief.md:6–7,16–17`).

The public classifier defaults `target_id` to `None` and loads the command policy before parsing (`src/nl_shell/gate/__init__.py:138–168`). The loader raises for that value (`src/nl_shell/gate/rules.py:218–225`), and the public boundary returns privileged and rejected with `could not class` (`src/nl_shell/gate/__init__.py:134–149`). The spec requires this behavior and #204's tests explicitly cover omission (`docs/design/specs/policy-gate/v1.md:128–134`, `tests/test_gate_commands.py:423–438,464–470`). The same early failure applies to any no-keyword fallback for the other two anchors.

A diagnostic run through the configured T3 runner (`pdca.toml:960–961`, `docs/INTEGRATION.md:57–61`) executed one pytest on that exact base. It called the production classifier directly and did not execute any shell input.

| Call on folded #204 | Result |
| --- | --- |
| `classify("foo <<<x")` | `privileged`, rejected, `could not class`, `invalid or missing target` |
| `classify("foo <<<x", target_id="ubuntu-26.04")` | `mutating`, accepted, `not allowlisted` |
| `classify("ls -la", target_id="ubuntu-26.04")` | `mutating`, accepted, `not allowlisted` |
| `classify("cat", target_id="ubuntu-26.04")` | `mutating`, accepted, `not allowlisted` |

## Test refutation

- **Genuine red** — No. The production tree is still at the folded baseline. The required bare call fails before the walker. The explicit-ID controls show a behavioral baseline is available if Plan authorizes the existing keyword. No post-fix test evidence exists.
- **Production path** — The diagnostic calls the real public classifier. The bare call reaches the real policy loader and returns before parsing. The explicit-ID controls reach command assessment (`src/nl_shell/gate/__init__.py:157–168,193–200`).
- **Fixture includes the fault** — The diagnostic supplies all three literal inputs, including the actual here-string. The missing target precludes the stdin path in the bare call. The control confirms the parser accepts the here-string with the existing explicit target (`src/nl_shell/gate/__init__.py:157–168`, `src/nl_shell/gate/rules.py:263–282`). The fixture allowlist has yet to be added.

Plan can authorize the existing `target_id` keyword on both legs for the here-input anchor. The fixture anchors can use `target_id` on red and the new explicit `target` keyword on green. Keeping the original anchor requires a baseline that can class an omitted-target call before #198. Counting Decision C as a behavioral failure or patching the baseline loader inside the test would hide the gap.

The focused #204 Decision C regression run through T3 also passed all 10 cases, including omitted selection (`tests/test_gate_commands.py:423–438,464–470`). This confirms the known baseline contract. The diagnostic is working evidence only. No `patch.diff` or `tests/test_gate_allowlist.py` was produced, and target commit hooks had no patch to check.

The separate full T3 baseline run was interrupted after the focused runs established the blocker. It had reported two failures in progress and did not produce a final summary.
