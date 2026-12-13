# Advisory security review — issue 289 / bashwalker 0.2.1

**Attacker-reachable inputs this diff touches:** model proposals (threat model "Where untrusted input enters" item 5) and anything typed or pasted that carries attacker text (items 1, 2, 6). All of these reach `nl_shell.gate.classify` through the parser the pin bump swaps out (`pyproject.toml:20`). The test change (`tests/test_policy_gate.py:337-338`) is not on a runtime path. It changes the oracle for property (2), "every simple command gives one invocation".

Rubric: `target/.oss-scanner/threat_model.md`, using its severity scale. AGENTS.md has no reviewer protocol that bears on this diff.

## What I checked (independently, without build-notes)

- **Verdict diff, 0.2.0 → 0.2.1.** I ran it with the instance venv (0.2.1) and with the cached 0.2.0 wheel (`~/.cache/uv/archive-v0/49uKY1JVuKgWG6nf`) against the patched `target/src`. The corpus was every string literal in `tests/` plus Rule 4 operator × descriptor × target after the five prefixes, under both `proposal` and `typed`, with `target_id="ubuntu-26.04"`. Result: 21216 classifications. 21212 unchanged, **4 stricter, 0 looser**. The 4: `sud\⏎o x` and `с\⏎url x` (Cyrillic `с`) go from `mutating` to `privileged` under both origins, because 0.2.1 now joins the split command word as bash does. So the new ADR sentence (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61`, "also changed verdicts") is accurate.
- **Inputs aimed at the new pre-parse continuation removal** (all with 0.2.1). `s\⏎udo id >&3` and `e\⏎val id` are now `privileged` (0.2.0: `mutating`), which is stricter. `echo hi >\⏎&3`, `echo d 3\⏎>x`, `echo x >\⏎/dev/fd/3` and `echo x 3\⏎>&-` are still rejected, with the backslash-newline still flagged untrusted (property 1 holds). A comment ending in `\` followed by `sudo id` or `rm -rf x` still produces two invocations and the higher class, and bash agrees. A single-quoted `'a\⏎'` is not stripped. Reason strings escape the newline (`su\\\x0ado`), so property 6 holds.
- **#212 / #213 inputs:** the verdicts for all five are identical under 0.2.0 and 0.2.1. Nothing got looser, and nothing is claimed fixed.
- **`git log | $PAGER`:** still `privileged` under 0.2.1, so the claim at threat_model.md:234 still holds in substance.
- **Gate evidence:** C4 is red without the fix and green with it (`gate-logs/C4-verify.log`). T3: 2113 passed, 2 skipped. T2 is `unverifiable` (pyproject.toml touched with no threat-model update; see the last bullet).

No Critical, High or Medium finding is introduced by this diff.

## Findings

- NEEDS-HUMAN [impl] — **Low (test strength, property 2 oracle)**, `tests/test_policy_gate.py:338`. The oracle now applies `re.sub(r"(\\\\)|\\\n", r"\1", command)` everywhere in the text. Bash does not remove a backslash-newline inside single quotes, in a quoted here-doc body, or after a `#` comment. In those places the oracle now reads differently from bash, and it now copies the walker's own pre-parse step instead of checking it independently. Concrete input: `cat <<'E'\nx\\\nE\nsudo id`. Bash runs `cat` and then `sudo id`: I checked with `echo PWNED` in place of `sudo id`, and it printed. The patched `_tree_counts` returns **1**. 0.2.1 correctly returns 2 invocations (`cat`, `sudo`). None of today's corpus inputs hit this, so nothing is wrong at present. The risk is a future walker regression that over-strips the same way (losing the `sudo` invocation, which would let a typed privileged step be classed `mutating`, High on the scale): the oracle would agree with the regression and the test would pass. Fix: make the strip skip single-quoted spans, quoted here-doc bodies and comments, or add a case asserting that the oracle and bash agree on the input above.
- NEEDS-HUMAN [human] — **Low (docs accuracy)**, `.oss-scanner/threat_model.md:234` still says "bashwalker 0.2.0 reports unknown stdin", but the patch pins 0.2.1. The behaviour still holds under 0.2.1 (checked above). The brief says to name no version in the threat model, but it did not put this file in scope. Someone needs to decide whether to change this line to "the pinned bashwalker" as part of this PR. That also settles the T2 `unverifiable` row. Beyond this line, no new input, trust boundary or must-hold property changed.

## Pre-existing, not caused by this diff (for the record, not a finding here)

`cat <<'E'\n\\\nE\nsudo id` (here-doc body is a lone `\`) gives one invocation (`cat`), and typed origin classes it `mutating`, not `privileged`. 0.2.0 gives exactly the same verdict. The tree is flagged untrusted ("here-doc the parser did not place", "backslash-newline the walker could not remove"), so a proposal is rejected and typed input still needs a confirm. This may belong upstream as a getwyrd/bashwalker issue. It is outside #289's scope.

<!-- pdca:leaf-complete -->
