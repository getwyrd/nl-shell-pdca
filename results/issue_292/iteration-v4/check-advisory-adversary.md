# Adversarial review: issue #292 (gate-classify-literal-bash-stdin)

**Verdict: not refuted.** I re-ran the proof and attacked both the evidence and the fix. I found no input that makes the patched classifier lower a verdict it should keep. The bullets below are the attempts and two minor notes. None needs a rebuild.

## Evidence

- **The red→green result is genuine and runs the real classifier.** `gate-logs/C4-verify.log` shows 26 of 151 tests red with the production hunks reverted and 151 green with them applied. The red set includes all six positive cases in `test_literal_true_matches_direct_policy` (`tests/test_gate_bash_stdin.py:372-381`), the redirect-order cases, the stream-preserving cases and both shared-budget pairs. Every test calls the public `gate.classify(..., target_id="ubuntu-26.04")` (`tests/test_gate_bash_stdin.py:364-365`). No test re-implements the logic or mocks it out. The positive assertions compare the launcher result against the direct `true` result and also pin the direct result to `("mutating", False, ("not allowlisted",))`, so a broken direct path cannot make them pass.
- **Mutation testing: each guard in the patch is pinned by at least one test.** I copied the target into scratch, removed one guard at a time, and ran `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py` and `test_policy_gate.py` (341 tests) each time.
  - These guards each turned 2 to 7 tests red when removed: the LANG/LANGUAGE exclusion and the `LC_` prefix check (`src/nl_shell/gate/__init__.py:129-130`); the `untrusted`, `functions`, `redirects`, `process_substitutions` and assignment-role checks (`:103-107`); the here-doc quote check (`src/nl_shell/gate/rules.py:190-194`); and the non-exempt-redirect rejection (`rules.py:185`).
  - Disabling the whole `from_stdin` check (`__init__.py:91`) turns 51 tests red.
  - Last round's carry-forward is closed. The cases it asked for are present (`tests/test_gate_bash_stdin.py:496-501`), and dropping either locale check goes red.

## Attacks on the fix

All of these were run against the patched target. Each kept at least `destructive` with `runs code the gate cannot read`, or was a harmless case that correctly passed.

- **Feed replaced after the here-string.** I tried `<<< 'true'` followed by each of `0>/dev/null`, `0>&1`, `0>&-`, `<&-`, `2<&0`, `>&-`, `0</dev/null`, `2>/dev/null 0<&2`, `1>/dev/null 0<&1` and `<<< 'x' 0<&0`. All stay opaque via `rules.py:185-187`. `<<< 'true' 0<<< 'export SUDO_PROMPT=x'` correctly assesses the last feed and rejects it. `&>/dev/null` and `2>&1 >&2` correctly pass as exempt output redirects.
- **Locale smuggling.** I tried `export "LC_ALL=C"`, `export "LC_ALL"=C`, `export L\C_ALL=C`, `export LC_ALL\=C`, bare `export LC_ALL`, and `LC_ALL=C` as the last of several operands. All stay opaque.
- **Variables that change how Bash reads or runs code.** `BASH_ENV`, `ENV`, `PS4`, `PROMPT_COMMAND`, `SHELLOPTS`, `BASHOPTS`, `POSIXLY_CORRECT`, `BASH_COMPAT` and `BASH_XTRACEFD` are all caught by the walker's untrusted findings (`__init__.py:103`). `IFS`, `TMOUT`, `GLOBIGNORE`, `TEXTDOMAIN*`, `LOCPATH`, `GCONV_PATH` and `BASH_LOADABLES_PATH` do pass. In my analysis none of them has an effect here: the shell is non-interactive, no external program runs, and the only commands allowed are the builtins `:`, `true`, `false` and `export`.
- **The `env -i … true` allowance** (`__init__.py:112`). I tried a second line (`env -i true\nid`), a trailing `;`, `&`, `|cat`, a `#` comment, a `case` wrapper, and a preceding `export PATH=/tmp`. All stay opaque. Only the bare chain passes, including with a leading space or inside a quoted here-doc. That matches the spec text at `docs/design/specs/policy-gate/v1.md:175-177`.
- **Here-doc delimiters.** `<< 'EOF'` (with a space) correctly passes. `<< EOF`, `<<  EOF`, `0<<'EOF'`, `<<'EOF'x`, `<<'E'OF`, `<<"E"'O'F` and `<<''` all keep the floor, through either the `startswith` quote check at `rules.py:192-193` or the pinned walker's parse findings. `<<"EOF"` with a `$x` body ends up `privileged`.
- **Outer context.** `time`, `exec`, `X=1 …`, a `{ …; }` group feed, a function body, `-s arg`, and a pipe into the launcher with no here-string all stay opaque. `!`, `( … )`, `$( … )`, `while … do`, `&`, and a pipe into a launcher that has its own here-string all correctly pass, because the here-string overrides the pipe.

## Minor notes (no action needed)

- **Two guards survive mutation because another check covers them.** `invocation.stdin.kind != "literal"` (`src/nl_shell/gate/rules.py:176-177`) can be removed with no test going red. The fallback is that a non-literal feed apparently carries `stdin.value=None`, which drops into the `-c` prefix comparison at `rules.py:244-246` and fails it. The `not invocation.words` check (`src/nl_shell/gate/__init__.py:115`) also survives removal, but it looks unreachable once the `redirects` and assignment checks have run. Both work today; they are just not pinned on their own. This is not a defect, so I have not tagged it.
- **Pre-existing gap, outside this diff:** `coproc <launcher> -c 'rm -rf /'` classifies as typed `mutating` with `rejected=False` (proposal origin is rejected). I confirmed the same result on the unpatched base (`git stash` copy), so this comes from #291 or the walker, not this patch. I mention it only so it is not credited to this bundle, and I have not filed it as a finding.

## The reviewer's verdict and the gate claims

- `check-gates.json` reports C4 PASS (26 of 151 red, then green), T3 PASS (2274 passed) and T2 PASS. The logs back all three, and my own re-run of the three test files is green. I found no claim in the brief or the gates that the evidence does not support.

Attempted to refute: the red→green evidence, the redirect-order checks, the stream-preservation allowlist (locale, interpreter-variable, `env` chain and here-doc delimiter cases), the outer launcher context, and guard coverage by mutation. Could not.

<!-- pdca:leaf-complete -->
