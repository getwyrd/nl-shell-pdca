## Summary
**User impact:** On Ubuntu 26.04, wrapping a command in `bash -c` with a variable in it hides risks the safety gate would otherwise catch. `sudo -S $x` is refused, but `bash -c 'sudo -S $x'` is only marked as destructive and can still be confirmed. Likewise, `bash -c "sudo -i $x"` opens a root shell, and the gate does not say so.

With this change the gate also judges the part of such a command that it can read. The result can only become stricter, and the command stays marked as code the gate cannot read.

Reported in [#301](https://github.com/getwyrd/nl-shell/issues/301).

**Merge order:** this builds on #313 (issue 300) and #314 (issue 298), which must merge first.

## What to look at
The main question is whether the gate can ever credit a command with text that `bash` would not actually receive.

To try it, classify these without running them, for both typed input and model proposals:

| Command | Expected result |
|---|---|
| `bash -c 'sudo -S $x'` | privileged, refused |
| `bash -c 'sudo /usr/bin/true "$x"'` | privileged; refused as a proposal, not when typed |
| `bash -c "sudo -i $x"` | privileged, opens a shell; refused as a proposal, not when typed |
| `bash -c "sudo -u -i $x"` | unchanged (destructive): `-i` is the value of `-u` |
| `bash -c "sudo $x"` | unchanged (destructive): no option is visible |

**Limits.** These keep less than the direct command would get. None is less strict than before:
- Other shells, nested `bash -c`, a `bash` behind a wrapper and other forms of `-c`.
- A `--` that ends the options of one `find -exec` action also hides what a later `-exec` shows. `bash -c 'find . -exec grep -- -x {} \; -exec sudo -S chown a {} $x'` stays destructive and is not refused, while the direct command is refused.
- The policy-gate spec and the threat model list further forms, such as `bash -c "sudo $x"`, `env -S` inside the text and unrelated text the parser does not trust.

**One new way to be refused.** Reading the text costs work from the existing limits. An unusually large input, for example one with well over a hundred different `bash -c` commands of this kind, can now be refused as too costly to class.

## Root cause
The gate treats the text after `-c` as unreadable as soon as it cannot prove the whole launch, and then looks no further into it. Options and commands that are plainly written in that text therefore added nothing to the verdict.

## Fix
This is decision B′ of #205, now stated in §4.1 of the policy-gate spec. It applies to `SHELL -c TEXT` where the Ubuntu rule for `SHELL` sets `partial_evidence` (`bash`, `rbash`).

- **Literal text** that is one simple command ending in a scalar is walked as Bash and assessed as the direct command, apart from code or split strings it takes itself.
- **Double-quoted text** with a plain literal prefix and a final scalar adds only the effects of the options the prefix completes, read by the command's own Ubuntu rule.
- **Argument proof:** the parser can drop an argument (for example an escaped blank), so a command counts only when its words are proven to be what `bash` receives. Outside a plain command list this takes a second walk. Its search and walk are charged to the shared allowances.
- Architecture §8.3, the threat model and the Ubuntu gate vectors are updated to match.

## Verification
Line numbers are for this change on top of #298.

- **Claim:** partial evidence is only added to the existing verdict, never replacing it.
  **Checked:** `src/nl_shell/gate/__init__.py:268-290`.
  **Test:** `tests/test_gate_partial_evidence.py:854`, earlier refusals survive.
- **Claim:** literal text gets the direct command's verdict.
  **Checked:** `src/nl_shell/gate/rules.py:718`.
  **Test:** the same file, `:79`, with near misses at `:381`.
- **Claim:** in expanding text only completed options count.
  **Checked:** `src/nl_shell/gate/rules.py:380` and `:769`.
  **Test:** `:601`, `:627`, `:650` and, for the unchanged cases, `:699`.
- **Claim:** a command with a hidden argument adds nothing.
  **Checked:** `src/nl_shell/gate/parse.py:406` and `:441`.
  **Test:** `:769`, and `:773`, which compares accepted inputs with a real `bash`.
- **Claim:** the extra work is bounded, and running out refuses the input.
  **Test:** `:878`, `:1015` and `:1027`.
- **Claim:** the rule is enabled per target, and an invalid policy fails closed.
  **Checked:** `targets/ubuntu-26.04/commands.toml:416`.
  **Test:** `:1068`.
- **Red to green:** without the production change, 708 of the 1,075 tests in the new file fail. With it, all pass.
- **Full suite:** 6,925 passed, 2 skipped.

Fixes #301
