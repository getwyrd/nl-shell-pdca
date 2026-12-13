Bash was unavailable in this run (sandbox failed with `apply-seccomp: ... Permission denied`); this review used Read, Grep and Glob only.

# Plan review — gate-classify-text-operands

- NEEDS-HUMAN — **I could not check the problem statement against a tracker thread.** The bundle contains only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. The brief rests on outside context that cannot be checked here: "the parent brief's path-based results", "the saved #204 base", "#206's stored code", "PR #282", "the first child", "C4". The defect may be framed correctly, but nothing in the bundle shows it. A human should confirm the issue thread before sign-off.

- NEEDS-HUMAN — **The target is `main`, but none of the code the brief extends exists on `main`.** The brief says `Repo + branch target: getwyrd/nl-shell @ main`. On that base the command layer is still a stub. `src/nl_shell/gate/rules.py:26-28` returns `Verdict("mutating", (NOT_ALLOWLISTED,))` for every command. `rules.py:4-7` says #197/#198 (decisions A and B, wrappers, allowlist) are still to come. The public `classify` at `src/nl_shell/gate/__init__.py:147` takes no `target_id`, yet the brief's Reproduction calls it with `target_id="ubuntu-26.04"`. `parse.py` has no work budget, although the brief says "the shared budget still covers any newly supported nested classification". The rows, budget and entry point all have to come from #284. The brief declares that only as `Depends on: 284`. It is not declared as `Stacks on`, and the branch target is not changed. If Do branches from `main`, the bundle is stranded.

- NEEDS-HUMAN — **The prerequisite is only PLANNED, so the red state the brief promises is a guess about code nobody has written.** `dependency-state.json` lists `"284": {"state": "PLANNED"}`. The Falsifiability line says "The first child's scope leaves that grammar on decision B, so the new grammar test must still fail with this child's production changes reverted". That depends on what #284 eventually builds, so it cannot be checked now. Its own fallback ("Confirm this on the first child's accepted base") admits this. The brief also uses these terms: "decision B′", "the decision B floor", "unreadable-code floor". None of them appears in the target spec or ADRs. `docs/design/adr/0013-policy-gate-v2.md` §Decision has no decisions A/B. `docs/design/specs/policy-gate/v1.md` §4 (line 122) covers only `env [assignments] cmd`, not `env -S`. The only place "decision A/B" appears is the docstring at `rules.py:5-7`. The brief should name the spec/ADR text that defines B and B′ on #284's accepted result. If that text does not exist yet, the brief should say this bundle introduces it.

- NEEDS-HUMAN — **Only one case in the success criterion can be checked.** The only concrete vector is `true` vs `env -S 'true'`. Everything else is a principle, not an enumerated case: "A fully understood operand gets the matching policy verdict", "Partial information can only raise the decision B floor, using facts the parser can establish", "Unresolved or unsupported input keeps conservative treatment". The "arithmetic/name grammars" and "runtime command words" have no example inputs and no expected classes. A reviewer cannot tell whether they are covered. This change makes the gate less strict: it moves commands off a conservative floor. So the criterion needs named negative vectors that must keep or raise their class. Examples: `env -S` with a destructive or privileged inner command, an unbalanced or unquoted `-S` string, runtime command words that resolve to non-literals. Without them, any Check that "it works" cannot fail.

- NEEDS-HUMAN — **The scope is not one logical fix.** "Scope (one logical fix)" lists all of these:
  - "partial evidence" rows
  - the `env -S` grammar
  - "arithmetic/name grammars"
  - "runtime command words"
  - vectors
  - spec
  - threat model
  - tests

  That is at least three separate grammar extensions, plus a spec change introducing decision B′. Each one makes the gate less strict and needs its own security review. `Difficulty: high` reflects this. Consider splitting at least `env -S` from arithmetic/name expressions and from runtime command words, each with its own red→green vector.

- NEEDS-HUMAN — **One external dependency does not exist in the target, and that conflicts with the scope.** "External dependencies: `tree-sitter-bash`, `bashwalker-work-count`". `pyproject.toml:20` pins `bashwalker==0.2.0`, and there is no package or feature named `bashwalker-work-count`. `docs/design/adr/0029-bashwalker-for-the-gates-walk.md` never mentions a work count or budget. If the per-classification work bound needs a newer bashwalker, that conflicts with the scope line "Keep … the standalone dependency pin out of this slice". The brief should say which bundle provides the work-count support (#284 or another) and that this bundle does not touch `pyproject.toml`.

- NEEDS-HUMAN — **`Surfaces: data` understates what this change touches.** The change edits the gate's classification logic in `src/nl_shell/gate/` and the policy spec, and makes the gate less strict for some inputs (ADR-0013/0015). A "data"-only label may send the bundle past security-focused review. The surfaces should include the gate code and the spec.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
