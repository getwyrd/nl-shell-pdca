# Adversarial review: decision B′ partial evidence (#301)

One refutation landed, on rule 2. The red→green evidence and the four carried-forward fixes held.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1228`: **rule 2 reads past `sudo -h VALUE`, an option boundary the prefix does not prove, so `bash -c "sudo -h true -S $x"` is wrongly rejected, typed input included.**
  - **Failing case:** `bash -c "sudo -h true -S $x"` is `privileged`, **rejected in both origins**, with `forbidden stdin option`. `bash -c "sudo -h true -i $x"` is `privileged` with `opens a shell`, and a proposal is rejected. Both were unrejected `destructive` before the patch.
  - **Why the boundary is unproved:** the merged `sudo` row has `-h` as `maybe_next` (`targets/ubuntu-26.04/commands.toml:39`), but the `sudo-rs` row declares it a plain flag. Under sudo-rs, `true` is the command word and `-S` is its argument. The gate's own rows show the split: `bash -c "sudo-rs -h true -S $x"` keeps the floor.
  - **Cause:** the `completed` stop covers only `arity == "union"`. A `maybe_next` option with a separate value falls through and consumes it.
  - **What it contradicts:** the patch's spec says reading ends at "one whose separate value only some implementations take" (`docs/design/specs/policy-gate/v1.md:246`). The brief requires the earlier verdict for "an unproved option boundary". The same situation with `--preserve-env true -i $x` is handled and pinned (`tests/test_gate_partial_evidence.py:244`); no test covers `-h`.
  - **Fix:** in `completed` mode, also stop at a `maybe_next` option followed by a separate non-option word. Add both-origin cases for `sudo -h true -S $x` and `sudo -h true -i $x` (floor), and `sudo -S -h true -i $x` (`-S` only). Do not change the direct scan: `tests/test_gate_commands.py:246` pins `sudo -h localhost -S …` as rejected.
  - **Severity:** low. It over-raises an unusual command and never lowers a verdict, but a typed rejection cannot be confirmed past.

- **Known limit, no action asked** — `src/nl_shell/gate/rules.py:717`: an unquoted tilde or glob before the scalar switches rule 1 off. `bash -c 'sudo -S ~/a $x'` stays unrejected `destructive`, and so does `bash -c 'sudo rm -rf /etc/* $x'`. The direct forms are `privileged`. The spec's "words are literal up to a last one" covers this, and it never falls below the old verdict.

## Attempted and could not refute

- **Red→green evidence.** Re-run in a fresh environment with the pinned dependencies: 103 of 293 tests fail on the base tree, and all 293 pass with the patch. The tests call the public `gate.classify` with the shipped Ubuntu policy, not a copy. The other 190 are near-miss and floor guards that rightly pass on both sides. All `tests/test_gate*.py` pass (4647 passed, 1 skipped).
- **Raises only.** Compared base and patch on 443 commands in both origins: many heads and options, both quotings, and roughly 30 surrounding contexts (pipelines, compound commands, substitutions, here-docs, prefix assignments). No class, rejection or reason was lost. The one exception is decision C when the command budget runs out (300 nested `sudo` words), which is specified.
- **Hidden arguments.** Generated 32,000 commands in two runs, ran those that parse in real bash with a stub `bash` function, and compared the arguments it received with the gate's evidence. In no case did the gate add evidence when bash passed a different command text, apart from a suffix joined to the scalar (`$xdo`), where `sudo -S` still runs. The remaining misses were untrusted parses, `time bash -c …` (a wrapper, documented) and existing `<<<$` and `$\ ` walker misreadings.
- **Carried-forward findings.** `sudo -S -u $x`, `-S -p $x`, `-S --user $x` and `-i -u $x` keep the completed option. `sudo -u -i $x` keeps the floor. An escaped blank in an unrelated command no longer suppresses evidence. The `env -S` exception is in the spec and tested.
- **Unbounded work.** `shows_every_argument` is not charged to a budget, but the 8 KiB input cap bounds it: the worst input I built took 0.08 s, against 0.03 s on the base tree.

<!-- pdca:leaf-complete -->
