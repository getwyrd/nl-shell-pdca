Bash was unavailable in this run (every command failed with `apply-seccomp: write /proc/self/setgroups … Permission denied`); this review used Read, Grep and Glob only.

# Plan advisory — gate-classify-literal-bash-stdin

- NEEDS-HUMAN — **The tracker record is missing, so the problem statement could not be checked against the thread.** The sandbox has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. So I could not confirm that the brief's defect ("treats a script supplied … on stdin as unreadable code") matches Issue #284, or check for a maintainer constraint or a failed earlier attempt that the brief ignores. The code-side framing does hold up. `rules.py:267-268` reduces `inv.stdin.kind == "literal"` to the bare token `"feed"` and drops the bytes. A `mode="shell"` row with no readable script falls through to `code()`/`default()` and gets `OPAQUE = "runs code the gate cannot read"` (`rules.py:16`, `:375`, `:380`). Someone needs to confirm the thread before sign-off.

- NEEDS-HUMAN — **The prerequisite has not landed, but the plan treats its output as an existing base.** `dependency-state.json` lists `"291": {"exists": true, "state": "PLANNED"}`. The brief still says "Use the folded base for Do and C4". It cites "`child-1` supplies bounded immediate Bash assessment on the folded base". It also requires "Update the first child's here-string expectation" in a test file that does not exist yet: `tests/test_gate_bash*` matches nothing in the target. `Repo + branch target: getwyrd/nl-shell @ main` is also not the base Do will actually work from. If 291 is revised or dropped, the red leg, the "command-string child's test preserves that verdict" falsifiability line and the T3 two-file run have nothing to stand on. Either make the target the 291 branch explicitly (`Stacks on`) or hold this bundle until 291 is merged.

- NEEDS-HUMAN — **`bashwalker-work-count` does not resolve.** `External dependencies: tree-sitter-bash, bashwalker-work-count`, but `pyproject.toml:20` pins `bashwalker==0.2.1` and has no such package or extra. The only work budget in the target is the gate's own `_Assessment.remaining = 32768` / `spend()` (`rules.py:295-307`). The brief also puts "standalone dependency changes" out of scope. So either the budget-exhaustion fixtures depend on a walker capability that nothing in this bundle or in 291 is declared to supply, or the name is a phantom. Say which one, and which bashwalker version exposes the walker work count, or drop the entry.

- NEEDS-HUMAN — **Parts of the success criterion are open-ended and cannot be falsified as written.** "Retain decision B whenever the effective script stream cannot be established, including when it could be consumed, replaced or modified" and "uncertainty about code that may run before Bash returns" do not list any cases. A reviewer cannot tell when coverage is complete. Name the concrete inputs that must stay `destructive`/OPAQUE, for example:
  - `<<< "$x"`
  - an unquoted (expanding) here-document
  - `<<< 'true' 0<&3`
  - `<<< 'true' <file`
  - a launcher inside a pipeline or command substitution
  - `bash -s <<< …` with extra argv

  Likewise, "charges the same walker and command-assessment allowances" can only be verified through specific budget-exhaustion fixtures, and those need named inputs and expected outcomes (decision C, `command work budget exhausted`).

- NEEDS-HUMAN — **"An equivalent quoted literal here-document" is ambiguous.** Bash treats `<<'EOF'`, `<<"EOF"`, `<<\EOF` and partly quoted delimiters (`<<E'O'F`) the same way: no expansion in the body. `<<-` also strips leading tabs, so the bytes Bash runs differ from the source text. The criterion and the falsifiability line ("walker reports literal stdin of `true` followed by a newline for both") check only one form. State which delimiter forms are in scope and whether `<<-` is in scope or must stay OPAQUE. The invariant says to classify "the literal bytes Bash is proven to execute", which tab-stripping puts at risk.

- NEEDS-HUMAN — **The scope covers several deliverables, not one fix.** It includes:
  - the gate logic for two feed forms
  - final-stdin redirect replay
  - budget accounting
  - forbidden-feed and elevated-proposal rejection fixtures
  - target rows
  - vectors (`gate-vectors.toml`, checked by `tests/test_policy_gate.py:870`)
  - draft spec §4.1
  - the threat model
  - an edit to the sibling child's test expectations

  Editing another bundle's test file is review surface outside this child. Do will spend effort on it, and it couples the two bundles' C4 legs. At minimum, say whether the spec, threat-model and target-row edits are needed for the red→green change or are documentation follow-ups.

The other citations check out against the target:
- `src/nl_shell/gate/__init__.py:134-208` is the public `classify` boundary.
- `rules.py:263-282` and `:386-397` are `_stdin` and the forbidden-feed check.
- `tests/test_gate_commands.py:51-57` is the explicit-target `verdict()` helper.
- `tests/test_policy_gate.py:870` is `test_regression_table_from_vectors`.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
