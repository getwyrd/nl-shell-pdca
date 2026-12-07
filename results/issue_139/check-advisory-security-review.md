# Security review (advisory): issue 139 / ubuntu-read-only-allowlist

**Attacker-reachable inputs this diff touches:** none. Nothing reads `targets/ubuntu-26.04/allowlist.toml` at runtime yet. The command layer is a stub that returns `mutating` / "not allowlisted" for every simple command (`src/nl_shell/gate/rules.py:26`–28). §7 also lowers any `read-only` result to `mutating` (`src/nl_shell/gate/live.py:15`–19). The only module that names the file is the docstring at `src/nl_shell/targets.py:5`, and the new test reads it with `tomllib` only. The model's proposal (threat-model item 5), file names and contents (item 2) and environment (item 3) therefore cannot reach this data. No command gets a lower class on the shipping base.

## What I checked

- **Threat-model "Trusted" entry** (`.oss-scanner/threat_model.md:110`–119). The entry is marked as applying only to future consumption. It says the current checkout is not trusted ("Current checkout selection and assessment do not establish or require this trust"). It requires root ownership of the root, the selected directory and every member, including ancestors and symlinks. It requires no fallback and denial when verification fails. This adds no trust for today's code, and it is consistent with "What must hold" (`:123`–126). Approval of the trust anchor is already with the human (carry-forward item 5), so I do not raise it again.
- **Entries against the "What must hold" properties, assuming a future #198 consumer.**
  - `env` and `printenv` (`allowlist.toml:184`–190): `max_operands = 0` and no flags or options, so `env -S`, `env -i`, assignments and command operands all fall outside the entry. Their output is already labelled secret by the threat model (`:142`–144).
  - `hostname` and `date` (`:169`–179): no operands, and setter options are absent (`-F`, `-b`, `-s`, `--set`, `-f`, `-r`). These are pinned in `FORBIDDEN_OPTIONS` (`tests/test_target_allowlist.py:378`–379).
  - `wc`, `md5sum` and `sha256sum`: `--files0-from` and `--check` are absent, so these commands cannot be pointed at extra files through their input.
  - Entries removed in earlier rounds (`stat`, `file`, `ls -l`/`--color`, `history`, `tail`, `sort`, the pager commands): each is listed in `OMITTED` or `FORBIDDEN_OPTIONS`.
  - Keyboard-sink operands (`-`, `/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0`): recorded for #198 at `allowlist.toml:56`–61.
- **Test coverage.** No consumer exists, so the only attacker-relevant property this slice can check is that the data does not admit a forbidden shape. The test does this with literals kept separate from the TOML (`EXPECTED` equality at `tests/test_target_allowlist.py:429`, plus `OMITTED` and `FORBIDDEN_*`). It goes red on main (C4 log). No friendly-path-only gap applies to this slice.
- **Gates.** C4 (red before the fix, green after) and T3 (full suite) pass. T2 passes because the threat model was updated.

## Findings

- No finding is rated on the threat-model scale: no attacker-reachable input is touched.
- Informational, latent, for the human's entry-by-entry review (item 5). This is not a NEEDS-HUMAN item because the data comment already records the dependency. `allowlist.toml:143`–144 admits `echo -e`. The proposal parser rejects literal control characters (threat model `:151`–152). With `-e`, though, a command made only of printable characters can produce them. Example: `echo -e '\e]52;c;cHduZWQ=\a'` emits an OSC 52 clipboard write, and `echo -e '\e[6n'` sends a terminal query. A proposal steered by attacker text (item 5) could do this without any attacker-controlled file. Once a consumer exists, this command would be read-only and run without a confirm. Its only remaining protection would then be "Output rendering is filtered everywhere" (`:164`–166), which the known gap at `:325`–330 says is not yet applied to the §6 mirror. If live read-only eligibility were turned on before that filter is applied, this would be **High** ("output writes the clipboard"). The comment at `:141`–142 ("output still needs the rendering filter") records this dependency. When the human reviews the entries, they may prefer to remove `-e` and keep only `-n` and `-E`, so that `echo` cannot produce escape sequences the parser never saw. The same reasoning was used to defer `printf` (`:225`). I did not run a reproducer because there is no consumer to run it against.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->
