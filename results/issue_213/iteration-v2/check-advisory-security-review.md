Attacker-reachable inputs touched: model-proposed command text, including clean-launcher scripts assessed within it; untrusted command output or file text can steer that proposal.

No findings. Checked the two backtick findings at `src/nl_shell/gate/__init__.py:237-245` for both origins and nested assessment. The tests cover malicious nested substitutions and unquoted here-document bodies, including clean-launcher scripts; the new branch rejects them without lowering the existing class.

<!-- pdca:leaf-complete -->
