Bash was unavailable in this run (`apply-seccomp: write /proc/self/setgroups … Permission denied`). This review used Read, Grep and Glob only, so git SHAs and harness-side citations could not be checked against history.

# Plan review: issue 204 / gate-command-table-engine

**What checks out.**
- The stated defect matches the target: `src/nl_shell/gate/rules.py:26-28` returns `Verdict("mutating", ("not allowlisted",))` for every invocation.
- The prerequisite resolves. `dependency-state.json` lists #280 as `COMPLETE`, `pyproject.toml:20` pins `bashwalker==0.2.0`, and `sources/design/COMMIT` = `0085a2d…`.
- The threat-model stub disclosure is at `.oss-scanner/threat_model.md:231-232`, as cited.
- The decision-C boundary is at `src/nl_shell/gate/__init__.py:143-156`, as cited.

The root-cause framing holds. The faults are in the criterion, the audit mechanism, and carried-over decisions:

- NEEDS-HUMAN — **The success criterion has no fixed outcomes, so it can't be falsified.**
  - Brief l.6 says the tests "prove … the reviewed command table applies §3–§5 and decisions A–D within the boundaries below". That is not a case list, and the brief gives no expected verdict for any input.
  - Even the repro strings (l.15: `rm -r build`, `sudo true`, proposal `sudo -S true`) are only stated as *currently* `mutating`/not rejected. Their required post-fix class, reason and rejected values are never given. Expected would be: `destructive`; `privileged`; `privileged`+rejected.
  - The issue body had concrete per-group cases (e.g. `sudo-rs -i`, `sudo chroot /`, `env - sudo -i`, `xargs -I% sudo % true`). The "acceptance families" table (l.42-48) replaces them with families that the test author defines.
  - Revise: bind at least the repro triple, plus one named input→verdict per family and per decision A–D.

- NEEDS-HUMAN — **The live audit's "no opt-in / no all-skipped path" requirement contradicts its "fixtures elsewhere" requirement, and the brief never says how the two are told apart.**
  - Brief l.7 says the audit runs "without an opt-in or an all-skipped path". Brief l.50 says "Other CI hosts run recorded host-help parser and grammar fixtures without claiming a live inventory audit".
  - Whatever the test uses to decide "this is the inventory host" works as an implicit opt-in. If that check is wrong (VERSION drift, a different container), the live audit quietly becomes fixture-only. That is how attempt 13 failed (brief l.20: "its opt-in arity audit was skipped").
  - Revise: name the discriminator. For example, compare `/etc/os-release` against the `VERSION` recorded in `inventory.toml`, and say what happens on a mismatch on the supplied host: fail, not downgrade.
  - Also state that under C4 reversal (which removes `inventory.toml`) the audit fails by assertion, not at collection.

- NEEDS-HUMAN — **The help-text audit tool has no declared location.**
  - The audit needs a help/usage parser for about 15+ binaries across two sudo implementations, with two-way arity diffing and versioned man-page evidence records (l.50-52). That is a deliverable in its own right.
  - It is missing from "Deliverable and Check boundaries" (l.56), which lists only `rules.py`, the table reader/validator, `__init__.py`, the three TOML files and `scripts/harvest_inventory.py`.
  - Where it lives changes two things:
    - **The 150 KB split threshold (l.14).** If it goes under `src/` or `scripts/`, it counts as production code.
    - **C4.** C4 reverses production code but keeps test code, so the parser and its fixture tests are either reverted with the patch or left in place.
  - Revise: name its file and whether it counts as production code.

- NEEDS-HUMAN — **Signed-off regressions are dropped without being listed as gaps.** The issue body's decision A says argument words are checked "after quote removal (including ANSI-C `$'…'` decoding)". It names v3/v4 regressions `foo $'\x73udo'` → `privileged` and `foo $'sudo\0ignored'` → `privileged`. Brief l.27 forbids decoding ("Do not split words or decode walker-unproven input"), and brief l.30 limits D ("Do not extend D to every argument of an opaque outer command"). So those inputs fall back to `mutating`.
  - The re-plan comment (2026-12-10) covers only non-literal *command* words ("Decision D handles those words").
  - Likewise, the v4 sign-off rule "Under an `elevates` row, a non-literal word or an undeclared option anywhere in the inner argv also rejects a proposal" (e.g. `sudo nice $x true`, `sudo env $x true`) is neither carried nor explicitly retired. Brief l.36 rejects only for unknown options on the elevating row itself.
  - These are lowerings compared with accepted sign-offs. The brief should list them as deliberate, documented gaps or restore them; `v1.md:250-253` treats lowering as a v2 change.

- NEEDS-HUMAN — **Passing `origin` to the command layer breaks existing test seams, and the brief's test-edit rule doesn't allow the fix.**
  - Decision D's typed-input §5 rules and the per-origin rejections need `origin` in `rules.classify`, which today takes one argument (`__init__.py:201`: `rules.classify(invocation)`). Brief l.56 calls this "minimal command-layer invocation/composition" in `__init__.py`.
  - `tests/test_policy_gate.py:823` (`fake(invocation)`) and `:863` (`record(invocation)`) monkeypatch `rules.classify` with one-argument callables, used at `:836`, `:847` and `:867`.
  - A two-argument call raises `TypeError`, which `__init__.py:155` turns into decision C. `test_model_label`, `test_live_stub` and `test_walk_reaches_every_simple_command` would then fail or pass for the wrong reason.
  - Brief l.57 allows "updating only intentionally raised classifications". Revise: either keep a one-argument-compatible seam or explicitly allow these fake-signature edits.

- NEEDS-HUMAN — **One citation range is off, and several citations can't be checked against the target.**
  - "Command pass and verdict composition: `src/nl_shell/gate/__init__.py:194-214`" (l.19) starts inside the proposal-only `words.check` block (mixed-script, #191, `:194-197`). That block is explicitly "preserve" scope (l.14). The command pass is `:199-210`. Revise so Do doesn't treat the words block as editable.
  - `engine/scripts/run-verify.sh:130-148/:156-205`, `pdca.toml:948-953` and `src/pdca_harness/*` (l.7, l.59) are not in the target checkout. With Bash unavailable here I couldn't verify them, and they shouldn't be cited as "against the #280 base".

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
