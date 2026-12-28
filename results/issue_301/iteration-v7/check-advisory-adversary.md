# Adversarial review: decision B′ partial evidence (iteration 7)

**Result:** I could not refute the central claim. The red→green proof reproduces, and I found no false raise and no
borrowed argument proof. I did find two under-raises where the code and spec §4.1 disagree. Both fall back to today's
floor, so neither drops below the earlier verdict.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:366` (`_own_words`) and `docs/design/specs/policy-gate/v1.md:232`:
  **an unquoted substitution in the command's own prefix assignment removes the evidence, and the spec does not say so.**
  - `A=$(id) bash -c 'sudo -S $x'` and `A=$((1)) bash -c 'sudo -S $x'` stay `destructive` and unrejected in both origins.
    The result is the same behind `x=1;`. The walk trusts these inputs.
  - ``A="$(id)" bash -c …``, ``A=`id` bash -c …`` and `A=$HOME bash -c …` are `privileged` and rejected with
    `forbidden stdin option`.
  - The spec asks only for "a plain `NAME=VALUE`". It names the unquoted `$(…)` / `$((…))` limit for a redirect's
    target only (`v1.md:233-234`), so a reader would expect `A=$(id)` to count.
  - The limits test covers `>$(true)`, `y+=2` and `y=(1 2)`, but not this form (`tests/test_gate_partial_evidence.py:284`).
  - Smallest fix: name assignment values in that spec sentence and pin one case in both origins. The proof itself does
    not need to change. This is a documentation gap, not an unsound proof, so I do not think it triggers the
    iteration 6 fallback.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:753` with `:766` and `:961`: **a `--` that is an option's value is
  still taken for the end-of-options marker when `xargs` replaces it.** Low severity (P3), because the input is contrived.
  - `bash -c 'xargs -I- sudo -u -- -S $x'` keeps only the floor in both origins. The direct command is `privileged` and
    rejected, and so is the text form with `-I%`. `-I -` and `-I --` fail the same way.
  - Cause: `dash_values` records words by `id()`, but `_replaced` (`rules.py:357`) builds a new `Word` for each argument
    that contains the replacement string. The `--` in `fixed` is therefore never recognised as a value.
  - This contradicts "A `--` that a row reads as an option's value is not the marker" (`v1.md:277`).
  - Fix it, or name the limit in the spec. A follow-up issue would also be reasonable at this severity.

## Attempted and not refuted

- **Red→green evidence.** I re-ran the bundle test with the pinned dependencies: 947 passed with the patch. With the
  production, policy and doc changes reverted, 599 failed and 348 passed, the same counts as `gate-logs/C4-verify.log`.
  The failures are assertion failures through the public `gate.classify`, not import errors. I did not re-run the whole
  suite (T3); for that I rely on `gate-logs/T3-suite.log`.
- **Argument proof, false accepts** (`src/nl_shell/gate/parse.py:397`, `placed_in_source`). I generated 56,000 inputs in
  four seeded runs, mixing redirects, here-docs, substitutions, reserved words, escaped newlines, lone `-`, `case`,
  functions and `coproc`. About 9,900 were classified with `forbidden stdin option`, and real bash ran them. No accepted
  command received a different `-c` text or a hidden argument. Eight outputs were flagged. I read them as artefacts of
  my harness (background jobs writing into the next record, or `sudo -S` standing as its own command). An earlier run
  of 12,000 flagged only suffixes joined to the text, such as `'…'2>&1`, which bash also joins.
- **Over-raising.** I compared about 120 command texts with their direct commands, in both rules and both origins. No text
  form was rejected where the direct command was not. Apart from the second finding, the under-raises I saw match limits the
  spec names: code-taking rows, split strings, non-literal words such as `~/a`, the real `--` marker and untrusted text.
- **Resource bounds.** Inputs at the 8192-byte cap with hundreds of distinct commands or redirects took at most 0.31 s
  and ended in decision C or the floor. A long list of ordinary `bash -c '… $x'` commands can now reach decision C. The
  spec documents this and an earlier sign-off accepted it.
- **Earlier findings.** The iteration 1-6 cases are in the bundle test, and that test passes here.

<!-- pdca:leaf-complete -->
