# Build notes: decision B′ partial evidence (#301), iteration 3

Line numbers are for the patched tree on base `dc9355e` (the wave's folded base). I started from
the iteration 2 patch, which the carry-forward cites. I read its `patch.diff` and `build-notes.md`,
not its `check-*` files. The design is the same; both rejected parts are replaced.

## Findings addressed
1. **An unrelated escaped blank could erase the evidence** (C5, security review High).
   Iteration 2 guessed from the text around each gap, so `printf '[%s]' bash\ -c; bash -c '…'`
   fooled it. That regex is gone. `argument_check` (`src/nl_shell/gate/parse.py:349`) now asks the
   walker: it replaces every character the grammar can skip with an ordinary one, walks the input
   once more, and looks for a command with the same words and redirects. An argument that was
   hidden shows up as an extra word, and text in other commands plays no part.
   - The second walk happens at most once per input. It is only made when the input has such a
     character, a `bash -c` text can match, and `published_in_full` did not place the command.
   - It spends the shared walker allowance.
2. **Rule 2 read past `sudo -h VALUE`** (adversary). `scan(..., completed=True)`
   (`src/nl_shell/gate/rules.py:1230`) now stops at `-h` and `--preserve-env` unless the next word
   starts with `-`. `bash -c "sudo -h true -S $x"` keeps the floor. `"sudo -S -h true -i $x"` is
   still rejected for `-S`.
3. Found while testing: evidence was also lost when the command's own redirect had a plain
   expansion (`<<< "$y"`). That now counts. A target with an unquoted `$(…)` still does not.

## Rest of the change (as in iteration 2)
- `rules.py:706` `partial_evidence` runs after the normal assessment, so the floor, its reason and
  earlier rejections are already there. `:728` is rule 1, `:765` is rule 2, `:371` reads the
  prefix from the word parts the walker publishes.
- `rules.py:688` `option_raise` is moved out of the `evaluate` loop, so both paths share one table.
- `src/nl_shell/gate/__init__.py:251` passes both readers, for root text the walker trusts.
- `targets/ubuntu-26.04/commands.toml:416` marks the `bash`/`rbash` row. Nine vectors added.
- Spec §4.1 (`v1.md:218`), threat model (`:244`), architecture §8.3 (`:82`). No ADR or pin change.

## Decisions to look at in sign-off
- **The second walk can exhaust the allowance.** A near-limit line with an escaped blank and a
  `bash -c` candidate can become decision C (`privileged`, rejected) where it was `destructive`.
- **An option that still needs its value adds nothing.** `bash -c "sudo -p $x"` keeps the floor,
  although direct `sudo -p $x` is rejected. The brief asks for a *completed* option.
- **`sudo.ws -h host -S $x` keeps the floor in rule 2.** Reading stops at `-h` for every row,
  although `sudo.ws` alone would take the host and then read `-S`.
- **Rule 1 equals the direct command**, so `bash -c 'sudo -h true -S $x'` is rejected, as
  `sudo -h true -S $x` is today.
- **Wholly literal text stays opaque.** `bash -c 'sudo -S true'` is unrejected `destructive`, while
  `bash -c 'sudo -S $x'` is rejected. The brief limits rule 1 to a trailing scalar. This inversion
  probably deserves a follow-up issue.

## Ruled out
- Using `published_in_full` alone: 57 fewer lines in `parse.py`, but `x=1; bash -c 'sudo -S $x'`,
  `( … )` and `if …; then …` would lose the evidence, because it only places plain lists.
- No argument proof: the same saving, but 33 tests fail. `bash -c \  'sudo -S $x'` would be rejected
  for a text that bash never runs.
- Reading positions from the tree-sitter tree: ADR-0029 leaves the parse and walk to bashwalker.
- `%` as the replacement character: it does not parse in a command name (`bash%-c`). `,` parsed in
  all 34 contexts tried.

## Refute-your-own-test
- **(a) Genuine red? Yes.** `run-verify.sh` on the final patch: 128 of 337 failed with the
  production hunks reverted, with no import errors, and all 337 pass with the fix. The other 209
  are near misses and controls that are green either way by design. Five mutants also went red: the
  `-h` stop removed (10 failures), no argument proof (33), a whole-input proof as in iteration 1
  (29), and two smaller parts of the replacement pattern (2 each). The mutants ran just before the
  last guard was added (a redirect without a target).
- **(b) Production path? Yes.** Every verdict comes from public `gate.classify` with the shipped
  Ubuntu policy. The allowance tests observe the real walker. The invalid-policy test uses an
  edited copy of the target.
- **(c) Fixture includes the fault? Yes.** The brief's exact opaque inputs and the reviewers'
  failing inputs are used. In the exhaustion case the second text really starts with 0 units.

## Other evidence (one-off scripts, not shipped)
- The argument check against real bash with a stub named `bash`: 18,000 generated inputs on the
  final code gave 7,557 usable commands. None was wrongly accepted. 221 were refused although bash
  passed the exact arguments, all because of the command's own redirect: 146 have an unquoted
  substitution in its target and 75 a hidden blank attached to it. None came from another command.
- Base against patched on 15,000 random commands in both origins, on the final code: 4,018 of
  30,000 results changed, none with a lower class, a lost rejection or a lost reason.
- Near-limit (8 KiB) inputs: at most 0.07 s.

## Not verified here
- T3 is **red in this sandbox**: 5 failed, 6182 passed, 2 skipped. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, and the log shows `PermissionError` on
  sockets. The patch does not touch that code, but I did not rerun them on the base. The brief
  lists the listener requirement, so T3 needs a rerun where sockets work.
- The pre-commit hook itself was not run. `gitleaks stdin` on the patch and `git diff --check` are
  clean, and the docs link and ADR index checks pass. The repo configures no formatter or linter.

## Left in the worktree
Untracked scratch files named `.pdca-*` (including a base copy in `.pdca-base/`). None are in
`patch.diff`.
