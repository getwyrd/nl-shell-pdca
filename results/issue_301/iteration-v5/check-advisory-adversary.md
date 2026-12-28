# Adversarial review: decision B′ partial evidence

**Result: refuted on one point.** The argument proof accepts a command whose argv the walk got wrong, and typed input is then wrongly hard-rejected.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:332` (`_SKIPPED`/`_DROPS`) and `src/nl_shell/gate/parse.py:381` (`whole_invocations`): **the walk also drops a lone `-` before a numbered redirect, and the proof misses it.**
  - Failing cases: `bash -c - 2>/dev/null 'sudo -S $x'`, and the same with `2>&1` or `1>f`. No escaped or unusual blank is involved.
  - Real bash passes `<-c> <-> <sudo -S $x>`, checked with a recording `bash` function. The command text is therefore `-`, and `sudo -S $x` is only `$0`.
  - The pinned walker publishes `bash -c 'sudo -S $x'` plus the redirect, in a trusted tree.
  - With the patch, both origins give `privileged`, **rejected**, `forbidden stdin option`. On the pre-fix base both give `destructive`, unrejected, opaque only.
  - Cause: `published_in_full` correctly refuses to place the command. `whole_invocations` then finds nothing to mark (`marked == source`), so it reuses the first walk's layer and vouches for it.
  - `bash -c 'sudo -S $x' - 2>&1` fails the same way: bash passes an argument after `TEXT`, which spec §4.1 excludes, but the evidence is still added. The form with a visible argument, `… arg0 2>&1`, correctly keeps the floor.
  - This breaks the spec's "The gate must also know every argument bash passes to this command", and it is the same class as iteration 3 fix 3. `test_hidden_argument_adds_nothing` covers only blanks and closes. Listing one more skipped token would leave the same gap for the next one. A sounder check is that nothing but blanks lies between the published pieces of the command itself. Add both-origin tests, with and without `x=1;`.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1211`, `docs/design/specs/policy-gate/v1.md:274`, `tests/test_gate_partial_evidence.py:368`: **the stated reason for stopping rule 2 at `-h VALUE` is false for the target's sudo-rs, and it loses a refusal.**
  - The spec and the test comment say sudo-rs reads `true` as the command in `sudo -h true -S $x`. In upstream sudo-rs v0.2.13, `src/sudo/cli/mod.rs:511,571-584`, `h` is in `TAKES_ARGUMENT_SHORT` and consumes the next argument. The parser then refuses the option as invalid. It never runs `true`. The target inventory pins 0.2.13-0ubuntu1.3.
  - Lost evidence: `bash -c "sudo.ws -l -h localhost -S $x"` stays `destructive` and unrejected. The `sudo.ws` row describes one implementation, so "only some implementations" does not apply, and the direct `sudo.ws -l -h localhost -S` is already pinned as forbidden (`tests/test_gate_commands.py`). `bash -c "sudo -l -h localhost -S $x"` is lost too, while its rule 1 twin is rejected.
  - Opposite direction: `bash -c "sudo -h -S $x"` is rejected for `-S` and pinned at `tests/test_gate_partial_evidence.py:313`. sudo-rs 0.2.13 takes `-S` there as the value of `-h`. The spec sentence, which ends reading at `-h`, also contradicts that test.
  - Low severity: the misses fall back to today's floor, and the over-raise hits a command that does nothing useful. The spec must still not state a wrong fact about sudo. Basis: upstream source at the tag. The installed binary refuses to start in this sandbox (`no_new_privs`), and Ubuntu's patches were not checked.

- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:251`: **"Text in another command can still cost the evidence in one case" is not true as written.** Iteration 4 asked for exactly this claim to be accurate.
  - Evidence is skipped whenever the whole input is untrusted (`src/nl_shell/gate/__init__.py:268`), which covers valid bash with no unusual blank. Typed `bash -c 'sudo -S $x'; alias ll=ls` and `bash -c 'sudo -S $x'; cat <<\EOF` (with a body) are `destructive` and unrejected. With `cat <<EOF` the input is `privileged` and rejected.
  - A proposal is still rejected in these cases by the unparseable-input rule, so only typed input is affected. This needs a wording fix, not new behaviour: name untrusted input as a second case. Spec §4.1 says only "The input must parse", which does not tell a reader that an `alias` elsewhere counts.

## Attempted and not refuted

- **Red→green evidence.** Reproduced independently in a scratch environment with the pinned dependencies: 347 failed and 285 passed on the pre-fix base, matching the C4 log. The tests call the public `gate.classify` with the shipped target. The 285 early passes are floor and control cases, so they show no regression but do not demonstrate the fix. The full suite was not re-run; T3 rests on its log.
- **Differential fuzz against real bash.** 160,000 generated inputs; the roughly 106,000 whose tree the walk trusts were compared with the argv a recording `bash` function received (`C.UTF-8` and `C`). The false positives I examined that were not harness artefacts (a failed redirect, a skipped `&&`, `\\` before the text) traced to the lone `-` above. The misses listed were mostly hidden characters or unquoted substitutions, which fall back to the floor.
- **Here-doc delimiters (iteration 4 fix).** Escaped, partly quoted and doubled-backslash delimiters never vouched for a hidden argument. Those that lost the evidence were already untrusted in the first walk.
- **Rule 1 against the direct command.** About 45 commands compared. Apart from code-taking heads and the declaration exceptions the spec names, the differences were direct classes below the floor or texts whose own walk is untrusted or not in the reviewed form.

<!-- pdca:leaf-complete -->
