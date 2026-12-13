# Security review (advisory): issue 280 / bashwalker-0.2.0

**Attacker-reachable input touched:** model proposals (threat model item 5) and typed input, both classified by `nl_shell.gate.classify`. Their parse layer changes because `pyproject.toml:20-21` moves the pinned walker to bashwalker 0.2.0 and tree-sitter 0.27.0. No other hunk is on a runtime path. The other changes are tests (`tests/test_bashwalker_pin.py`, `tests/test_policy_gate.py:248-249,345-347`) and docs (`.oss-scanner/threat_model.md:211-217`, ADR-0029:60-61).

Rubric: `.oss-scanner/threat_model.md`. Relevant properties are "The gate assumes nothing is safe until it has proof" (1)–(6), `:206-232`. The severity scale is at `:375-408`. AGENTS.md has no reviewer protocol or tracked deferrals.

## What I checked

- **Size of a possible loosening.** The command layer is still a stub that fails closed: every simple command is at least `mutating` (`threat_model.md:231-232`; `src/nl_shell/gate/rules.py:26-28`). So the bump cannot lower a class below `mutating`, and nothing can run without a confirm. A walker regression could only loosen four things: the proposal `rejected` flag, redirect acceptance (fd 3), trusted vs. untrusted tree, and stdin facts.
- **Spot-checks against 0.2.0.** I ran the gate from the target source with the instance venv (bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1), using both `origin="proposal"` and `origin="typed"`:
  - `coproc sudo x` and `coproc x { sudo y; }` are untrusted ("coproc … subshell the walker does not model") and the proposal is rejected. This matches the new wording at `threat_model.md:212`.
  - fd-3 escapes stay rejected under the new single-bracket invocation: `[ -f x ] >&3`, `[ -f x ] 3>&1`, `[ -f x ] > /proc/self/fd/3` and `[[ -f x ]] >&3`. Property (4) holds.
  - These are untrusted: `[ -f x` (missing token), `[[ a` (syntax error), `[ -f x ] <<< "$(sudo y)"` and `[ $(sudo x) ]`.
  - `[ "$(sudo rm x)" = y ]`, `if [ -f x ]; then sudo y; fi`, `[ -f x ] && sudo y` and `x=$(sudo y) [ -f x ]` are all `mutating` (confirm), with no internal error or decision-C surprise. The last one gets an extra stricter reason ("command word is not a literal: [").
- **Rule 2 invariant, property (2).** `_tree_counts` at `tests/test_policy_gate.py:345-347` counts `test_command` nodes whose first child is `[`, and not `[[`. This matches 0.2.0's one invocation per `[ … ]`. The two corpus entries added at `:248-249` cover the gaps raised in iteration 1: a command substitution inside `[` and `[` inside an `if` condition. T3 shows the full suite green (`gate-logs/T3-suite.log:42`, 1506 passed).
- **Pin test.** `tests/test_bashwalker_pin.py` checks that each pin is exact, unique, has no marker, extras or URL, and equals both the installed version and bashwalker's own tree-sitter requirements. This enforces ADR-0029's invariant that the gate runs on the walker version the project names. C4 is red before the fix and green after it (`gate-logs/C4-verify.log:53-56`).
- **Threat-model edit.** `threat_model.md:211-217` no longer names a version, so iteration 2's finding is resolved. The claim "the pinned bashwalker also treats `coproc` and misread `[[ … ]]` and redirect forms as untrusted" matches what I observed. It loosens no stated property: the rest of (1) is reworded, not weakened.

## Findings

No finding that breaks a property on the threat model's scale. The bump touches attacker-reachable classification, but the stub command layer bounds the effect at "confirm required". None of the attacker inputs I tried (fd-3 redirects, coproc, `$(…)` inside `[`, malformed `[`/`[[`) is accepted or rejected less strictly in a way that breaks properties (1)–(6).

- NEEDS-HUMAN [human] — Unconfirmed: only 0.2.0 is installed, so I could not compare it with 0.1.5. `pyproject.toml:20` changes how the gate reads every proposal (attacker-controlled, threat model item 5). The brief requires a 0.1.5→0.2.0 verdict diff with every looser verdict listed (ADR-0029 `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`). That diff is in build-notes.md, which this review does not see. The spot-checks above show 0.2.0's verdicts, not the delta. At sign-off, confirm that every looser `rejected` flag, accepted redirect or newly trusted tree in that list is a line 0.1.5 misread. Pay particular attention to any line where a proposal went from `rejected=True` to `False`, or where a redirect went from rejected to accepted.
- Informational, not a finding: bashwalker 0.2.0 was released 2026-12-10, the same day as this review. Dependencies are pinned by version, not by hash, which is existing practice. The threat model's supply-chain attacker (`:55`) is in scope. bashwalker is the project's own upstream (getwyrd), so a same-day adoption is the maintainer's call. AGENTS.md's 7-day cooldown applies only to Actions.

<!-- pdca:leaf-complete -->
