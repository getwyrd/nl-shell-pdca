# Security review (advisory): issue 139 / ubuntu-read-only-allowlist

**Attacker-reachable inputs this diff touches: none.** No runtime code reads the new `targets/ubuntu-26.04/allowlist.toml`. The command layer still returns `mutating` / "not allowlisted" for every invocation (`src/nl_shell/gate/rules.py:25-27`). §7 still downgrades any `read-only` verdict to `mutating` (`src/nl_shell/gate/live.py:15-18`). `src/nl_shell/targets.py:1-6` reads only `target.toml`, and nothing under `src/` opens `allowlist.toml`. The patch adds three things: a data file, a host-only pytest fixture that parses it with `tomllib`, and a future-tense entry in the threat model's Trusted list. A model proposal, file name, command output or session state (threat model items 1–5) cannot change any classification on this base. Rated against the threat model's scale, the patch has **no finding**.

## What I checked

- **The floor is unchanged.** `git status` on the target shows only the threat model, the new TOML and the new test as changed. `rules.py` and `live.py` are untouched. In gate-logs/C4-verify.log the test is red before the fix and green after, and it touches no gate code.
- **Round-1 carry-forward items are fixed in the data:**
  - `stat`, `id`, `whoami`, `groups` and `ps` are left out because of NSS / `PS_FORMAT` (`targets/ubuntu-26.04/allowlist.toml:215-216` in the omissions comment). They are pinned in the test's `OMITTED` set (`tests/test_target_allowlist.py:94-101`).
  - `ls` admits no long-format modes. `--color` is now an `options` entry, so the `ls --color=auto` / `grep --color=auto` default aliases still match after §7.1 expansion (`allowlist.toml:29-31`, `:106-110`).
  - Commands whose positional operands are not files (`tr`, `jq`, `printf`, `od`, `cmp`, `diff`, `sort`) are left out. `grep` is limited to `-e/--regexp` with `max_operands = 0`, so a positional pattern cannot be mistaken for a file operand and hide a terminal read from §2 (`allowlist.toml:98-110`).
- **Each admitted entry against §6.3 (network, exec, write, state change).** I found no flag that takes an indirect path list or a program, or that writes a file:
  - `file` excludes `-C`/`-f`/`-m`/`-s`/`-z`.
  - `xxd` has no `-r`, and its second operand is blocked by `max_operands = 1`.
  - `uniq`, `cut`, `base64` and `column` have `max_operands = 1`.
  - `wc` has no `--files0-from`, and `du` has none either.
  - `env`, `printenv`, `hostname` and `date` take no operands and have no `-S`/`-s`/`-F`/`-b`.
  - `history` has no flags.
  - `pwd` and `dirs` take no operands and `dirs` has no `-c`.
  - The test pins these negatives with literal values, not values taken from the TOML under test (`tests/test_target_allowlist.py:104-124`).
- **The test covers the attacker-relevant case as far as this slice can.** No consumer exists, so there is no attacker path to test. The literal `EXPECTED` equality plus `OMITTED`/`FORBIDDEN_OPTIONS` fails on any widening of the data, and that is the right guard for a data-only change.
- **Threat-model edit** (`.oss-scanner/threat_model.md:110-119`). It narrows trust rather than widening it. Today's user-owned `TARGETS_ROOT` (`src/nl_shell/targets.py:28`, the repo checkout) is explicitly not an authorization source, and the entry fails closed ("no command is eligible") when the boundary cannot be verified. This matches the brief's Design §3. The future-tense wording in a file that "should describe what the code does today" (line 7) is a framing point for the human, not a security defect. The brief asks for exactly this record.

## Latent notes for #12/#198 (unrated, no consumer yet; not this diff's debt)

These are not findings and need no action here. They are things the future consumer must still enforce, and the file's header comment already assigns them to it (`allowlist.toml:1-18`):

- `env`/`printenv` output must be labelled secret by the consumer (threat model "Credentials stay on screen", ADR-0025). The data cannot express that.
- `tail -f` (`allowlist.toml:78-81`) and `grep -e …` with no pipe would read forever or read the terminal. Only the §2 stdin/file-type guard and the turn timeout bound them. §6.4 lists `tail -f` explicitly, so the data follows the spec.
- `echo -e` and `base64 -d` can emit raw escape bytes. Their safety depends on the output rendering filter, and the threat model's Known gaps already says that filter is missing on the §6 mirror (#102).
- `file` honours the `MAGIC` environment variable (an alternate magic database), and §7.5 does not bound it. The effect is limited to misreported output. It cannot execute anything, write, or reach the network, so it does not breach §6.3. It belongs to the same "reviewed execution environment" prerequisite that the header already records for `LESS`/`LD_AUDIT`.

No NEEDS-HUMAN items: I looked and found nothing that an attacker can reach through this diff.

<!-- pdca:leaf-complete -->
