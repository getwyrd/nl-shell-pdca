# Adversarial review: #284, bounded classification of literal Bash text

**Scope of my re-run.** I could not run the gate here. No interpreter in this sandbox has `bashwalker` or `tree_sitter`, and the target has no `.venv`. I judged the red→green evidence from the frozen `gate-logs/C4-verify.log`: before the fix, 61 of 873 tests fail, all in `tests/test_gate_text.py`, and they pass after it. I checked the shell semantics below with the real `bash` and `dash` binaries on this host, where `/bin/sh` points to `dash`.

## Findings

- NEEDS-HUMAN [impl] — **Code run by `sh`, `dash` or the target shell is read with Bash's grammar, so a payload can hide a root shell from the gate.** At `targets/ubuntu-26.04/commands.toml:412-418`, `sh`/`dash` get `grammar = "bash"`. At `rules.py` `bash_text`, `target-shell` is treated as Bash when `default_shell` is set. On Ubuntu, that default shell is `/bin/sh`, which is `dash`, and it is what `script`, `unshare` and `chroot /` (`commands.toml:432-454`, `:578`) run. Bash and dash read `$'…'` differently.
  - **Concrete failing case.** Classify `sh <<'EOF'\necho $'a\' ; sudo -i ; #'\nEOF` with `origin="proposal"`.
    - Bash reads the body as one `echo` command whose argument is a single ANSI-C string (`a' ; sudo -i ; #`).
    - Dash reads `echo $a\`, then runs `sudo -i`, then a comment. I confirmed this on the host by substituting `echo PWNED` for `sudo -i`: bash printed `a' ; echo PWNED-would-run ; #`, while dash printed `$a\` and then `PWNED-would-run`.
    - So the patched gate should return the wrapper floor, `mutating` with `rejected=False`, while the command actually opens a root shell. Row 54 and `test_nested_root_shell_uses_origin` require `privileged`/rejected for that. Before the patch the same input was at least `destructive` with the opaque reason, so this is a new under-classification.
  - **Other forms with the same problem:** `sh -c`, `dash -c`, `script --command=…`, `script <<<…`, `unshare <<<…`, `chroot / <<<…` and `sg`/`newgrp -c`.
  - **Why the tests miss it.** The new tests only use payloads that both shells parse the same way (`true`, `sudo -i`, `sudo -S true`).
  - **Possible fix.** Keep `sh`/`dash`/`target-shell` text opaque, or treat Bash-only syntax in it (`$'…'`, `[[`, brace expansion, `<(…)`, …) as opaque. Then add this case to `test_gate_text.py` and the vectors.
  - **Caveat.** I could not run bashwalker. The ANSI-C reading is how bash itself and tree-sitter-bash handle `$'…'`, and `rules.py` already treats `ansi-c` parts as literal in `conservative`.

- NEEDS-HUMAN [human] — **The "stock shell" assumption is not visible to the gate.** The spec text added in `docs/design/specs/policy-gate/v1.md` (patch hunk at `@@ -145`) says the `target-shell` rows hold "under the target's stock shell assumptions". The only thing that turns this off is a `SHELL` assignment inside the classified text (`src/nl_shell/gate/__init__.py:214-216`).
  - `script`, `unshare` and `chroot /` run the user's inherited `$SHELL`. `sg` and `newgrp` run the login shell from passwd.
  - For a user whose login shell is fish or zsh, the gate reads `script <<'EOF' … EOF` as Bash while a different grammar executes it. Example: for fish, `echo 'x\' "'; sudo -i; #"` is a single `echo` to Bash, but fish runs `sudo -i`.
  - Whether "stock shell" is an acceptable trust assumption, or whether these rows need the real shell checked at runtime, is a scope decision.

- **Budget (`parse.py` `WorkBudget` / `shell_layer`).** I tried to refute this and could not:
  - Outer and nested walks charge the same `WorkBudget`.
  - The `remaining == 0` check and `max_work=budget.remaining` mean a nested walk cannot go past the remaining allowance.
  - `test_sibling_walks_share_the_outer_allowance[453]` shows the outer walk is charged.

- **Precedence and feed handling.** I tried to refute this and could not:
  - `-c` takes precedence over stdin (`rules.py` `_TEXT_EFFECTS` early return).
  - Only a quoted here-doc or a here-string counts as literal stdin (`_stdin`).
  - `chroot /other` and unreviewed paths such as `/tmp/bash` stay opaque.
  - Wrapping text with an inherited feed turns a terminal stdin into `feed`, so `bash -c 'bash' <<<'sudo -i'` still gets the conservative verdict (`destructive`) rather than a weaker one.

- **The reviewer's verdict.** `check-gates.json` reports an overall `pass` based on C4 and T3. Both are sound for the inputs they cover. The gap is that "Known executable Bash text receives the same pipeline" (brief, Invariant) was extended to code that is not Bash (dash, the target shell), and no gate tests that.

<!-- pdca:leaf-complete -->
