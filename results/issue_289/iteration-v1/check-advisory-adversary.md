# Adversarial review — issue 289 / bashwalker-0.2.1

Reproduced at `$PDCA_TARGET` using the instance venv (bashwalker 0.2.1):
`tests/test_bashwalker_pin.py tests/test_policy_gate.py` gives 181 passed, the same as the C4 green leg.

- **Evidence (C4) holds, but it is narrow.** `gate-logs/C4-verify.log` shows the red leg failing only at `tests/test_bashwalker_pin.py:31` (pin `==0.2.0` against installed 0.2.1). That is the intended red, and it exercises the real `pyproject.toml` and the installed metadata, not a copy. The `_tree_counts` hunk (`tests/test_policy_gate.py:337-338`) is test-only. The revert keeps `tests/`, so C4 never shows its red. That red rests on the brief's Plan-time observation plus T3 (2113 passed, `gate-logs/T3-suite.log`). I could not refute it: the probe below shows that `echo hi >\⏎&3` now counts 1 in both the oracle and the walker.
- NEEDS-HUMAN [impl] — `tests/test_policy_gate.py:337-338`: the new oracle comment says "Bash removes unescaped backslash-newlines before parsing", and the regex removes them everywhere, including inside a comment. Bash does not do that there. Failing case: `"# c \\\necho y"`. Real bash runs `echo y` (checked with `printf '# c \\\necho y\n' | bash`, which prints `y`). Production 0.2.1 `shell_layer` reports 1 invocation. The patched `_tree_counts` returns **0**, because joining the lines turns `echo y` into part of the comment. No input in the current corpus triggers this, so the suite is green. Still, the oracle now disagrees with both bash and the walker on a valid input, and the first time a corpus string contains `#…\⏎` the test will flag the walker as wrong when it is right. Fix: narrow the comment so it doesn't claim to match bash in every context, or skip `#`-comment spans. Single quotes, `<<'E'` bodies and `"…"` matched in my probe (oracle = walker), so this one context is the only mismatch I found.
- NEEDS-HUMAN [human] — `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`: the patch says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) required "…or did not if the diff is empty". Nothing in my inputs (patch, brief, gates) shows the verdict-diff result; build notes are withheld from me. Before sign-off, check that the 0.2.0→0.2.1 corpus diff in build notes is non-empty and that every looser verdict is listed with a reason. If the diff is empty, this ADR sentence is false.
- `gate-logs/T2-threat-model.log` is `unverifiable` (exit 77) because `pyproject.toml` changed without a threat-model edit. The brief explicitly says to name no version in `.oss-scanner/threat_model.md`, so leaving it untouched matches the brief. This is not a refutation. The human only needs to confirm that 0.2.1's behaviour changes (#126/#127/#128) don't shift a trust boundary the threat model describes.
- Attempted and could not refute:
  - pin test tautology: check (1) compares against `importlib.metadata.version`, so the test can't pass if the install doesn't match;
  - tree-sitter pins: unchanged, and checked against `requires("bashwalker")` at `tests/test_bashwalker_pin.py:32-33`;
  - escaped-backslash handling: `echo a\\⏎b` counts 2 in both oracle and walker, and `echo a\\\⏎b` counts 1 in both;
  - whether `re` is imported: yes, `tests/test_policy_gate.py:12`;
  - scope creep into `src/`: none.

<!-- pdca:leaf-complete -->
