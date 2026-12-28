Attacker-reachable inputs touched — model-proposed command and script text, command output read by `xargs`, file names enumerated by `find`, and shell state and environment affecting command lookup and startup.

- NEEDS-HUMAN [impl] — High (coverage of privileged-step classification), `tests/test_gate_runtime_forwarding.py:751`. The real-shell comparison gives `xargs` only empty stdin and never enables replacement mode. The replacement tests at `tests/test_gate_runtime_forwarding.py:468` check the classifier alone. Command output controlled by an attacker can supply the discarded `$0` slot, whose cardinality determines which word becomes the executable. A harmless runtime check is to pipe `one two\n` into `xargs -I@SLOT@ dash -c 'printf "slot=<%s>\narg=<%s>\n" "$0" "$1"' @SLOT@ fixed`. It reports one slot containing `one two` followed by `fixed`. Add that populated-input case to the runtime comparison and assert the slot and the following argument separately.

The source review found no confirmed implementation regression. The frozen C4 and T3 results passed. The review checked the source coverage guards, command lookup and loader guards, `find` terminators, sudo refusals, and shared work limits.

<!-- pdca:leaf-complete -->
