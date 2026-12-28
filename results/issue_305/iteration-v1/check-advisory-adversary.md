# Adversarial review: issue 305

I could not refute the core code fix or its red→green evidence. The patch is incomplete because the required documentation is missing, and the shipped spec now contradicts the code.

- NEEDS-HUMAN [impl] — **The spec, threat model and architecture updates are missing.** `patch.diff` touches only `src/nl_shell/gate/__init__.py`, `src/nl_shell/gate/rules.py` and the test file. The brief's Scope requires the docs "in the same patch", and the rubric's Docs currency rule is a MUST. Still to update:
  - `docs/design/specs/policy-gate/v1.md:302` says "A feed to `SHELL` is not carried into `TEXT`". `src/nl_shell/gate/rules.py:769-772` now does carry it. `bash -c 'sudo ls $x' <<< y` (typed) is newly rejected with `forbidden stdin feed`, so the normative text is false.
  - `docs/design/specs/policy-gate/v1.md:159` still requires "ordinary stdin" for the `-c` launcher. It has neither the nested inherited-feed exception nor the unchanged root rule.
  - `docs/design/specs/policy-gate/v1.md:488-491` (§5) does not say that statements in a script inherit its feed. It also omits the `<&0` limit that the brief says to state: `{ sudo ls <&0; } </dev/null` cannot be told apart.
  - `.oss-scanner/threat_model.md:276-281` and `docs/design/architecture/08-crosscutting-concepts.md:70-71` are unchanged.
- **Unwarranted reading of `check-gates.json`.** `overall: pass` does not cover the gap above. `T2-threat-model` is `unverifiable` and non-gating, and its log says the threat model was not updated. `host-docs` checks immutability, links and the ADR index, not whether the spec agrees with the code.
- NEEDS-HUMAN [impl] — **A redirect inside a forwarding text is ignored, so a replaced stdin gains the new rejection.** Typed `L <<< "sh -c '\$0 ls </dev/null' sudo"` and `L <<< "sh -c '\"\$@\" </dev/null' _ sudo ls"` go from not rejected to rejected with `forbidden stdin feed`. Real bash gives the forwarded command `/dev/null` (checked with `readlink /proc/self/fd/0`). `run_forwarded` receives the shell's stdin, not the forwarded invocation's own (`src/nl_shell/gate/rules.py:1106-1116`), and `inherited` now counts as a feed at `:853`. This conflicts with the brief's "Must not gain the rejection: own redirect". It is a conservative false positive, and the direct `sh -c '$0 ls </dev/null' sudo <<< y` was already rejected before the patch. Either honour the redirect for the inherited feed or document the limit; no test covers it.
- NEEDS-HUMAN [human] — **An unreadable command word in a fed script still escapes the §5 rejection.** Typed `L <<< '$x ls'` is `privileged` but not rejected, while direct `$x ls <<< y` is rejected with `forbidden stdin feed`. Spec §5 (`docs/design/specs/policy-gate/v1.md:488-489`) covers "a possibly elevating unreadable command". In real bash, a nonliteral command word in such a script does read the feed. The walker reports `unknown` there, so `_stdin` (`src/nl_shell/gate/rules.py:463-484`) adds nothing. The brief deliberately excludes this ("Every other `unknown` is unproven and gains nothing"), so the builder followed instructions. Decide whether to accept it as a documented residual gap or open a follow-up issue.

## Attempted and not refuted

- **Evidence:** I re-ran `tests/test_gate_bash_stdin.py` on `$PDCA_TARGET` (217 passed) and on its base commit with the new test file (56 failed, 161 passed). This matches `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy of it.
- **Lowered verdicts:** I compared about 100 inputs before and after the fix, for both origins. None lost a reason or a rejection, or got a lower class. They covered wrappers, control flow, substitutions, descriptor copies, `find -exec`, nested launchers, split strings, forwarding, and commands that open a shell.
- **Launcher trap:** root launchers with a feed, and nested launchers with their own redirect, a pipe, a background `&` or a redirected group, keep their earlier verdict. The plain nested `-c` launcher stays `privileged` and becomes rejected.
- **Not re-run:** the full suite. I relied on the recorded `T3-suite` result for it.

<!-- pdca:leaf-complete -->
