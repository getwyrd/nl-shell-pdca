# Adversarial review: issue 305

**Result:** the red→green evidence holds. I found two defects in the new brace-list code, and both can be fixed by iterating. Scripts below run as `L <<< '<S>'` on the target `ubuntu-26.04`.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:396` (called from `:781` and `:1127`; step cap at `src/nl_shell/gate/braces.py:16`): **brace scanning is not charged to the work allowance, so a short input stalls the gate for about 25 seconds.** Every wrapper with an inherited feed calls `read_lists`, and `_made` then expands every word of the rest of the argv, including lists after the command. A list that makes more than 1,024 words raises `Unfollowed`. `lru_cache` does not cache exceptions, so each wrapper scans that list again. Each scan is capped, but the number of scans is not, and none of it reaches `CommandBudget`.
  - Failing case: `"env " * 200 + "true" + (" " + "{a,b}" * 11) * 60`. The whole input is 4,233 bytes and names no elevating command. It takes 23.9 s with the patch and 0.02 s on the base.
  - It grows as wrappers × lists: 20 × 10 takes 0.4 s, 50 × 20 takes 2.0 s, 100 × 20 takes 4.0 s. 230 × 110 (7,153 bytes) takes 25.4 s and 12,650 expansions before the budget error.
  - The result fails closed, but `src/nl_shell/confirm.py:83` and `src/nl_shell/repl.py:268` call the classifier directly, and a model proposal can carry this input. This is the rubric's "Bounded waits and buffers" class. The policy-gate v1 *Work limits* text says that the extra readings spend the shared allowance, which is not true of this scan.
  - Possible fix: charge the scan steps to the budget, or remember unfollowed lists, and do not expand lists after the first `own` words until one of the own lists shows a command. `test_long_commands_with_a_brace_list_keep_their_verdict` uses only small lists that are followed, so it cannot catch this.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1411`: **a `find` brace list still hides an action that the source shows, if an empty variable is attached to it.** `find x -name {x,-exec$z} sudo ls \;` stays `destructive`, not rejected, with no `requests elevation` and no `forbidden stdin feed`, for both origins. Typed input can still be confirmed.
  - In real bash 5.3.9 with GNU find and `readlink /proc/self/fd/0` in place of `sudo ls`, the command runs and prints the feed (`pipe:[…]`). The same script without `$z` is refused.
  - Cause: `shows` compares the whole word text with the exec actions and ignores a made word that is not literal. The wrapper path does treat such a word as a possible command (`may_start`, `:789`), so `timeout {5,sudo$z} ls` is refused.
  - The iteration 6 instruction covers "a brace list whose source shows the action". The documented gap at `docs/design/specs/policy-gate/v1.md:335` covers only a variable that holds the *whole* action. Severity is low, because it is a contrived spelling. Either match a made word whose literal prefix is an exec action, or list this form as an open gap in the spec and the threat model.

## Attempted and not refuted

- **Evidence.** I re-ran it in a fresh environment with the pinned dependencies: 798 passed with the patch, and 445 failed / 353 passed on the base with the new test file. This matches `gate-logs/C4-verify.log`. The tests call the public `nl_shell.gate.classify`, compare full reason sets with the base verdict, and check brace expansion against real bash. I did not re-run the full suite (T3); I relied on its log.
- **"Only raises a verdict."** A differential run of 12,000 generated commands (both origins, nested and root) found no lost reason, no lost rejection, no new reason other than `FEED`, and no origin where `FEED` differs. No root input changed from not rejected to rejected with `FEED`.
- **Data names.** I tried to make an exempt command run its operand with the feed. `exec -a env ls …` does not switch the uutils program on this host. apt 3.2.2 does not take the next word as the value of `-o X::=`, so it has no separate-word form like `dpkg --pre-invoke su`.
- **Name trust.** Changes to `PATH` or loader variables through `read`, `printf -v`, `declare -n`, `mapfile`, `getopts`, `let`, `for`, `${PATH:=…}` and quoted spellings all end the exemption, as do `enable -f` and a `DEBUG` trap.
- **Redirects.** Copies to other descriptors, `<>`, quoted and ANSI-C spellings of `/dev/stdin`, `/proc/1/fd/0`, and `exec 5<&0` followed by a relative `<5` are all refused.
- **Wrappers, `find` and command text.** Combined short options (`systemd-run -Gt`), nested `env -S`, forwarding scripts, `{} +` variants, and pipes into compound commands around `bash -c TEXT` behaved as specified.

<!-- pdca:leaf-complete -->
