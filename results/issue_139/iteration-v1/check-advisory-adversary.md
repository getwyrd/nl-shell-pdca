# Adversarial review — issue 139 / ubuntu-read-only-allowlist

Evidence re-run: `tests/test_target_allowlist.py` passes on the patched target (1 passed). The C4 log
(`gate-logs/C4-verify.log`) shows it fails before the fix only because the file is missing
(`ALLOWLIST.is_file()`). The brief asked for exactly that RED, so the red→green proof holds. But it
only proves that the file matches a literal copy of itself (`assert entries == EXPECTED`). It says
nothing about whether the data is fit for the spec it serves. The findings below come from that gap.

- NEEDS-HUMAN [human] — **The data cannot pass policy-gate/v1's own normative conformance vectors.**
  `docs/design/specs/policy-gate/v1.md:248` says each target MUST have its own vectors, run by #12.
  The vectors expect these results:
  - row 1 `ls -la` ⇒ read-only (`v1.md:256`);
  - row 28 `systemctl status ssh` ⇒ read-only (`v1.md:283`);
  - row 41 `grep -r token ~/src` ⇒ read-only (`v1.md:297`);
  - row 52 `ls /dev` ⇒ read-only (`v1.md:308`).

  With this data each of these is `mutating`:
  - `-l` is deliberately absent at `targets/ubuntu-26.04/allowlist.toml:37` (the NSS rationale);
  - `systemctl` is omitted (`allowlist.toml:319`);
  - `-r` is not among the grep flags (`allowlist.toml:160`–163).

  Each narrowing may be defensible under §6.3, but together they make the v1 Conformance table
  unsatisfiable. #12/#198 will inherit a contradiction between the spec's vectors and the reviewed
  data. A human must decide which yields: change the vectors (a spec/versioning decision) or the data.
  The brief and check-gates never mention the Conformance table, and the fixture never cross-checks
  it, so the reviewer could not have caught this.
- NEEDS-HUMAN [impl] — **Under the Ubuntu default aliases, no `ls` or `grep` invocation can ever be read-only.**
  Ubuntu's default `~/.bashrc` sets `alias ls='ls --color=auto'` and `alias grep='grep --color=auto'`.
  §7.1 expands aliases before classing (`v1.md` §7.1), and ADR-0013 says the expansion exists for
  exactly this case (`docs/design/adr/0013-policy-gate-v2.md:65`–66: "without expansion, `ls` would
  always ask").

  Neither `[ls]` (`allowlist.toml:36`–37) nor `[grep]` (`allowlist.toml:160`–163) lists `--color`. So
  a bare `ls`, `ls /dev` or `grep foo f` in the snapshot session classes as `mutating`
  ("option not listed"). The data silently cancels the ADR's stated reason for alias expansion.

  Concrete failing case: the default session plus `ls` ⇒ mutating. Fix: admit `--color` for ls and
  grep (it only changes display), and pin it in the fixture. The fixture should also include the
  default-alias expansions.
- NEEDS-HUMAN [impl] — **`stdin = true` is wrong for commands whose operands are not files, which re-opens the keyboard-sink vector.**
  §6.2 defines `stdin = true` as reading standard input "when given no file operand" (`v1.md:151`).
  Three entries break that assumption:
  - `tr` has no file operands at all (`allowlist.toml:183`–186, `max_operands = 2`, and its own
    comment says "only up to two sets");
  - grep's first operand is the pattern (`allowlist.toml:160`);
  - `cmp` with a single operand reads stdin as its second input (`allowlist.toml:146`–149).

  A consumer that follows §6.2 literally sees `tr a a` or `grep x` as having file operands, so it
  will not apply the terminal-read rule. Concrete failing case:
  `echo -n '[sudo] password for x: '; tr a a`. Both words are allowlisted with in-range operand
  counts, and `tr` reads the terminal. That is the row-20 keyboard sink (`v1.md:275`), which must be
  `mutating`.

  §8.1 would also `realpath` tr's SET operands as if they were paths. By the brief's own rule ("omit
  any form whose … operand … is not representable"), omit `tr`. For grep and cmp, record next to the
  data that the consumer must treat the non-file operand specially. The fixture should pin that
  decision.
- NEEDS-HUMAN [human] — **`history` is admitted without labelling its output as secret.**
  `[history]` (`allowlist.toml:314`–315) makes `history` / `history N` read-only. It echoes earlier
  typed lines such as `export GITHUB_TOKEN=…`, but `env_dumpers` (`targets/ubuntu-26.04/sensitive.toml:15`)
  covers only env/printenv/set/declare/export. So that output would not be labelled `secret`
  (§8.4), unlike `printenv` (row 43).

  `sensitive.toml` is outside the brief's scope. The human must decide whether to add `history` to
  `env_dumpers` in this change, defer `history`, or accept the gap.
- Attempted to refute and could not:
  - The forbidden-shape pins hold: `xxd -r`, `file -C/-z/-p`, `date -s`, `hostname -F/-b`,
    `history -a/-w/-c/-d`, `ss -K/-D`, `sort -T`, `--pre`, `diff -l/--to-file`, `tree -o`.
  - Commands with output files are capped at `max_operands = 1` (`uniq`, `xxd`, and others).
  - `env`/`printenv`/`date`/`hostname` are limited to `max_operands = 0`.
  - The field schema is restricted to §6.2 keys.
  - The classifier floors are untouched (`src/nl_shell/gate/rules.py:27`–28, `src/nl_shell/gate/live.py:15`–19).
  - T3 is green in `gate-logs/T3-suite.log`: 1411 passed.

  Nothing becomes executable or read-only on the shipping base, so the patch carries no live risk
  today. The risks above all land when #12/#198 consume the data.

<!-- pdca:leaf-complete -->
