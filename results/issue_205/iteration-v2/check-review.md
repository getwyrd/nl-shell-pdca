**Task under review:** issue #205 (`gate-read-command-text`). When command text is readable — `bash -c`, `eval`, literal Bash stdin, `env -S`, runtime-command positions, arithmetic — the policy gate should assess it with the full direct-input procedure. An inner rejection or stronger class must not be hidden behind the opaque `destructive` floor. Unreadable code keeps Decision B, and every nested and sibling parse shares one work allowance.

**Review notes (re-derived independently):**
- **Environment.** I installed the target (`bashwalker==0.2.0`, `target/pyproject.toml:20`, with real tree-sitter-bash) into a venv in my cwd and ran everything against the real walker. No shim, no code-read.
- **Red→green re-run.** With the patch: 872 passed (`tests/test_gate_commands.py`, `tests/test_policy_gate.py`, `tests/test_gate_text.py`). With the production changes stashed and only the new test file kept: 55 failed / 30 passed. The two brief-mandated red anchors fail for the stated reason:
  - `test_reversal_anchor`: wrapped gives `destructive, OPAQUE, rejected=False` and loses `fixture leaf rejected`.
  - `test_walk_budget_shared_by_siblings`: no aggregate Decision C.
  - The gate log shows 57 failures. The extra 2 come from the edited existing tests. This is consistent.
- **Parity sweep (the invariant "nesting never lowers a decision").** I covered every `commands.toml` name × 11 argv shapes × {proposal, typed}. Each was wrapped as `bash -c`, `bash -c -e`, `eval`, `sudo bash -c`, `sudo eval`, `bash <<<`, `bash -s <<<`, `env -S`, `watch -x bash -c`, `bash -c …; :` and double-nested `bash -c 'bash -c …'`. Total: 37,026 cases.
  - **0 real lowerings** of class or rejection.
  - The only flagged rows were `env -S 'mkfs*'` vs an *unquoted* `env mkfs*`, where the shell globs. Against the like-for-like literal `env 'mkfs*'`, the two are identical.
- **Last round's findings are fixed:**
  - `sudo bash -c zsh` and `sudo eval zsh` now reject a proposal.
  - `bash -c -e`, `-c --`, `-c -`, `-c -o errexit` and `-c +o errexit` all keep `recursive removal`.
  - `fc -l` → `mutating`.
  - `printf … \| bash` and `bash -s < script` keep `destructive` / `runs code the gate cannot read`.
  - The extra unbudgeted parse in `reserve` is gone (`src/nl_shell/gate/__init__.py:51-56`).
- **New finding (budget calibration).** Each nested walk is capped at `_TEXT_WORK = 256` (`src/nl_shell/gate/__init__.py:44`). The total allowance is `2 × max_work` = 8192 (`:49`). As a result:
  - A *single* harmless readable `bash -c "<pipeline>; …"` of ~910 bytes (24 × `printf … | sort | uniq -c`) now gives **Decision C** (`could not class: work budget exceeded`, rejected even when typed). The same text typed directly is `mutating`, and the base gave Decision B (`destructive`, confirmable).
  - 17 sibling `bash -c 'printf x'` give Decision C, where the base gave B.
  - This fails closed, so it is not a security hole. It is a usability change from "confirm" to "refuse".
- **C5 symptom-guard smell test.** Nothing found. The patch removes the cause (it replaces the opaque floor with a real assessment, `src/nl_shell/gate/rules.py:393-401`). It adds no `hasattr`/`try: import` capability probe.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief has falsifiable red anchors, a C4 matrix and a scope. Caveat: the brief's "Held for this run" / prior-art check cites `ebac952`, but the patch was built on base `eff3be4`, which already carries #280 (`bashwalker==0.2.0`, `target/pyproject.toml:20`) and #204's grammar/effects rows. The human should confirm the hold was deliberately lifted and the prior-art check still holds on `eff3be4`. |
| C2 Reproduction (red pre-fix) | PASS | Re-run: the new `tests/test_gate_text.py` against pre-fix production code gives 55 failed. `test_reversal_anchor` (`tests/test_gate_text.py:85`) loses `fixture leaf rejected` and `test_walk_budget_shared_by_siblings` (`:210`) gets no Decision C, exactly the brief's red anchors. Gate log: 57 of 872. |
| C3 Change | PASS | The change stays inside the brief's scope: `gate/__init__.py` shared assessment/budget, `parse.py` only at the `shell_layer` limits boundary (`src/nl_shell/gate/parse.py:213`), new `gate/text.py` grammars, `commands.toml` role/grammar annotations, appended vectors, spec §/threat-model text, the new test file and raise-only edits to existing tests (`eval 'su user'` moves destructive→privileged). No pin or walker change. |
| C4 Verification (red→green) | PASS | Reproduced myself with the real walker: 872 passed with the patch, and the new tests fail without it. Matches `gate-logs/C4-verify.log` ("red without the fix (57 of 872 failed), green with it"). |
| C5 Causal adequacy | PASS | My 37,026-case direct-vs-wrapped sweep (all command names × shapes × 11 wrappers incl. `sudo bash -c`/`sudo eval`, both origins) found 0 lowerings of class or rejection. Last round's 122 elevated mismatches are gone because `elevated` is threaded into the nested `_assess` (`src/nl_shell/gate/__init__.py:235-245`). Not a symptom guard. |
| T1 Structure | PASS | The reusable nested assessment is injected as a callback into `rules.classify` (`src/nl_shell/gate/rules.py:772`), so #206 can reuse it with no rules→gate import cycle. The new `gate/text.py` imports only `gate.parse`. No new public API. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` passes. I checked the new threat-model claim (`.oss-scanner/threat_model.md:136-140`): `bash -s < script` and `printf … \| bash` keep `destructive` / "runs code the gate cannot read". The claim is limited to immediate text and does not claim stored-code coverage. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 2198 passed, 1 skipped. I re-ran the three gate test files green (872), and the nine-deep case plus the whole new file run in 0.21s. |
| T4 Contribution | PASS | `gate-logs/host-docs.log` passes (immutability, links, "adr_index: 30 ADRs, 0 problems"). The contribution-artifact row `T4-contribution` is `deferred` (N/A: `pr-description.md` is not drafted yet; it is re-audited at publish). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the nested-walk ceiling (`_TEXT_WORK = 256`, `src/nl_shell/gate/__init__.py:44`; allowance 2×4096, `:49`) is acceptable. A single ordinary ~910-byte readable `bash -c` pipeline script, or 17 sibling `bash -c` calls, are now *refused* (Decision C, even when typed). The base gave a confirmable Decision B. The alternative is to fall back to B when a single text exceeds its nested ceiling and keep C only for aggregate exhaustion. Fail-closed, but it changes what users can run. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Three things to sign off. (1) Readable-text precision vs the new Decision C refusals above. (2) The tracker departure: the brief swaps the issue's "<1s for nine-deep" for a 10s SIGALRM backstop (`tests/test_gate_text.py:236-237`). I observed it well under 1s, but nothing asserts that. (3) Merge ordering: this patch stacks on #204/#280 (open, not on `main`) and overlaps #190/#198 in `rules.py`/`commands.toml`/tests, so it must not land before them. |

<!-- pdca:leaf-complete -->
