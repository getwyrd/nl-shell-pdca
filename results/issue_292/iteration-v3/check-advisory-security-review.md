# Advisory security review — gate-classify-literal-bash-stdin (#284 / #292)

**Attacker-reachable inputs this diff touches:** the command text of a model proposal (threat model "Where untrusted input enters" item 5), plus typed input that may echo untrusted text. Specifically, this means the here-string and here-doc body fed to the clean Bash launcher, the outer redirect list, and the launcher argv. All of these now reach `rules._literal_stdin_script` (`src/nl_shell/gate/rules.py:298-313`), `rules.classify` (`:725-731`), `_Assessment.assess_literal_bash` (`:584-601`) and `_preserves_script_stdin` / `_leaves_script_stdin_alone` (`src/nl_shell/gate/__init__.py:199-200`, `:248-282`).

Rubric: `.oss-scanner/threat_model.md`. Its "What must hold" bullet on the gate (lines 206-254) is the property at stake. The relevant severities are "High: a privileged or destructive step is classed lower" and "Medium: a destructive command is classed as merely mutating". `AGENTS.md` has no reviewer protocol beyond change discipline.

## Findings

No new finding from this diff that I could confirm.

I probed the patched tree with the pinned `bashwalker==0.2.1` venv, for both origins. Commands were passed to `gate.classify(..., target_id="ubuntu-26.04")`; the scripts are in this sandbox under `probe/`. These are the cases I checked:

- **Redirect order and aliasing.** These keep the floor (`destructive` with `runs code the gate cannot read`, or a hard rejection):
  - `L <<< 'true' 0<&-`, `<&0`, `2>&1`, `1>&0`;
  - `L 2<<< 'x' <<< 'true'`, `L <<< 'true' 2<<< 'x'`, `L 1<<< 'x' <<< 'true'` (the walker marks these untrusted and rejects them);
  - `L <<"$x"…`, `L <<''…` and `exec 0</dev/null; L <<< 'true'`.
- **Feeds that are correctly accepted.** `L 0<<< 'true'`, `cat | L <<< 'true'` and `L <<< 'true' &` all give `mutating`. In each case the here-string really is Bash's fd 0.
- **Argv variants.** `--norc --norc`, `-`, `-s`, and a prefix assignment (`x=1 L …`) all keep the floor. An outer `| sudo cat` keeps `forbidden stdin feed` with the rejection.
- **Escaping the script allowlist through parse/text mismatch.** All of these keep the floor:
  - keywords such as `case` and `while`, and comments;
  - `$'…'`, tab separators, `\r` (also flagged as a hidden character), quoted values with spaces and a `#!` line;
  - `export x`, `export A=~`, `export -f`, `export x[0]=y`, `env -i -i true`, and `env` after any other statement.
  - The exact-source split in `_preserves_script_stdin` (`__init__.py:254-262`) rejects any `;`, newline, space or tab that the walker reads differently from the raw split. This is conservative in every case I found.
- **Variables that bash reacts to when assigned.** `BASH_ENV`, `POSIXLY_CORRECT` and `BASH_XTRACEFD` are all flagged by the walker and keep the floor. Protected `SUDO_PROMPT` and `SUDO_ASKPASS` stay rejected. `PATH=/tmp` together with `env` is refused by the standalone guard, and the test pins this.
- **Shared bounds.** These hold for the mixed `-c`/stdin pairs, which give decision C. The `test_allowance_is_shared_by_command_string_and_stdin` test pins this.
- **The patch's own tests.** They cover the attacker-reachable cases, not only the friendly path. They include the outer `sudo` feed rejection, the descriptor rejection with `0<&3`, unsupported delimiters, stream consumers (`read`, `sudo -S`, `trap`), and the guards raised in iterations 1 and 2.

Small coverage note, not a finding: no test isolates the `descriptor not in (None, "0")` check (`rules.py:303-304`). It is redundant today, because the walker already marks `N<<<` and `N<<` on non-zero descriptors as untrusted, and the redirect-kind and `feed == stdin` checks also cover it.

- NEEDS-HUMAN [human] — Unconfirmed, and it predates this diff: the same reach already exists at root and through #291's `-c` path. The location is `src/nl_shell/gate/__init__.py:272-273` (`export NAME=value` accepted as stream-preserving) together with the walker.
  - **Input:** a proposal whose script first runs `export LC_ALL=<legacy multibyte locale>` (or `LC_CTYPE`) and then, on a later line, `export A=<CJK char>\>~/.bashrc`.
  - **Gate verdict:** `session-altering` with no unreadable-code reason. I confirmed this verdict for `L <<< 'export LC_CTYPE=zh_TW.BIG5\nexport A=b'`, and `export A=a\|b` is also treated as a literal word.
  - **Suspected bash behaviour:** after it applies the locale, bash lexes later input in that locale. In BIG5, GBK or SJIS, `\` (0x5C) can be the trail byte of a multibyte character. The escaped `\>` (or `\|`, `\&`) would then become a real redirect or operator, for example truncating `~/.bashrc`. That would be a destructive step classed lower ("High"/"Medium" on the threat-model scale).
  - **Why unconfirmed:** this host has no BIG5, GBK or SJIS locale, and Ubuntu does not generate one by default. Without such a locale the issue cannot occur.
  - **Decision needed:** a human should decide whether the walker or gate must treat `LC_ALL`, `LC_CTYPE` and `LANG` assignments as "changes how bash reads the line", the same way it already treats `POSIXLY_CORRECT`. That would be a dependency/scope decision, tracked separately and not this bundle's rebuild.

<!-- pdca:leaf-complete -->
