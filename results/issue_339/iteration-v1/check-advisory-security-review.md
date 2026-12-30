Attacker-reachable inputs touched: model-proposed command text and its stdin feeds, including attacker-controlled file contents, command output, and shell state.

- No finding. These inputs reach the new shell-opener classification and nested script assessment; I checked literal and opaque feeds, option ambiguity, nested openers, cwd changes, and the patch's adversarial tests for both origins. The frozen C4 and T3 gate evidence reports passing tests.

<!-- pdca:leaf-complete -->
