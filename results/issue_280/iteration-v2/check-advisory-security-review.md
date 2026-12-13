# Advisory security review: issue 280 / bashwalker-0.2.0

**Attacker-reachable inputs this diff touches:** threat model "Where untrusted input enters" item 5, the model's proposal. Typed input goes down the same path. The patch adds no new code on that path. It changes how the gate parses: the pinned walker goes from bashwalker 0.1.5 / tree-sitter 0.26.1 to 0.2.0 / 0.27.0 (`pyproject.toml:20-21`), and every `nl_shell.gate.classify` call depends on that parser. The rest of the patch is tests (`tests/test_bashwalker_pin.py`, `tests/test_policy_gate.py:248-249,345-347`) and docs (`.oss-scanner/threat_model.md:26-30,206-219`, ADR-0029 `:60-61`). Nothing an attacker controls reaches those.

## What I checked

- **Did any verdict get looser?** This is the "What must hold" property at risk: "the gate assumes nothing is safe until it has proof", plus ADR-0029's rule that a bump never loosens a verdict without a listed reason. I did not see build-notes, so I ran my own diff:
  - **Setup.** The target's `nl_shell.gate.classify` ran under bashwalker 0.1.5 + tree-sitter 0.26.1 (the uv cache, Python 3.13) and under 0.2.0 + 0.27.0 (`nl-shell-pdca/.venv`, Python 3.14).
  - **Corpus.** 6,603 strings: every string literal in `tests/`, plus the brief's five prefixes × 10 redirect operators × 7 descriptors × 10 targets. The targets include `/dev/fd/3`, `/proc/self/fd/3`, `$x`, `../f` and `/dev/tcp`. I added my own probes: `coproc …`, `[ "$(rm x)" = y ]`, `[ -f x ] 2>&3`, `[ -f x ] > /dev/fd/3`, `[ a ] && sudo rm -rf /`, `a=$(coproc cat)`.
  - **Origins.** Each string ran with `origin="proposal"` and with `origin="typed"`, 13,206 verdicts in all.
  - **Result:**

    | Unchanged | Reasons changed only | Stricter | Looser |
    |---|---|---|---|
    | 13,100 | 86 | 20 | **0** |

    All 20 stricter verdicts are proposals that are now rejected:
    - 18 are `[ … ] test the walker cannot split into words`, mostly TOML text such as `[model]`.
    - 2 are `assignment to a name that is not a bash identifier`.
    - 1 is `word joined to the [ or ] of a [ ] test`. It appears together with the first reason on one input, so it is not counted again.
  - **Caveat.** The command layer is still a stub (`src/nl_shell/gate/rules.py:26-28`, every invocation is `mutating`), so few verdicts could move at the class level. The real exposure is in reject flags and in redirect and untrusted-feature handling, and those are what the corpus exercises.
- **The new `[` invocation.** `[ -f x ]` now gives one invocation (reason `not allowlisted` instead of `no simple command to class`). The class stays `mutating`. Redirects on a `[` test (`2>&3`, `> /dev/fd/3`) are still rejected under 0.2.0, so fd 3 stays unreachable (property 4). `coproc` is now flagged as untrusted, which confirms the threat-model sentence added at `.oss-scanner/threat_model.md:212-213`.
- **The new test (`tests/test_bashwalker_pin.py:13-27`).** Every way it can break makes the test fail, never pass by mistake:
  - The lookahead regex keeps `tree-sitter` from matching `tree-sitter-bash`.
  - If `requires()` returns nothing, or lists a different spelling or a marker, the equality fails.
  - C4 shows it red on the old pins and green on the new ones (`gate-logs/C4-verify.log`).
- **The `_tree_counts` change and its new corpus entries (`tests/test_policy_gate.py:248-249,345-347`).** They now cover a `[` test that holds a command substitution and a `[` test inside an `if`. That closes the coverage gap raised in round 1. The full suite is green: 1506 passed, 1 skipped (`gate-logs/T3-suite.log`).
- **The threat-model edit.** It describes what the code does. It moves no trust boundary and weakens no "must hold" property. T2 passes (`gate-logs/T2-threat-model.log`).

## Findings

No security findings for this diff: no looser verdict, no new reachable failure, no trust boundary moved.

The rest is outside this diff's scope and is not filed as a finding. `[ a ] && sudo rm -rf /` is classed `mutating` under both versions, only because the command layer is still a stub (#197/#198). That is existing, tracked work, not something this bump caused.

<!-- pdca:leaf-complete -->
