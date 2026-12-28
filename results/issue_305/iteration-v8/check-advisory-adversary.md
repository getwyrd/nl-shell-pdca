# Adversarial review — issue 305, iteration 8

**Result: I could not refute the fix.** No finding needs a human decision or another build round. There is one P3 note.

I ran everything against `$PDCA_TARGET`, with the pinned `bashwalker` 0.2.1, `tree-sitter` 0.27.0 and `tree-sitter-bash` 0.25.1, and bash 5.3.9.

## Attempts that did not refute it

- **Red→green evidence: reproduced.** `tests/test_gate_bash_stdin.py` gives 515 failed and 373 passed on the base sources, and 888 passed on the patch. This matches `gate-logs/C4-verify.log`. The acceptance tables call the public `classify` and compare class, rejection and the exact set of reasons (`tests/test_gate_bash_stdin.py:694`, `:881`, `:1062`), so a lost or extra reason fails them. Many of the 373 are "must not change" cases, which pass on the base by design. I did not re-run the full suite (T3) and relied on its log.
- **Bypass search against real bash.** I ran about 21,700 random fed scripts with a stub `sudo` that records whether its fd 0 is the feed. They mixed wrappers, `find` actions, brace lists, redirects and compound commands. The stub got the feed in about 3,700 of them.
  - Every miss I looked at falls into one of three classes that the gate does not claim to cover. The first two are listed at `docs/design/specs/policy-gate/v1.md:339-356` and in the threat model: a variable among the arguments of an unclassified command (`flock f $s ls`), and an unreadable word behind a forwarding script (`sh -c '"$@"' _ $s ls`).
  - The third is an `env -S` string that the gate already left unread on the base, such as `{ env -S 'sudo ls'; } | cat` or `nice env -S 'sudo ls'`. The brief puts text that is not read today out of scope.
- **Lost findings and overreach.** I compared base and patch on about 11,000 random commands, each as a fed script and as root input, for both origins. No class was lowered, no reason or rejection was lost, the only new reason was `forbidden stdin feed`, and no root-input verdict changed.
- **Carry-forward point 1, stall** (`src/nl_shell/gate/rules.py:621`, `src/nl_shell/gate/braces.py:58`). The reported 4 KB input now takes 0.03 s. Seventeen other inputs, up to the 8 KiB limit, took at most 0.05 s.
- **Carry-forward point 2, letter ranges** (`src/nl_shell/gate/braces.py:172`). `flock {a..Z..5}sudo ls` and `find . -name {a..Z..5}-exec sudo ls \;` are refused. I also tried to build a hidden `` `sudo` `` from the backtick that a range makes. Bash stops with "bad substitution" on an earlier word, so nothing runs.
- **Carry-forward point 3, `find`** (`src/nl_shell/gate/rules.py:1437`). `find x -name {x,-exec$z} sudo ls \;` is refused, and `find . -name {a,b} -name sudo` keeps its base verdict.
- **Proof by name (rules 2 to 4).** All of these are refused before `which sudo`: `BASH_CMDS[which]=…`, the same through a nameref, `printf -v` or `mapfile`, `read "PA"TH`, `export PA{TH,X}=…` and `export ${x}PRELOAD=…`. So is `which sudo` behind `chroot`, `unshare -R`, `nsenter -r`, `bwrap` and `systemd-nspawn`.
- **Proof by redirect (rule 1).** Copying the feed to another descriptor and opening it by a relative name (`exec 5<&0; cd /dev/fd; sudo ls <5`) gets no `FEED` reason, but the base already rejects it for using a descriptor above 2.

## Note (P3, not blocking)

- `docs/design/specs/policy-gate/v1.md:634` says that a harmless fed command loses its reasons to the exhausted allowance only when it is "very long", and names long prefix chains and nested brace lists. A short command can do it too. `possible_command` reads the rest of an action again for each nested `-exec` after an expansion (`src/nl_shell/gate/rules.py:1513-1518`), so the work multiplies with depth. Concrete case, about 120 characters: `find $a -exec find $b -exec find $c -exec find $d -exec find $e -exec find $f -exec find $g -exec find $h -exec true \;`. The base gives `destructive`, not rejected, with four reasons. The patch gives `privileged`, rejected, with only `command work budget exhausted`. It fails closed and the window is narrow: seven nested `find $x` keep their verdict, and the base itself runs out at ten. One more example in that paragraph would be enough, and it can go to a follow-up issue.

<!-- pdca:leaf-complete -->
