# Adversarial review: issue 212

**Result:** no input under "Must be refused" gets past the fix, and the red→green evidence is genuine. I found one new false refusal the builder can fix, and one policy effect for sign-off.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:382-391` (used at `:451-453`): **a lone `exec` that has options is mistaken for `exec COMMAND`, so an unrelated `sudo` is refused as fed.** `_exec_of_command` only checks that `exec` is not the last word. It therefore accepts `exec --`, `exec -c` and `exec -a x`, which start no command and leave their redirects on the shell.
  - Failing case: `echo hi | { exec -- </etc/hostname; sudo ls; }` was `privileged`, not rejected, on the base. It is now rejected with `forbidden stdin feed` in both origins. `exec -a x </etc/hostname` and `exec -c </etc/hostname` in the same place do the same.
  - The refusal is wrong. With `cat` for `sudo ls`, real bash prints the content of `/etc/hostname`, not `hi`, for the `--` and `-a x` forms.
  - The plain spelling `echo hi | { exec </etc/hostname; sudo ls; }` is still not rejected, so the verdict depends on an option that changes nothing.
  - This contradicts the function's docstring, the "False for all when … a lone `exec`" promise at `parse.py:446-448`, and `docs/design/specs/policy-gate/v1.md:710-712`. The brief also puts a lone `exec …;` out of scope. The tests cover only `exec 2>/dev/null; sudo ls`.
  - It errs on the strict side and the input is rare, so severity is low. Fix: skip `exec`'s own options (`-c`, `-l`, `-a NAME`, `--`) before deciding that a command follows, and add these forms as controls.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/parse.py:216-219`, `docs/design/specs/policy-gate/v1.md:699-701`: **with a pipe on the line, a copy of a descriptor that is not the feed is now refused too.** `echo hi | sudo ls <&2` was confirmable on the base and is now rejected with `forbidden stdin feed` in both origins, although bash gives `sudo` the original stderr (checked with `cat <&2`). This follows from §4.1 rule 1 ("Any other copy (`<&2`, `0<&0-`) proves nothing"), which the brief adopts, so it is not a coding error. It does refuse a command that no feed reaches, while the brief's similar control `sudo true 0<&2 2<<EOF` stays confirmable. Accept it knowingly as part of the policy decision the brief leaves to sign-off.

## Attempted to refute; could not

- **The evidence.** I re-ran `tests/test_policy_gate.py` with the pinned bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. On the base source with the new tests, 107 failed and 269 passed. On the patched source, 376 passed. Both match `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy of the logic (`tests/test_policy_gate.py:629-630`). I did not re-run the full suite; for that I rely on `gate-logs/T3-suite.log`.
- **Bypasses.** I ran about 250 lines through both trees, in both origins. They covered wrappers, `exec` spellings, groups, loops, substitutions, `>(…)`, `|&`, target spellings, descriptor shuffles, here-feeds on descriptors 1 and 2, and backslash-newlines. The confirmable cases I found where a feed can still reach `sudo` are the residual gaps named at `.oss-scanner/threat_model.md:294-305`.
- **The carried-forward findings.** An unrelated descriptor 2 here-document, a `|` in a comment, `e\xec`, and `<< E` with a blank no longer cause a false refusal.
- **`bash -c TEXT` with the pipe inside the text.** The verdict is the same with and without the redirect, and unchanged from the base.

<!-- pdca:leaf-complete -->
