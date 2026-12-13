# Adversarial review — issue 204 / gate-command-table-engine (iteration 25)

Scope: the round-24 carry-forward (the merged-`/usr` `/lib` alias, a non-circular `system_dirs` test, removing host-specific data, the threat-model sentence, the direct-path reason), plus another check of the C4 evidence. I ran the classifier on the patched `$PDCA_TARGET` source, using an existing venv's interpreter only as the toolchain. This host reports `Ubuntu 26.04.1 LTS`.

## Evidence (C4 / T3)

- I tried to refute the red→green proof and could not. In `gate-logs/C4-verify.log:45155-45158`, all four `test_public_stub_verdicts` cases fail in the red leg on the verdict assertion itself (`('mutating', False) == ('destructive', False)` / `('privileged', True)`, log :13709-13790). They do not fail on some other case. In the green leg, 1433 passed with nothing skipped (:31), so `test_reference_live_usage` ran and passed. In the red leg it fails (:45600) on the shipped-table prerequisite. The test goes through the real CLI→REPL `_assess` seam (`tests/test_gate_commands.py:15-28`, `:45-46`). T3 shows 2113 passed and 1 skipped, which is outside the C4 bundle.
- I tried to show the new `system_dirs` test is still circular and could not. `tests/test_gate_commands.py:509-515` checks against a separately written set that includes the `/lib/...` aliases, next to the equality that is derived from the inventory (:516-525). I checked all the round-24 item-1 cases at `tests/test_gate_commands.py:171-177` myself, both typed and proposal, and they match. Odd spellings also classify correctly: `/lib/cargo/bin//sudo`, `$'/lib/cargo/bin/sudo'`, `"/lib/cargo/bin/sudo"`, `/usr/lib/cargo/bin/../../../bin/sudo`, `/lib64/../usr/bin/sudo`, `/lib/cargo/bin/sudo-rs`, `/lib/cargo/bin/sudoedit-rs`.
- I found no `claude` residue under `targets/`, `tests/fixtures/` or `scripts/`. `scripts/harvest_inventory.py:23-49` now keeps only packages from the Ubuntu archive for this release. The threat-model sentence is at `.oss-scanner/threat_model.md:237-238`. The spec §4.1 wording is at `docs/design/specs/policy-gate/v1.md:136-145`.

## Refutations

- NEEDS-HUMAN [impl] — **The same bypass class through a different system directory alias: `/usr/bin/X11` and `/bin/X11` (both `-> .`, owned by the stock `x11-common` package and present on this 26.04.1 host).** `system_command_path` (`src/nl_shell/gate/rules.py:82-88`) normalizes paths only lexically and requires the parent to match `system_dirs` exactly. `targets/ubuntu-26.04/commands.toml:7-28` does not list `/usr/bin/X11` or `/bin/X11`. Results I observed on the patched tree:
  - `chrt 1 /usr/bin/X11/sudo -S true` → `mutating`, **not rejected**, both proposal and typed. The `/usr/bin/sudo` spelling gives `privileged`, rejected, "forbidden stdin option".
  - `chrt 1 /bin/X11/sudo -S true` and `chrt 1 /usr/sbin/../bin/X11/X11/sudo -S true` → `mutating`, not rejected.

  This is the same §5 and elevation bypass that rounds 23 and 24 fixed for `/usr/lib/cargo/bin` and `/lib/...`. Round 24 asked to "close the whole class, not just one spelling", but only the merged-`/usr` prefix pair was closed. The cause is that the harvester walks `SYSTEM` with `iterdir()` and `stat()` (`scripts/harvest_inventory.py:62-70`). That silently drops directory symlinks inside a system directory, so the inventory and `system_dirs` never see them. The derived-equality test (`tests/test_gate_commands.py:521-525`) therefore can't catch it either.

  A fix is data plus harvester: record the in-system-directory directory aliases (for example, add `/usr/bin/X11` and `/bin/X11`, and have the harvester note directory symlinks under `SYSTEM` that resolve to a `system_dirs` entry). It also needs one spec §4.1 sentence and proposal/typed regression cases. The direct command word `/usr/bin/X11/sudo -S true` is still rejected through the basename row, but it carries the misleading reason "command word is a path outside the system directories" (`src/nl_shell/gate/__init__.py:256`). That is the same reason defect as round-24 item 4b.

  Known wrappers (`env`, `nice`, `xargs` followed by `/usr/bin/X11/sudo -S true`) do reject, so only the unknown-wrapper conservative path is affected. If the human decides that only merged-`/usr` aliases are in scope, this becomes a §4.1 / threat-model gap to document instead.

## Verdict

- I tried to refute the C4 red leg, the green-leg live audit, the non-circular `system_dirs` assertion, the `/lib` alias cases, path-spelling variants, and the removal of host-specific data. I could not refute those.
- One concrete gap remains: the `X11` directory-symlink alias of `/usr/bin`, which the reviewer's "whole class closed" claim does not cover.

<!-- pdca:leaf-complete -->
