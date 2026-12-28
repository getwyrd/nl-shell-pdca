# Adversarial review: decision B′ partial evidence (iteration 8)

One concrete gap found. It is a missed raise: no wrong refusal, and no drop below today's floor. The red→green evidence and the argument proof held.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:754-758` (`complete_text`): **a `--` that ends the options of one `find -exec` child removes the evidence of a later, separate `-exec`.** (Low severity.)
  - Failing case: `bash -c 'find . -exec grep -- -x {} \; -exec sudo -S chown a {} $x'` is `destructive` and not rejected, in both origins. The direct command is `privileged` and rejected in both.
  - Controls: with `grep -- x` or `grep -e -x` in the first child, the text form is rejected. With the `sudo -S` action placed before the `grep -- -x` action, it is rejected too.
  - The same loss without `-S`: `… \; -exec sudo chown a {} $x` stays `destructive`, while the direct command is `privileged` and rejects a proposal.
  - Cause: `words = fixed[: marker + 1]` cuts the whole outer argv at the first real marker. That `--` ends only `grep`'s options. After `\;`, `find` reads a new action, so the later `-S` does not stand after an end-of-options marker that applies to it. With `sudo` replaced by a harmless `echo`, real `find` ran the second action.
  - The spec sentence at `docs/design/specs/policy-gate/v1.md:275` covers this only by its literal wording. Its examples (`sudo -- -S`, `sudo rm -- -f`) all concern options the marker does govern, and no test pins the `find` case.
  - Fix: limit the cut to the `-exec` child that holds the marker. Or keep the floor, name this limit in spec §4.1 and the threat model, and pin it in both origins. `bash -c 'find . -exec sudo -- -S {} $x'` must keep the floor either way.

## Attempted to refute, could not

- **Red→green.** Re-run here: `tests/test_gate_partial_evidence.py` gives 1075 passed on the patched tree, and 708 failed / 367 passed with that test file on the pre-fix source. This matches C4. The tests call the public classifier with the shipped Ubuntu rules. I did not re-run the whole suite and rely on the T3 log for it.
- **Wrong refusal from the option rules.** I compared about 55,000 generated texts in both quote forms and both origins with the direct command. None was rejected where the direct command was not, none got a class above both the direct one and the floor, and none lost the opaque reason.
- **Argument proof, false evidence (`src/nl_shell/gate/parse.py:441`, `placed_in_source`).** I generated 1.5 million inputs with odd blanks, redirects, quotes, here-docs and Unicode spaces around the command. About 29,000 gained the refusal from B′ alone, and I ran those in real bash with a stub `bash` that prints its arguments. In 14 the stub printed nothing, because of a failed redirect or a short-circuited `||`. No case showed a different argument list.
- **Argument proof, interference from neighbours.** 600,000 generated neighbours gave no new case in the samples I read (the 25 shortest per run). What remained was a form the spec already leaves at the floor, a substitution or expansion attached to the command itself, or a line the first walk misreads before this patch acts (`$` alone on the line before, or `\v#`).
- **Iteration 7 items.** The `xargs -I-` cases and the `A=$(id)` limit are pinned by passing tests, and the search now spends the command allowance.
- **Budget.** Inputs with many `bash -c` commands newly reach decision C: about 190 distinct ones in 4 KB behind `x=1;`, and 8 KB without it. An 8 KB script of escaped blanks with one such command also does. Spec §4.1 and the threat model state this, and iteration 4 accepted it.

<!-- pdca:leaf-complete -->
