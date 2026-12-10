# Brief — issue 280 / bashwalker-0.2.0

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.

- **Slug:** bashwalker-0.2.0
- **Kind:** enhancement
- **Defect:** `pyproject.toml:20-22` on `main` (`ebac952`) pins `bashwalker==0.1.5`,
  `tree-sitter==0.26.1`, `tree-sitter-bash==0.25.1`. bashwalker 0.2.0 (released
  2026-12-10) requires `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. 0.2.0 makes
  `coproc` untrusted (bashwalker#51), reports a `[ … ]` test as an invocation of `[`
  (#50), fixes assignment roles (#66, #67), untrusts more misread `[[ ]]` and redirect
  forms (#80, #83, #86), and adds `Word.parts` (`WordPart`: a word's proven literal
  fragments and unresolved parts, #69) and `Walk.construct_words` (#68). #204's command
  engine is planned on that API. At Plan, `main`'s suite run against 0.2.0 (a scratch
  venv, 2026-12-10) gave 1504 passed, 1 skipped, **1 failed**:
  `tests/test_policy_gate.py:371` `test_rule2_one_invocation_per_simple_command`. Its
  helper `_tree_counts` (`:333-344`) counts tree nodes of type `command`,
  `declaration_command`, `unset_command`; 0.2.0 also gives one invocation per single-bracket
  `[ … ]` test (a `test_command` node whose opening token is `[`, not `[[`). Failing input:
  `[[ $x =~ ^a ]] && [[ -n x ]] && [ -f x ]` (expected 0, got 1).
- **Success criterion:** A new test file `tests/test_bashwalker_pin.py` passes. It reads
  `pyproject.toml` with `tomllib` inside the test function and asserts:
  (1) the `bashwalker`, `tree-sitter` and `tree-sitter-bash` pins are exact (`==`) and equal
  `importlib.metadata.version()` of the installed packages;
  (2) the tree-sitter pins equal the ones the installed bashwalker requires
  (`importlib.metadata.requires("bashwalker")`), as `pyproject.toml:17-19` and ADR-0029
  demand;
  (3) the bashwalker pin is `0.2.0`.
  Also: `test_rule2_one_invocation_per_simple_command` passes, with `_tree_counts` counting
  a single-bracket `[ … ]` test as one simple command (not `[[ … ]]`), and every other test
  in the suite passes unchanged. If any other expectation must change, change it only where
  0.2.0 is stricter or reads bash correctly where 0.1.5 did not, and list each one in
  build notes with the reason.
  **Verdict diff (ADR-0029, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`).**
  Classify the gate corpus with 0.1.5 and with 0.2.0 and record the result in build notes:
  the corpus is every string literal in `tests/` plus every Rule 4 operator × descriptor ×
  target combination after the five prefixes used for the 0.1.5 bump (`echo x `, `cat `,
  `sudo tee `, `cd /tmp && echo x `, `eval x; echo `), run through
  `nl_shell.gate.classify` with `origin="proposal"` and `origin="typed"`. Report counts
  (unchanged / stricter / looser), and list every looser verdict with its reason. A
  looser verdict that is not a line 0.1.5 misread is a finding for sign-off; do not hide it.
  The diff script is a build-notes tool, not shipped (put it under the bundle, not in the
  repo).
- **Falsifiability:** C4 (`engine/scripts/run-verify.sh`) reverts the production hunks
  (`pyproject.toml`; `tests/` stays) and keeps the test. The instance venv
  (`nl-shell-pdca/.venv`) has bashwalker 0.2.0, tree-sitter 0.27.0 installed before Do
  (see External dependencies). Red: with `pyproject.toml` back at `0.1.5`/`0.26.1`,
  assertions (1) and (3) fail, because the pin no longer matches the installed version. Green:
  with the patch, they hold. The test reads files and metadata only; it imports nothing new
  from `nl_shell`, so the red leg imports cleanly.
- **Invariant to restore:** The gate runs on exactly the walker version `pyproject.toml`
  names, and that version's own tree-sitter requirements. A bump never loosens a verdict
  without a listed reason. Source: ADR-0029 ("bashwalker MUST be pinned to one exact
  version … the tree-sitter pins MUST equal the ones that bashwalker version requires … its
  PR MUST classify the gate corpus with the old and new versions and list every verdict
  that changed"); `pyproject.toml:17-19`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** Wave 1. #204 (`Depends on: 280`) is planned on the 0.2.0 API.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** In scope: the three pins in `pyproject.toml:20-22` (keep the comment above
  them); `tests/test_policy_gate.py` `_tree_counts` (`:333-344`) and any expectation 0.2.0
  makes stricter (raise only, each listed in build notes); `tests/test_bashwalker_pin.py`
  (new); ADR-0029's Consequences paragraph on bumps (`:57-60`): add one sentence that
  0.2.0 changed the verdicts the PR lists (no new ADR).
  / out of scope: any use of the new 0.2.0 API in `src/` (`Word.parts`,
  `construct_words`): #204 builds on it; any change to `src/nl_shell/gate/*.py` unless a
  test shows 0.2.0 broke an import or a call (say so in build notes); bashwalker itself
  (open issues go to getwyrd/bashwalker, milestone 0.2.1: #90, #91).
- **Repro instruction:** In `/home/eddie/development/nl-shell/nl-shell` on `main`, with a
  venv that has bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1 and
  nl-shell's other dependencies: `python -m pytest -q tests/test_policy_gate.py -k rule2`
  fails on `[[ $x =~ ^a ]] && [[ -n x ]] && [ -f x ]` (`assert 1 == 0`).
- **External dependencies:** `bashwalker-0.2.0`
- **Test file:** tests/test_bashwalker_pin.py
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0029.
- **Citations expected:** path:line on `main` for every change. Peer for the verdict
  diff: PR #255's "Verdict comparison against `main`" section (the 0.1.5 bump).
- **Prior-art check (triage cycles):** `git log -- pyproject.toml`: `e77b113` (#255, the
  0.1.5 move) and `f1343d6` (#254, tree-sitter 0.26.1 pin). No open PR touches the pins.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. The PR MUST NOT be marked ready before sign-off accepts.
