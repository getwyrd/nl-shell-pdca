Attacker-reachable inputs touched — model proposals steered by untrusted text, including nested shell source, wrapper arguments, redirects, and bytes supplied by pipes, here-documents, or here-strings. The same gate rules apply to typed commands.

- NEEDS-HUMAN [impl] — **High** — `targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:803`. Whoever steers a proposal controls APT's arguments. The new data-name exemption clears inherited stdin evidence for every `apt` or `apt-get` argument list, including options that select configuration with executable hooks. A hook that inherits stdin can therefore escape the §5 hard refusal. A classifier-only test can pass the literal arguments `["--config-file", "review-fixture.conf", "check"]` to `input_after` with inherited stdin and assert that the evidence remains set. An isolated check of the target function returned `inherited=False` for `apt-get`. The APT fixtures at `tests/test_gate_bash_stdin.py:759` cover ordinary installs. Preserve those cases and require a reviewed argument form before applying the exemption.

The frozen C4 evidence shows 798 passing patched tests and 445 failures after reverting the fix. The bundle covers both origins, inherited feeds, wrapper exceptions, and brace expansion. The isolated check exercised the gate's exemption decision without running APT.

<!-- pdca:leaf-complete -->
