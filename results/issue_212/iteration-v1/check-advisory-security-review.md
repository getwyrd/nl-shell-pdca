Attacker-reachable inputs: model-proposed command text and typed shell commands, including redirects, here-documents, here-strings, and pipelines.

No finding. These inputs reach the policy gate at `src/nl_shell/gate/__init__.py:263`; checked the second walk, feed-preserving redirects, conservative fallback, and both-origin tests in `tests/test_policy_gate.py:552`. The frozen C4 evidence reports the new tests red before the fix and green after it; T3 reports the full suite green.

<!-- pdca:leaf-complete -->
