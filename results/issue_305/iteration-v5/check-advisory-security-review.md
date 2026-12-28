Attacker-reachable inputs: untrusted model proposals, including nested shell text, wrapper arguments, and stdin feeds. Shell expansions can depend on attacker-influenced environment values and session state. The same classifier handles typed input.

- NEEDS-HUMAN [impl] — **High** `src/nl_shell/gate/rules.py:1381` and `src/nl_shell/gate/rules.py:681`. A steered proposal controls the words in a nested `find` expression. If expansion makes an apparent option value become an execution action, the new fallback looks for named elevation programs in the remaining words. It misses an unreadable command word at that action boundary, so the possible child retains the inherited feed without the §5 refusal. A synthetic command-layer test confirmed the difference: with the same ambiguous action and inherited stdin, a known feed recipient gets `forbidden stdin feed` and an opaque command candidate gets no feed refusal. Add the opaque case for both origins beside `tests/test_gate_bash_stdin.py:414` and assert the hard refusal.

The frozen C4 run passed all 632 focused cases with the fix and failed 335 with the production change reverted. The frozen T3 run passed 7,432 tests with two skips. The supplemental check isolated the command layer using synthetic walker facts.

<!-- pdca:leaf-complete -->
