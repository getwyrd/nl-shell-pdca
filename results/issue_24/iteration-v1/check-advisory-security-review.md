Attacker-reachable inputs touched: none.

No attacker-reachable input touched: the diff adds only an offline pytest corpus validator at `tests/test_sudo_pty_vectors.py:58-117`; it adds no runtime reader, shell execution, model input, or confirmation path. The fixed corpus path is absent on the reviewed head, so the test fails before it can validate any file contents. No security finding.

<!-- pdca:leaf-complete -->
