# Adversarial review — issue 139 / ubuntu-read-only-allowlist

**Evidence.** I re-ran `tests/test_target_allowlist.py` on the patched target and it passes (1 passed). The frozen red in `gate-logs/C4-verify.log` fails on the `is_file()` assertion at `tests/test_target_allowlist.py:128`, which is what the brief asked for. The fixture uses literal values (`tests/test_target_allowlist.py:11`–92) and is not derived from the TOML, so it is not a tautology. The test only pins data. No production consumer exists, which the brief says. I could not refute the red→green evidence.

**Fix.** Attacks I tried that did **not** land:
- The iteration-1 carry-forward items are all handled. `stat`, `id`, `whoami`, `groups` and `ps` are omitted (`targets/ubuntu-26.04/allowlist.toml:244`–245), and `stat` is pinned in `OMITTED` (`tests/test_target_allowlist.py:98`). `tr` and `jq` are gone, and `grep` has `max_operands = 0` with `-e` only (`allowlist.toml:135`–139).
- Every forbidden-option family named in the brief is pinned (`tests/test_target_allowlist.py:104`–124).
- I found no `options` entry that takes a path value, so no path hides from §8 that way.

Findings:

- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/allowlist.toml:60` puts `--color` under `options`. §6.2 defines those as "allowed options with a value" (`docs/design/specs/policy-gate/v1.md:148`). But for `ls` (and `grep`), `--color` takes an *optional* value, which can only be attached as `--color=WHEN`. A bare `--color` never consumes the next word. I checked this here with uutils 0.10.0: `ls --color /etc/hostname /usr` lists `/usr`'s contents.
  - **Failing case:** the model proposes `ls --color ~/.ssh` (or `ls --color /etc/ssl/private`). A consumer that follows §6.2 as written takes `~/.ssh` as the value of `--color`. It then sees zero operands, so the §8 sensitive-path check never runs, and the command is classed read-only while it lists a sensitive directory. The same reading of `grep --color …` happens to fail closed, because the following word becomes a positional and `max_operands = 0` denies it. `ls` has no `max_operands`, so it fails open.
  - The test pins this shape (`tests/test_target_allowlist.py:17`).
  - **Fix:** either record next to `[ls]`/`[grep]` that `--color` is admissible only in the attached `--color=WHEN` form, and that a separate following word stays an operand (a #198 requirement), or omit `--color` and accept that the default aliases make `ls` and `grep` always ask. The comment at `allowlist.toml:54`–55 says only that "--color takes a value", which is the misleading part.
- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/allowlist.toml:62`–66 forbids `file -m/--magic-file` (pinned at `tests/test_target_allowlist.py:107`). But file 5.46 honours the `MAGIC` environment variable for the same purpose (file(1), "The environment variable MAGIC can be used to set the default magic file"). §7.5 does not bound `MAGIC` (`v1.md:199`–204). The data already applies this reasoning elsewhere: it defers `ps` over `PS_FORMAT` (`allowlist.toml:245`) and pagers over `LESS`/`SYSTEMD_LESS` (`allowlist.toml:44`, :246–247).
  - **Failing case:** after an earlier confirmed `export MAGIC=/tmp/x.mgc`, `file README.md` is the forbidden `-m` shape reached a different way.
  - **Impact is low:** a magic database cannot execute anything, so this mainly affects what is displayed. Still, name `MAGIC` in the comment's execution-environment prerequisite (`allowlist.toml:43`–45) or in the `[file]` note, so the forbidden-option list doesn't overstate what it guarantees.
- Not NEEDS-HUMAN, observation: Ubuntu's default `~/.bashrc` also defines `alias l='ls -CF'` and `la='ls -A'`. `-C` and `-F` are not admitted (`allowlist.toml:59`), so `l` always asks. The comment at :56 mentions only `ll`. This fails safe, so it is a coverage gap, not a defect.

**Verdict.** I found no unwarranted pass in `check-gates.json`. C4 and T3 are real (1411 passed), and T2 is advisory. The weakest claim is the Success criterion's "exact option/operand constraints". The fixture pins `--color` exactly, but §6.2 cannot express that constraint, as the first bullet shows.

<!-- pdca:leaf-complete -->
