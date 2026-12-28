# Adversarial review: issue 298, `env -S` split strings

I could not refute the red→green evidence or the decoder. One case falls below the base verdict and contradicts the wording of the new docs. It needs a decision.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:770`: the floor for runtime values does not hold for a wrapper the target has no row for.
  - **Case:** `env -S 'ionice -c' 3 -c $Y printf x` is `destructive` with `runs code the gate cannot read` on the base. With the patch it is `mutating`, not rejected in either origin, with only `not allowlisted`.
  - **Confirmed for real:** with `Y='2 <inert script> INJ'`, bash and uutils `env` 0.10.0 ran the injected script instead of `printf`. This is the same injection as sign-off point 1 of iteration 3, one program further in.
  - **Cause:** the check needs a row with mode `argv` or `replace-argv`. `ionice`, `stdbuf`, `setsid`, `flock` and `unshare` have no row, so `command` treats them as ordinary unknown programs.
  - **Unwarranted claim:** `.oss-scanner/threat_model.md:284-286` says the floor stays for every non-literal argument up to the command word, also "in a wrapper that the string starts". `docs/design/specs/policy-gate/v1.md:329` says the same. Neither limits this to wrappers with a row, and the residual gaps do not name it.
  - **Decision:** the direct form `env ionice -c 3 -c $Y printf x` is also `mutating`, so the verdict follows the direct-form rule. Either accept that and limit both sentences to wrappers the target declares, naming the gap, or keep the floor when an unknown command in a decoded argv has a non-literal argument. I would take the first; the second would also raise harmless commands with a variable argument.

## Attempted and not refuted

- **Evidence.** I re-ran `tests/test_gate_env_split.py` on the target with the pinned bashwalker and tree-sitter: 331 passed. I did not re-run the red leg as a whole. `gate-logs/C4-verify.log` shows 173 of 331 failing on assertions with no collection errors, and I confirmed on the base source that `env -S 'true'` is `destructive` and opaque. The tests call the public `gate.classify`, not a copy.
- **Decoder (`src/nl_shell/gate/uutils_env.py:27`, `:85`).** I compared about 14,500 random decoded argument lists with the installed uutils `env` 0.10.0. There were 117 differences. The 14 I looked at all involve the malformed option `-u=`. In most of them the real `env` refuses to run; in the one where it ran, it took `=` as the value of `-u`, as the gate does.
- **Whole path.** I ran 180,000 random lines through the gate and, where it dropped the floor, through real bash and `env`, with hostile values for `$Y` and `HOME`. The inert script started in about 76,000 of those runs. I compared the ones where the gate saw a split option, and the command that ran always matched the one the gate assessed. The lines used only `env`, `nice`, `timeout` and an inert script, so this does not cover the case above.
- **Tests.** I tried 29 mutations of the new code against the bundle test, and 21 were caught. I judged the eight survivors redundant guards, display text or low-value branches, and found no lowered verdict behind any of them.
- **Resources.** Long chains of `env -S ''` and repeated `sudo` words up to 8 KB end in decision C within 0.1 s.
- **Loader, `PATH`, `find`, `xargs`, stdin and launcher variants.** None of the variants I tried by hand gave a verdict below the direct form.

<!-- pdca:leaf-complete -->
