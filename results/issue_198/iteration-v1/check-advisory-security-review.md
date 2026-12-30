Attacker-reachable inputs touched: model-proposed command text and argv; shell aliases, functions and PATH state; file contents and paths used as selected-target allowlist policy.

No finding. These inputs reach `gate.classify` and `allowlist.load`/`allowlist.assess`; checked malformed and escaping policy, hidden or nonliteral arguments, changed command resolution, terminal stdin aliases, here-input, and preservation of higher classes and rejections. An allowlist match still becomes `mutating` at the live-resolution stub, and the patch's tests cover the attacker-reachable cases.

<!-- pdca:leaf-complete -->
