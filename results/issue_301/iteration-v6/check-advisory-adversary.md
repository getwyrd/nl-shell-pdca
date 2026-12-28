# Adversarial review: decision B′ partial evidence

Result: the red→green proof holds and I found no verdict that drops. One concrete input class breaks the "same as the direct command" rule of complete text.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:726`: **complete text drops all evidence when the command holds a bare `{}`**, the usual `find -exec` and `xargs -I{}` form.
  - `bash -c 'find . -exec sudo -S chown {} $x'` is `destructive` and **not rejected** in both origins, with only the opaque reason. The direct `find . -exec sudo -S chown {} $x` is `privileged` and rejected in both, with `forbidden stdin option`. `bash -c 'xargs -I{} sudo -S $x'` and `bash -c 'sudo -S mv {} $x'` lose it the same way. With `-I R`, `bash -c 'xargs -I R sudo -u -- -S $x'` is rejected.
  - Cause: the guard is `all(w.literal for w in fixed)`, and the walker publishes `{}` as not literal. Bash never expands it. `_verbatim` (`src/nl_shell/gate/rules.py:317`) already exists for exactly this, but the new code does not use it.
  - It contradicts `docs/design/specs/policy-gate/v1.md:254-256`: words "literal up to a last one" add "what the same command gives when written directly". No test covers a `{}` in the text.
  - Trial in a scratch copy: `any(_verbatim(w) is None for w in fixed)` gives the direct class and rejection for the `find` and `sudo -S mv` cases, `bash -c '{} $x'` stays at the floor, and all 755 bundle tests still pass. Add both-origin tests. It is an under-raise, never a drop below the pre-fix verdict.

- Note, no action needed in this PR: `src/nl_shell/gate/parse.py:398-399` and `docs/design/specs/policy-gate/v1.md:240` imply that a comment cannot supply a command. It can when the pinned walker misreads the comment. In `true $\  # ; bash -c 'sudo -S $x'` real bash runs only `true`, but the walker publishes the commented command and both walks agree on it, so typed input is now rejected (it was `destructive` before). The cause is older than this diff: `true $\  # ; sudo -S $x` is already rejected on the pre-fix base. It fails closed, the input is contrived, and the walker pin is out of scope.

## Attempted and not refuted

- **Evidence.** Re-run here with the pinned `bashwalker` 0.2.1: 441 of 755 tests fail without the production change and all 755 pass with it, matching `gate-logs/C4-verify.log`. The tests call the public `gate.classify` on the shipped Ubuntu policy, not a copy. I did not re-run the whole suite (T3); its log shows 6605 passed, 2 skipped.
- **Raises only.** 40,000 generated `bash -c` inputs, both origins, before against after: no lower class, no lost rejection, no lost reason. Inputs that end in decision C were left out of this comparison.
- **Argument proof** (`src/nl_shell/gate/parse.py:389`). The 4,426 of those inputs that gained typed `forbidden stdin option` were run against real bash with a stub that prints its arguments. I excluded inputs that move or duplicate fd 0 or 1 with a trailing `-`, because they break the stub's output. Apart from the comment misread above and one line of the same shape where bash printed nothing, each input really ran at least one `bash` with exactly `-c TEXT`. For inputs with several `bash -c` commands, this does not show which one gave the evidence.
- **Option rules.** 4,792 option and `--` combinations over the shipped rows: neither form ever exceeds the direct command's class (or the floor) or rejects where it does not. The direct commands themselves are unchanged.
- **Cost.** Inputs filled to the 8,192-byte cap (many distinct texts, redirects, here-docs, blanks, backslashes) finish within 0.25 s. The large ones reach decision C, as the spec now says.

<!-- pdca:leaf-complete -->
