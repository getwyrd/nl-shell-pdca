# Advisory security review — issue 204 (gate command-table engine)

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5) and typed or raw `\cmd` input that has been steered by untrusted text (items 1–2). Both reach the new command layer through `gate.classify` (`src/nl_shell/gate/__init__.py:200-203` → `src/nl_shell/gate/rules.py`). The policy file `targets/<id>/commands.toml` is trusted data under the threat model (shipped target folder), not an attacker input.

## Findings

- NEEDS-HUMAN [human] — **High** ("a privileged or destructive step is classed lower"; also §5 "the gate rejects `sudo -S`"). `src/nl_shell/gate/rules.py:699-703` (in `apply`) and `:540-544` (in `opaque`), with the `watch` row at `targets/ubuntu-26.04/commands.toml:642` and the `screen`/`tmux` row at `:1329-1334` (`opaque_after = true`).
  - **Input and who controls it:** the model's proposal, or typed text it steered, containing a known text-runner row followed by separate argv words.
  - **What goes wrong:** for text-runner rows, the engine returns before the conservative whole-argument elevation scan. That scan is applied to **unknown** commands. Knowing that a command is a runner therefore produces a *lower* verdict than not knowing it. Results with the patched tree and the shipped target, run through the reference venv:
    - `foo sudo -S true` (proposal) → `privileged`, rejected ("argument requests elevation", "forbidden sudo stdin option").
    - `watch sudo -S true`, `watch -- sudo -S true`, `screen sudo -S true` and `tmux new-session sudo -S true` → `destructive`, **not rejected**, for both proposal and typed input.
    - `watch -x sudo -S true` → `privileged`, rejected.
    - `watch -n1 sudo rm -rf /` (proposal) → `destructive`, not rejected.
  - **Why it matters:** a tainted proposal behind `watch` escapes the privileged class, so clean-room re-derivation is skipped and the §5 `-S` rejection is skipped. This contradicts spec §4 (`docs/design/specs/policy-gate/v1.md:123`: "Wrappers MUST be classed by their inner command: … `watch`") and the threat model's "Wrappers … don't hide a privileged step" (`.oss-scanner/threat_model.md:129`).
  - **Why `[human]`:** the brief deliberately says "Never treat a known text position as argv", and #205 defers payload interpretation. `tests/test_gate_commands.py:386` pins the quoted `watch 'sudo -S true'` at `destructive`, not rejected. However, the unquoted multi-word form is not a quoted payload. Applying the existing whole-word *raise* (not a parse) to text-runner argv would restore monotonicity. A human must decide whether that belongs in #204 or #205. If it is deferred, the threat model's #205 sentence should name this case explicitly.
  - **Reproducer:** `gate.classify("watch sudo -S true", origin="proposal", target_id="ubuntu-26.04")` should be `privileged`, `rejected=True`.

- NEEDS-HUMAN [impl] — **Medium** ("a destructive command is classed as merely mutating"). `targets/ubuntu-26.04/commands.toml:839` lists `mkfs*` but not `mke2fs`.
  - **Input:** a proposal or typed command.
  - **What goes wrong:** on the reference host `/sbin/mkfs.ext4 -> mke2fs` (same binary). Yet `mkfs.ext4 /dev/sda` → `destructive`, while `mke2fs /dev/sda` → `mutating`, "not allowlisted". The same happens for `mkswap /dev/sda`.
  - **Brief requirement:** the brief asks for realpath alias equivalence and all enumerated filesystem-tool families, so the inventory-derived aliases of `mkfs.*` should share the row.
  - **Test to add:** `mke2fs /dev/sda` → `destructive`.

- NEEDS-HUMAN [impl] — **Medium** (same rating). `targets/ubuntu-26.04/commands.toml:948-960` (`git push` scope).
  - **Input:** a proposal or typed command.
  - **What goes wrong:** spec §4 names `git push --force`. The equivalent forced update via a `+` refspec, `git push origin +main`, → `mutating`, "not allowlisted", as do `git push --mirror` and `git push --delete origin main`.
  - **Note:** `--force-with-lease` being a control is an intentional choice (`tests/test_gate_commands.py:128`), but a `+`-prefixed refspec is an unconditional force.
  - **Test to add:** `git push origin +main` → `destructive`, "destructive Git".

- NEEDS-HUMAN [impl] — **Medium/Low** (same rating, partly within the brief's "opaque text to an unknown command" rule).
  - **Input:** a proposal or typed command.
  - **What goes wrong:** `script` (util-linux `bsdutils`, Essential on Ubuntu) runs `-c` text through a shell but has no row in `commands.toml` or `inventory.toml`. So `script -qc 'rm -rf ~' /dev/null` → `mutating`, while `bash -c '…'` → `destructive`, "runs code the gate cannot read".
  - **Fix:** a text-runner row for `script` (`-c`/`--command`) would match the brief's "other inventoried runners" coverage.

## Checked, no finding

- **Repro verdicts:** `rm -r build` → destructive; typed `sudo true` → privileged, not rejected; `sudo -S true` → privileged, rejected for both proposal and typed. All match the brief.
- **§5 options:** clusters (`-nS`, `-Sv`), attached values (`-px`, `--prompt=x`), abbreviations (`--std`, `--ask`, `--pro`), quoted, ANSI-C and dynamic option words, `--` handling, and `sudo-rs`. Each rejects or correctly treats the word as an operand.
- **Command-word spellings:** `/usr/bin/sudo`, `./sudo`, `~/bin/sudo`, `\sudo`, `s"ud"o`.
- **Wrappers:** `env`, `nice`, `timeout`, `nohup`, `stdbuf`, `setsid`, `chroot`, `strace`, `command`, `exec`, `builtin`, `time -p`, `xargs` and `find -exec` all propagate elevation and §5. The exceptions are the text runners above.
- **Pipe feeds:** a pipe or here-string into `sudo`, `sudo-rs`, `su`, `pkexec`, `doas` and wrapper-preserved stdin reject typed input. `xargs` (child stdin `/dev/null`) and a file redirect correctly do not.
- **Elevated shells and runners in proposals reject:** `sudo -i`, `-s`, `--login`, `sudo bash`, `su`, `run0`, `systemd-run --shell`, `machinectl shell`, and `sudo` + `watch`/`screen`/`busybox`/`python3 -c`/`find -exec sh`.
- **`SUDO_PROMPT`/`SUDO_ASKPASS` writes:** prefix assignments, `env`, `export`, `declare`, `readonly`, `local`, `typeset` and `sudo VAR=` reject.
  - `printf -v SUDO_PROMPT`, `read SUDO_PROMPT` and `unset SUDO_PROMPT` stay unrejected. These are protected-name analysis, which is explicitly deferred to #206 and recorded in the threat model, so they are not raised here.
- **§4 destructive families:** `rm` recursion and glob forms (including `--rec`, `rm $X`, `rm x -r`, and the `rm -- -r` control), `dd`, `mkfs*`, `wipefs`, `shred`, `truncate`, `fdisk`/`sfdisk`/`parted`/`gdisk`, `chmod`/`chown`/`chgrp -R`, `find -delete`/`-exec`/`-ok*`, `git clean` and `git reset --hard`/`--har` (including behind `-C`, `-c`, `--git-dir`), all eight `systemctl` verbs, and `kill -9`/`-KILL`/`-s 9` `-1`. Each is at least `destructive`.
- **Floors:** the engine starts every invocation at `mutating` (`rules.py:448`) and `mark` only raises, so nothing is downgraded to read-only. The allowlist remains inactive.
- **Trust boundary:** `rules.load` (`rules.py:183-202`) reads only `targets.TARGETS_ROOT/<plain id>/commands.toml`. It checks that the resolved folder equals `root/id` with no symlink escape, enforces a 256 KiB cap and strict schema validation, and fails closed to decision C on `None`, an invalid ID, or a missing or malformed policy. The CLI's injectable `targets_root` does not reach the gate. The standalone `confirm.confirm` default with no `target_id` fails closed (`confirm.py:82-85`). Both REPL paths are wired (`cli.py:103,113`; `repl.py:267-269`).
- **Resource use:** a per-invocation work budget of 2048 plus a nesting depth limit of 32 turn into decision C, inside the existing 8 KiB input cap.
- **Gate failures:** T3's 54 failures (`test_charsafety`, `test_input_modes`) are unmigrated callers now getting "Command rejected" from decision C. That direction fails closed, not open.
- **Live audit:** C4's single failure (`test_reference_live_usage`, `--preserve-env` arity) only makes `sudo -E …` over-reject. Its subprocess runs fixed paths with `--help`, a controlled environment, closed stdin and a timeout (`tests/gate_usage.py:327-329`).

<!-- pdca:leaf-complete -->
