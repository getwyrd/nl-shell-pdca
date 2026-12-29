## Summary
**User impact:** for some lines, the safety check that runs before a command shows no sign of a command that bash would run, such as a hidden `sudo`. The line can then be confirmed with a plain `y`. This applies to typed lines and to commands the model proposes. The shipped CLI does not run commands yet, so today the wrong part is the verdict, not an execution.

This PR updates the parser library the check relies on (bashwalker 0.2.1 → 0.3.0) and rejects the two newly reported kinds of hidden command, whoever wrote the line. The price is that **some ordinary, harmless lines are now rejected too**, such as `echo "$USER $(date)"`.

Reported in [#321](https://github.com/getwyrd/nl-shell/issues/321).

## What to look at
Classify these lines with `nl_shell.gate.classify(line, origin="typed", target_id="ubuntu-26.04")`, and again with `origin="proposal"`. Nothing is executed.

| Line | Before | After (both origins) |
|---|---|---|
| `echo ${x#$(sudo id)}` | can be confirmed | rejected |
| `<<<$ sudo true` | can be confirmed | rejected |
| `echo ${x:-$(id)}` | can be confirmed | unchanged |
| `echo "$USER $(date)"` | can be confirmed | **rejected** (harmless) |

Points that need a reviewer's judgment:

- **The cost in harmless rejections.** Two adjacent backtick substitutions (``cp `which a` `which b` ``), a pasted prompt (`$ ls`), and `$(…)` after blanks that follow another expansion inside double quotes are all rejected. In the last case the check does read the command; the library's report is a false positive ([getwyrd/bashwalker#203](https://github.com/getwyrd/bashwalker/issues/203)). The spec lists examples and what to write instead.
- **Some verdicts get looser** with the new library, including a write to `~/.bashrc` that used to be rejected. See *Verdicts that change* below.
- **One upgrade and one rule in one PR.** ADR-0029 says a bashwalker upgrade is its own change. The issue asks for both, because the upgrade alone leaves typed lines confirmable.
- **Spec version.** This changes what is rejected, so it needs human review. The spec stays at v1, although one already-rejected line drops from `privileged` to `destructive`.

The rule covers only the findings it names. It does not promise that every hidden command is caught.

## Root cause
bashwalker 0.2.1 did not report an expansion in text that tree-sitter-bash leaves unread, or a lone `$` joined to the next word. 0.3.0 reports both, but the gate only marks an unknown finding in typed input as unparseable (at least `mutating`), which a plain `y` confirms.

## Fix
- `pyproject.toml` pins `bashwalker==0.3.0`; the tree-sitter pins are unchanged.
- The two findings join the two backtick findings that already reject typed input. The set is renamed to `_HIDDEN_COMMAND_FINDINGS`. It applies to the line and to a script the gate reads from the reviewed Bash launcher. The class is left as it is.
- Policy-gate v1, the threat model, the crosscutting-concepts page and ADR-0029 describe the change.
- Existing expectations changed because of the new verdicts or reasons: `echo ${| REPLY=x; }` and a `<<-` body with `$(rm x)` are now rejected when typed; ``echo `id` `sudo id` `` has one more reason and is rejected when typed; a `read -p $p …` proposal is rejected for unproven arithmetic; four stdin cases gain reasons; four partial-evidence cases change because the line is no longer trusted; and the pinned version string.

## Verification
- **Claim:** input carrying either new finding is rejected for typed input and proposals, and the reason names the finding.
  **Checked:** `src/nl_shell/gate/__init__.py:75-82` and `:240-246`.
  **Test:** `tests/test_policy_gate.py:428` (cases) and `:556` (check).
- **Claim:** forms the parser does read keep their verdict, and other findings still leave typed input confirmable.
  **Test:** `tests/test_policy_gate.py:484` and `:565`, comparing class, rejection and all reasons for both origins.
- **Claim:** merged backticks still show the inner `sudo`.
  **Test:** `tests/test_policy_gate.py:581`.
- **Claim:** a shell code variable rejects a proposal only where the line may write it.
  **Test:** `tests/test_policy_gate.py:596` (`echo PS4`, `read PS4`).
- **Red → green, with 0.3.0 installed:** with the production changes reverted, 50 of 3038 tests in the changed test files fail; with them, all pass. The proposal cases for the new findings fail only under 0.2.1, because the upgrade alone already rejects them.
- **Whole suite:** 8463 passed, 2 skipped.

## Verdicts that change (ADR-0029)
17,818 distinct strings from the tests and the commands they classify, each as typed and as proposal (35,636 results per run). Commands classified only in a test subprocess were not recorded.

| Step | Same | Stricter | Looser | Reasons only | Changed inputs |
|---|---|---|---|---|---|
| Upgrade alone (0.2.1 → 0.3.0) | 32,168 | 865 | 4 | 2,599 | 1,734 |
| Then the typed rule | 34,744 | 892 | 0 | 0 | 892 |

The second step only turns typed input into rejected; class and reasons do not change.

**Looser in the corpus, all from the upgrade:**

1. ``x=1; printf %s $\ bash -c; bash -c 'sudo -S $x'``, both origins: `privileged` → `destructive`. The line is no longer trusted, so the gate adds no facts about `sudo -S` from the script. The proposal stays rejected. Typed, the upgrade alone makes it confirmable, and the typed rule rejects it again.
2. `echo PS4` and the test string `assignment to PS4`, proposal only: rejected → `mutating`, confirmable. These write nothing to the variable.

**Looser outside the corpus.** A wider search over 31,029 generated strings found 164 more looser proposal results, where a line only spells a code variable (`grep ENV f`, `x=PS4`) and writes nothing to it. Lines that **do** write a file are looser too, and are not covered by the two points above or by a test in this PR ([#335](https://github.com/getwyrd/nl-shell/issues/335)):

| Line | Origin | 0.2.1 | 0.3.0 |
|---|---|---|---|
| `echo PROMPT_COMMAND=x >> ~/.bashrc` | typed, proposal | rejected | `mutating`, confirmable |
| `echo PS4=x >f` | typed, proposal | rejected | `mutating`, confirmable |
| <code>echo PROMPT_COMMAND=x &#124; tee -a .bashrc</code> | proposal | rejected | `mutating`, confirmable |

The redirect is still shown in the reasons for the first two, but the code variable is no longer mentioned.

**The full per-input list is not in this description.** It is about 298,000 characters, over GitHub's limit. ADR-0029 asks for every changed verdict in the PR, so it still has to be added as comments or a file before this is marked ready.

Fixes #321
