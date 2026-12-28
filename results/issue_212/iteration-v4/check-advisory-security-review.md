Attacker-reachable inputs touched: model-proposed Bash command text, including redirect operands and file names; hostile session state can affect what those operands name.

No security finding. These inputs reach the policy gate's stdin-feed refusal. I checked command and group redirects, `exec` rewiring, invocation matching, fail-closed paths, and the tests for both origins and no-feed controls. The frozen C4 and T3 gate evidence passes; no attacker-reachable test gap found.

<!-- pdca:leaf-complete -->
