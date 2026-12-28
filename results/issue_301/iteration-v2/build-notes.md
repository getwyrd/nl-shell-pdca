# Build notes: decision B′ partial evidence (#301), iteration 2

Line numbers are for the patched tree on base `dc9355e` (the wave's folded base). The starting
point was the iteration 1 patch. This round fixes its four findings and keeps its design.

## Findings addressed
1. **A completed option was lost when a later one was open** (adversary, security review).
   `scan(..., completed=True)` (`src/nl_shell/gate/rules.py:1162`) now ends before the first
   option the prefix leaves open, and rule 2 (`:737`) uses everything before it.
   `bash -c "sudo -S -u $x"` is rejected in both origins. `"sudo -i -u $x"` is `privileged` and
   rejects a proposal. The pinned `"sudo -u -i $x"` keeps the floor.
2. **An unrelated escaped blank removed the evidence** (C5, adversary).
   `shows_every_argument` (`src/nl_shell/gate/parse.py:331`) now looks only at gaps that touch the
   command's own words, redirects or prefix assignments. It also catches hidden `\v`, `\f` and
   `\r` arguments, which iteration 1 missed. It runs only for a `bash -c TEXT` candidate.
3. **`env -S` under-raise** (adversary). Named as an exception in the spec and threat model, and
   pinned. An option that takes code or a split string now ends the reading (`rules.py:895`).
   Before, `bash -c 'env -S "bash -c" sudo $x'` was raised but `'env -S sudo true $x'` was not.
4. Rule 1 now also adds the "path outside the system directories" reason the direct command gives.

## Rest of the change (as in iteration 1)
- `rules.py:680` `partial_evidence` runs after the normal assessment, so the floor, its reason and
  earlier rejections are already there. `:697` is rule 1, `:737` is rule 2.
- `rules.py:662` `option_raise` is moved out of the `evaluate` loop, so both paths share one table.
- `src/nl_shell/gate/__init__.py:240,263` passes the walker under the shared allowance.
- `targets/ubuntu-26.04/commands.toml:416` marks the `bash`/`rbash` row. Eight vectors added.
- Spec §4.1 (`v1.md:218`), threat model and architecture §8.3 (`:82`). No ADR or pin change.

## Decisions to look at in sign-off
- **An option that still needs its value adds nothing.** `bash -c "sudo -p $x"` keeps the floor,
  although direct `sudo -p $x` is rejected. The brief asks for a *completed* option. The spec says so.
- **Rule 1 equals the direct command.** Typed `bash -c 'sudo $x'` is rejected, as `sudo $x` is.
- **Wholly literal text stays opaque.** `bash -c 'sudo -S true'` is unrejected `destructive`, while
  `bash -c 'sudo -S $x'` is rejected. The brief limits rule 1 to a trailing scalar. This inversion
  probably deserves a follow-up issue.
- **`"sudo --preserve-env -i $x"` raises for `-i`.** This follows how the target row reads a word
  that starts with a dash, as the direct command does.

## Ruled out
- Deleting `if unknown: return` alone: `scan` reads on, so `"sudo -u -i $x"` would be raised.
- Letting `env -S` give the direct verdict: a one-condition change in `code()`, but then the words
  after a nested `bash -c` in the split string count, and the brief keeps nested Bash opaque.
- Matching the whole command text from every possible start: I wrote it, 60 added lines in
  `parse.py` against 38 now, and it scans the input once per command.
- Reading gaps from the tree-sitter tree: ADR-0029 leaves the parse and walk to bashwalker.

## Refute-your-own-test
- **(a) Genuine red? Yes.** `run-verify.sh` on the final patch: 103 of 293 failed with the
  production hunks reverted, with no import errors, and all 293 pass with the fix. The other 190
  are preservation cases (near misses, controls) that are green either way by design.
- **(b) Production path? Yes.** Every verdict comes from public `gate.classify` with the shipped
  Ubuntu policy. The exhaustion test observes the real walker and lowers its allowance, the
  no-walk test observes it, and the invalid-policy test uses an edited copy of the target.
- **(c) Fixture includes the fault? Yes.** The brief's exact opaque inputs and the reviewers' failing
  inputs are used. In the exhaustion case the second text really starts with 0 units.

## Other evidence (one-off scripts, not shipped)
- Base against patched on 30,000 random commands in both origins: 1,688 of 60,000 results changed,
  none with a lower class, a lost rejection or a lost reason.
- The argument check against real bash, on the 3,289 usable commands of 4,925 generated ones: no
  command was wrongly accepted and none was needlessly refused.
- Near-limit (8 KiB) inputs: at most 0.13 s.

## Not verified here
- T3 is **red in this sandbox**: 5 failed, 6138 passed, 2 skipped. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, with `PermissionError` on sockets. The
  same five fail on the unpatched base here. The brief lists that listener requirement, so T3
  needs a rerun where sockets work.
- The pre-commit hook itself was not run. `gitleaks stdin` on the patch and `git diff --check` are
  clean, and the docs link and ADR index checks pass. The repo configures no formatter or linter.

## Left in the worktree
Untracked scratch files named `.pdca-*` (including a base copy in `.pdca-base/`), and an
intent-to-add index entry for the new test. None are in `patch.diff`.
