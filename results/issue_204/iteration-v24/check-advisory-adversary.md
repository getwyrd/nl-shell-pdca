# Adversarial review — issue 204, round 24 (system_dirs / inventory alignment)

I re-ran the patched classifier at `$PDCA_TARGET` (`gate.classify(..., target_id="ubuntu-26.04")`, using the instance venv's bashwalker) to check the round-23 fix, then read the frozen gate logs.

## Evidence (could not refute)

- `gate-logs/C4-verify.log`: the green leg shows 1419 passed with no skips, so `test_reference_live_usage` ran. The red leg fails the four named `test_public_stub_verdicts` cases on the verdict assertion (`('mutating', False) == ('privileged', False)` at `tests/test_gate_commands.py:47`), not on some other case. The new `/usr/lib/cargo/bin` cases also fail in the red leg. The red leg reverts *all* production code, so it does not isolate the `system_dirs` change. But the cases at `tests/test_gate_commands.py:160-177` assert `privileged`/`destructive`, which the old four-directory set would have returned as `mutating`. So they discriminate. I re-ran them live: `chrt 1 /usr/lib/cargo/bin/sudo -S true` gives privileged, rejected; `chrt 1 /usr/lib/cargo/bin/coreutils/rm -r /` gives destructive. Both match the claim.
- T3 log: 2099 passed, 1 skipped. The skip is outside the C4 bundle (the bundle itself has no skips), so this is not a refutation.

## Refutations

- NEEDS-HUMAN [impl] — **The merged-/usr `/lib` alias still bypasses the round-23 HIGH item.** `targets/ubuntu-26.04/commands.toml:7-21` lists `/bin` and `/sbin`, the usrmerge aliases of `/usr/bin` and `/usr/sbin`. It does not list the matching `/lib` aliases of the new `/usr/lib/...` entries. `src/nl_shell/gate/rules.py:305-308` normalizes lexically and requires an exact parent match. On the reference topology `/lib -> usr/lib`: on this Ubuntu 26.04.1 host, `/lib/cargo/bin/sudo` and `/lib/cargo/bin/su` are setuid (`-rwsr-xr-x`) sudo-rs. Patched-classifier results, proposal and typed alike:
  - `chrt 1 /lib/cargo/bin/sudo -S true`: **mutating, not rejected**, "not allowlisted". It should be privileged and rejected, the same as the `/usr/lib/cargo/bin/sudo` spelling.
  - `echo pw | chrt 1 /lib/cargo/bin/sudo true`, `foo /lib/cargo/bin/sudo -A true` and `chrt 1 /bin/../lib/cargo/bin/sudo -S true` (normpath turns the last one into `/lib/cargo/bin/sudo`): all **mutating, not rejected**.
  - `setsid /lib/cargo/bin/sudo -s` and `chrt 1 /lib/cargo/bin/su`: **mutating**, where they should be privileged and rejected.
  - `chrt 1 /lib/cargo/bin/coreutils/rm -r /`: **mutating**, where it should be at least destructive.

  This is the same bug the round-23 item describes: the classifier's system-directory set misses a spelling that runs the inventoried setuid binary. Only the alias changed. Known wrappers such as `env` and `nice` are not affected, because they use basename lookup. Fix: add the `/lib/...` aliases of each `/usr/lib/...` entry in `system_dirs` to the policy, or record them in `scripts/harvest_inventory.py` (`SYSTEM`, `:10`) so the equality test still holds. Add these as attacker cases next to `tests/test_gate_commands.py:170`.
- NEEDS-HUMAN [impl] — **The `system_dirs` test is circular, not independent.** `tests/test_gate_commands.py:491-495` asserts that `policy["system_dirs"]` equals the parents of the paths in the checked-in `inventory.toml`. The test derives its expectation from the data under test. That is why it cannot catch the `/lib` gap above, and why it accepts host-specific entries such as `/usr/lib/claude-desktop` (`commands.toml:13`, which comes from one developer host's `claude-desktop` package at `inventory.toml:1764-1769`). The brief (Binding evidence §3) asks for coverage "independently of the checked-in table". Add an independently stated required set, including the merged-/usr aliases, alongside the derived-equality check.
- **Low: a second directory constant can still drift (not a bypass).** `src/nl_shell/gate/__init__.py:72` (`_SYSTEM_DIRS`, still four directories) is used at `:262-271` for command words. As a result, typed or proposed `/usr/lib/cargo/bin/sudo -S true` gets the reason "command word is a path outside the system directories". The verdict is still correct because the command layer looks rows up by basename, and `/usr/lib/cargo/bin/ls` lands at mutating, which is over-cautious rather than under. The round-23 sign-off asked for "one shared constant, so the two cannot drift"; this constant is still a separate copy. The diff does not touch this line, and spec `docs/design/specs/policy-gate/v1.md:47` still defines the four-directory set for this layer. Mentioned here for the human; not filed as a defect.

## What I tried that held

- Non-system control: `chrt 1 /home/user/sudo -S true` gives mutating, matching `tests/test_gate_commands.py:173`.
- Dot-segment normalization: `/usr/lib/cargo/bin/./coreutils/../su` gives privileged.
- Direct command word `/lib/cargo/bin/sudo -S true` gives privileged and rejected (basename lookup).
- Known argv wrappers in front of `/lib/...`: `env` and `nice` both raise correctly.
<!-- pdca:leaf-complete -->
