# Brief — issue 289 / bashwalker-0.2.1

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.

- **Slug:** bashwalker-0.2.1
- **Kind:** enhancement
- **Defect:** `pyproject.toml:20-22` on `main` (`a585e73`) pins `bashwalker==0.2.0`,
  `tree-sitter==0.27.0`, `tree-sitter-bash==0.25.1`. bashwalker 0.2.1 (released
  2026-12-13) requires the same `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`.
  Changes in 0.2.1 that bear on the gate:
  - Line continuations are removed before parsing, as bash does (bashwalker#128). A word
    split by a backslash-newline stays one word (#112).
  - Backslashes that bash removes inside a backtick substitution are flagged (#127).
  - A late prefix word is read whole and checked before it is taken (#126).
  - Variable writes from `for`/`select` loops and `${name:=word}` are reported (#111, #121).
  - `Walk.work` reports the work a walk used (#95).
  - Fixes for bashwalker#57 (non-identifier `NAME=value` prefix) and #58 (literal words
    from `for…in`, `case`, `[[ ]]`, `a=(…)`, here-doc bodies).

  At Plan, `main`'s suite run against 0.2.1 (instance venv, 2026-12-13) gave 2111 passed,
  2 skipped, **2 failed**:
  1. `tests/test_bashwalker_pin.py:34` asserts the bashwalker pin is `==0.2.0`. This is the
     intended red.
  2. `tests/test_policy_gate.py:381` `test_rule2_one_invocation_per_simple_command` fails
     on `"echo hi >\\\n&3"` (expected 2, got 1). Its oracle `_tree_counts` (`:335-349`)
     parses the line as written. tree-sitter-bash then reads `>\⏎&3` as two commands. bash
     removes the continuation first and runs one command, `echo hi >&3`, which is what
     0.2.1 reports. The verdict on that line is unchanged: the `Case` at `:135` still
     passes as rejected (`UNTRUSTED_REDIRECT`).

  Checked at Plan: if `_tree_counts` removes `\\\n` from the text before parsing, all
  three corpus inputs that contain one (`echo a\⏎b`, `echo hi >\⏎&3`, `echo d 3\⏎>x`)
  count 1 and match 0.2.1.
- **Success criterion:** `tests/test_bashwalker_pin.py` passes with its last assertion
  (`:34`) changed to `"==0.2.1"`. Its checks (1) and (2) are unchanged: each pin is exact
  and equals the installed version, and the tree-sitter pins equal what the installed
  bashwalker requires.
  Also: `test_rule2_one_invocation_per_simple_command` passes. `_tree_counts` counts on the
  text bash reads, with line continuations removed (a backslash-newline whose backslash is
  not itself escaped), and a short comment says why. Every other test in the suite passes
  unchanged. Change another expectation only where 0.2.1 is stricter or reads bash
  correctly where 0.2.0 did not, and list each change in build notes with the reason.
  **Verdict diff (ADR-0029, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md`).**
  Classify the gate corpus with 0.2.0 and with 0.2.1 and record the result in build notes.
  The corpus is the one #280 used:
  - every string literal in `tests/`;
  - every Rule 4 operator × descriptor × target combination after the five prefixes
    `echo x `, `cat `, `sudo tee `, `cd /tmp && echo x `, `eval x; echo `.

  Run each through `nl_shell.gate.classify` with `origin="proposal"` and `origin="typed"`.
  Report counts (unchanged / stricter / looser) and list every looser verdict with its
  reason. A looser verdict that is not a line 0.2.0 misread is a finding for sign-off: do
  not hide it. #280's script is copied into this bundle as `verdict-diff.py`, with the
  version legs set to 0.2.0 → 0.2.1. Adapt it as needed. It is a build-notes tool and is
  not shipped: keep it in the bundle, not the repo.
  **Open nl-shell issues (note only).** In build notes, run the inputs of #212 item 1
  (`PATH=/tmp/evil $(true)`, `LD_PRELOAD=/tmp/x.so $empty`) and #213's three backtick
  inputs (`` echo `echo \`echo hi >&3\`` ``, `` echo `echo \`sudo id\`` ``, and an unquoted
  here-doc `cat <<E` whose body is `` `sudo id >&3` ``, then `E`) through `classify` under
  0.2.0 and 0.2.1, and say whether each verdict changed. Do not add vectors for them and do
  not claim either issue fixed: that is their own cycle.
- **Falsifiability:** C4 (`engine/scripts/run-verify.sh`) reverts the production hunks
  (`pyproject.toml`; `tests/` stays) and keeps the test. The instance venv
  (`nl-shell-pdca/.venv`) has bashwalker 0.2.1 installed before Do. Red: with
  `pyproject.toml` back at `0.2.0`, check (1) (pin equals installed version) and the
  `==0.2.1` assertion fail. Green: with the patch, both hold. The test reads files and
  metadata only, so the red leg imports cleanly.
- **Invariant to restore:** The gate runs on exactly the walker version `pyproject.toml`
  names, with that version's own tree-sitter requirements. A bump never loosens a verdict
  without a listed reason. Source: ADR-0029 ("bashwalker MUST be pinned to one exact
  version … the tree-sitter pins MUST equal the ones that bashwalker version requires … its
  PR MUST classify the gate corpus with the old and new versions and list every verdict
  that changed"); `pyproject.toml:17-19`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** Wave 1. No dependencies.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** In scope:
  - the bashwalker pin in `pyproject.toml:20`. Keep the tree-sitter pins (0.2.1 requires
    the same ones) and the comment above them;
  - `tests/test_bashwalker_pin.py:34`;
  - `tests/test_policy_gate.py` `_tree_counts` (`:335-349`), plus any expectation 0.2.1
    makes stricter (raise only, each listed in build notes);
  - ADR-0029's Consequences bullet on bumps: extend the 0.2.0 sentence to say that moving
    to 0.2.1 also changed the verdicts listed in the PR for #289, or did not if the diff
    is empty (no new ADR). Name no version in `.oss-scanner/threat_model.md` (#280 review).

  Out of scope:
  - any use of new 0.2.1 API in `src/` (`Walk.work`);
  - any change to `src/nl_shell/gate/*.py`, unless a test shows 0.2.1 broke an import or
    a call (say so in build notes);
  - fixing #212 or #213;
  - bashwalker itself (its issues go to getwyrd/bashwalker).
- **Repro instruction:** In `/home/eddie/development/nl-shell/nl-shell` on `main`:
  `PYTHONPATH=src ../nl-shell-pdca/.venv/bin/python3 -m pytest -q
  tests/test_bashwalker_pin.py tests/test_policy_gate.py -k "pin or rule2"` (the instance
  venv has bashwalker 0.2.1). Two failures: the pin test at `:31` (pin `==0.2.0` vs installed 0.2.1) and the Rule 2 oracle on
  `echo hi >\⏎&3` (`assert 1 == 2`).
- **External dependencies:** `bashwalker-0.2.1`
- **Test file:** tests/test_bashwalker_pin.py
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0029.
- **Citations expected:** path:line on `main` for every change. Peer for the verdict
  diff: the PR for #280 (#281), section on the verdict comparison.
- **Prior-art check (triage cycles):** `git log -- pyproject.toml`: `b33efa8` (#280, the
  0.2.0 move), `e77b113` (#255, 0.1.5). No open PR touches the pins.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. The PR MUST NOT be marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — `gate-logs/T2-threat-model.log` exits 77 as *unverifiable*: `pyproject.toml` changed without a threat-model update. **Decision owed:** `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin". I ran `shell_layer("git log \; `tests/test_policy_gate.py:337-338`: the new oracle comment says "Bash removes unescaped backslash-newlines before parsing", and the regex removes them everywhere, including inside a comment. Bash does not do that there. Failing case: `"# c \\\necho y"`. Real bash runs `echo y` (checked with `printf '# c \\\necho y\n' | bash`, which prints `y`). Production 0.2.1 `shell_layer` reports 1 invocation. The patched `_tree_counts` returns **0**, because joining the lines turns `echo y` into part of the comment. No input in the current corpus triggers this, so the suite is green. Still, the oracle now disagrees with both bash and the walker on a valid input, and the first time a corpus string contains `#…\⏎` the test will flag the walker as wrong when it is right. Fix: narrow the comment so it doesn't claim to match bash in every context, or skip `#`-comment spans. Single quotes, `<<'E'` bodies and `"…"` matched in my probe (oracle = walker), so this one context is the only mismatch I found.; **Low (test strength, property 2 oracle)**, `tests/test_policy_gate.py:338`. The oracle now applies `re.sub(r"(\\\\)|\\\n", r"\1", command)` everywhere in the text. Bash does not remove a backslash-newline inside single quotes, in a quoted here-doc body, or after a `#` comment. In those places the oracle now reads differently from bash, and it now copies the walker's own pre-parse step instead of checking it independently. Concrete input: `cat <<'E'\nx\\\nE\nsudo id`. Bash runs `cat` and then `sudo id`: I checked with `echo PWNED` in place of `sudo id`, and it printed. The patched `_tree_counts` returns **1**. 0.2.1 correctly returns 2 invocations (`cat`, `sudo`). None of today's corpus inputs hit this, so nothing is wrong at present. The risk is a future walker regression that over-strips the same way (losing the `sudo` invocation, which would let a typed privileged step be classed `mutating`, High on the scale): the oracle would agree with the regression and the test would pass. Fix: make the strip skip single-quoted spans, quoted here-doc bodies and comments, or add a case asserting that the oracle and bash agree on the input above.. Deferred, not addressed here: 3 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — The new oracle branch for unquoted here-docs is never tested, and neither is the `"` mark check (`tests/test_policy_gate.py:343-345`, `:417-425`). In `_literal_continuation`, a here-doc whose `heredoc_start` has no quote or backslash makes the function return `False`, so the continuation is stripped. No case exercises that path, and none uses a `<<"E"` delimiter. Mutation check: dropping `b'"'` from the mark tuple, or always returning `True` for here-doc bodies, leaves `test_rule2_continuation_contexts` green. Add `("cat <<\"E\"\nx\\\nE\necho y", 2)`, and an unquoted case that checks only the oracle: `_tree_counts("cat <<E\nx\\\nE\necho y")[0] == 1`. Bash really does run only `cat` there. I checked with `printf 'cat <<E\nx\\\nE\necho PWN\n' | bash`: it warns "delimited by end-of-file" and PWN never runs. The walker can't be asserted on that case; see the next finding.. Deferred, not addressed here: 2 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
