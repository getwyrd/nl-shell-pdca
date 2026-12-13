## Summary
**User impact:** The safety check that runs before a command executes treated every
command the same way. `rm -r build` was shown as an ordinary change rather than a
destructive one, `sudo true` was not shown as asking for administrator rights, and
`sudo -S true` (which feeds a password through stdin and is meant to be refused) was
accepted. The confirmation a user sees, and the refusal of unsafe model proposals, did
not match what the command would actually do.

This PR makes the gate classify commands from reviewed, per-OS policy data, so these
three inputs come out as destructive, privileged, and privileged-and-rejected
respectively.

Reported in [#204](https://github.com/getwyrd/nl-shell/issues/204).

## What to look at
Start with the new policy file `targets/ubuntu-26.04/commands.toml` (what each command
and option means) and `src/nl_shell/gate/rules.py` (the code that applies it). The
policy is chosen by the existing `--target` / config / detection selection and passed
down as `target_id`.

To try it, run the new tests: `pytest tests/test_gate_commands.py`. The first test,
`test_public_stub_verdicts`, passes the three inputs above through the real CLI and
REPL path without executing anything. On `main` all three come back "mutating, not
allowlisted".

## Root cause
The command layer was a stub returning `mutating` / "not allowlisted" for every command
(`src/nl_shell/gate/rules.py:26-28` on `main`, called from
`src/nl_shell/gate/__init__.py:199-203`), so nothing could be raised to destructive or
privileged or be rejected at that layer.

## Fix
- `src/nl_shell/gate/rules.py`: validates and applies the selected target's
  `commands.toml` to the words, assignments, redirects and stdin facts the pinned
  walker publishes. It covers argv wrappers, subcommands, `find`/`xargs`, interpreters
  and shells, and the builtin floors. Unknown commands start at `mutating`, and a
  whole argument that names an elevating or destructive tool can still raise the
  result. Elevation behind an unknown or unreadable wrapper rejects a proposal. The
  forbidden sudo stdin, prompt and askpass options and feeds are rejected. Missing,
  malformed or escaping policy, an exhausted work budget or an internal error is
  "could not class" (`privileged`, rejected).
- `src/nl_shell/gate/__init__.py:138-206`: `classify()` gains a keyword-only
  `target_id` and composes the command verdict with the shell-layer rules. The
  system-directory set comes from the policy, so the direct-command-word check and the
  argument check agree.
- `src/nl_shell/cli.py:99-113`, `src/nl_shell/repl.py:152-196,264-268` and
  `src/nl_shell/confirm.py:66-85`: the CLI's selected target reaches both REPL startup
  paths, the assessment and the standalone confirmation. The injected classifier
  protocol and the confirmation callback signature are unchanged.
- `targets/ubuntu-26.04/`: `commands.toml`, `inventory.toml` (privileged, shell and
  interpreter executables on the reference host) and new `gate-vectors.toml` rows.
  `scripts/harvest_inventory.py` regenerates the inventory from stock Ubuntu packages
  only.
- `docs/design/specs/policy-gate/v1.md` (new §4.1, §5 feed rule, vector row 10) and
  `.oss-scanner/threat_model.md:231-241` replace the "command layer is a stub" text and
  state what is still open: executable-text interpretation (#205), protected names and
  stored code (#206), live-session resolution (§7) and sensitive paths (§8). Git
  `-c`/`--config-env`, tar's command options and SSH `-o`/`-F` stay at the `mutating`
  floor, and typed `git log | $PAGER` is `privileged` but not rejected (the pinned
  walker reports its stdin as `unknown`).
- Existing tests that classify commands now select the shipped target (for example
  `tests/test_policy_gate.py`, `tests/test_repl.py`, `tests/test_targets.py`) with
  their original assertions kept.

Out of scope and unchanged: parsing, interpretation of code text, allowlist
activation and confirmation UI.

## Verification
- **Claim:** `rm -r build` is `destructive` (recursive removal), `sudo true` is
  `privileged` (requests elevation), and `sudo -S true` is `privileged` and rejected
  (forbidden sudo stdin option), for typed input and proposals.
  **Checked:** `src/nl_shell/gate/rules.py` (option effects and the forbidden-option
  handling) and `targets/ubuntu-26.04/commands.toml:1150-1163`.
  **Test:** `tests/test_gate_commands.py:45-51` (`test_public_stub_verdicts`) goes
  through the real CLI/REPL path. With the production change reverted it fails at
  `tests/test_gate_commands.py:47` for all four cases, each returning
  `('mutating', False)`. With the change it passes.
- **Claim:** Each command-owned §4 item, wrapper family and §5 rule gets the stated
  class and rejection, with permitted controls so a blanket raise cannot pass.
  **Checked:** `docs/design/specs/policy-gate/v1.md:112-125` and the new §4.1.
  **Test:** `tests/test_gate_commands.py`, expectations kept independent of
  `commands.toml`. The whole file ran at 606 passed with no skips apart from the
  live-help test below.
- **Claim:** Missing, malformed, escaping or unselected policy is "could not class",
  and policy comes only from the validated target ID, not from the working directory
  or environment.
  **Checked:** `src/nl_shell/gate/rules.py:641-653` and
  `src/nl_shell/targets.py:27-28,145-169`.
  **Test:** the omitted-ID, missing, malformed, escaping and conflicting
  `NL_SHELL_COMMANDS` / `NL_SHELL_TARGETS` / `XDG_CONFIG_HOME` cases in
  `tests/test_gate_commands.py`.
- **Claim:** A path argument behind an unknown wrapper counts as a system command only
  when its directory is a reviewed one, including `/usr/lib/cargo/bin` and the
  merged-`/usr` `/lib/...` spellings.
  **Checked:** `src/nl_shell/gate/rules.py:505-511`,
  `targets/ubuntu-26.04/commands.toml:1126-1148`, `docs/design/specs/policy-gate/v1.md`
  §4.1.
  **Test:** `test_inventory_path_arguments` and `test_direct_command_path_reason`. 19
  of 45 selected cases failed before the change and all pass after. Removing only the
  new directory entries makes 17 fail, and `/home/user/sudo` stays `mutating`.
- **Claim:** The shipped option and arity tables match each tool's real help output.
  **Checked:** `tests/gate_usage.py` and `tests/test_gate_commands.py:741-820` run
  fixed trusted executables in non-executing help modes and compare option sets in
  both directions, with each recorded exception carrying a source and rationale.
  **Test:** `test_reference_live_usage` only applies on the Ubuntu 26.04.1 reference
  host with both `sudo` and `sudo-rs` installed. Portable failure-detection tests
  always run. In the sandbox this was developed in, setuid and audit access were
  suppressed, so nine installed tools (`sudo`, `sudo-rs`, `sudo.ws`, `sudoedit`,
  `sudoedit-rs`, `chage`, `gpasswd`, `mount.cifs`, `mount.smb3`) could not return
  help and the live test failed there. Please run
  `pytest tests/test_gate_commands.py -k live_usage` on the reference host. The
  socket-based transport tests also need a normal test environment.

Fixes #204
