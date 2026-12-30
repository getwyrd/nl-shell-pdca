Attacker-reachable inputs touched: model-proposed command text (including commands steered by file contents, names, output, environment and session state); selected target allowlist bytes and path in an unverified checkout.

No finding. Checked option and operand matching, stdin and here-input handling, target-file containment and size limits, and preservation of higher classes and rejection for hostile proposals. An allowlist match still reaches the fail-closed live step as `mutating`; the patch does not authorize execution. The patch's tests exercise hostile shapes and higher-class outcomes, and the recorded C4 and T3 gates pass.

<!-- pdca:leaf-complete -->
