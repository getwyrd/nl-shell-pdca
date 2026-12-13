# Adversarial review — issue 204 / gate-command-table-engine

Verdict: **refuted.** T3 is still red for a reason the patch introduced, the suite is now host-dependent, and the mandatory host audit passed while missing a real §5 option. All paths are under `$PDCA_TARGET`.

Toolchain was available: I re-ran with the instance `.venv` (bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1) on the Ubuntu 26.04.1 reference host. Classifier probes called `nl_shell.gate.classify` only; no input string was executed.

## Findings

- NEEDS-HUMAN [impl] — **T3 red is a production/test mismatch the patch created, not a flake.** `src/nl_shell/cli.py:106` and `:116` pass `selection.target.id`, which was selected under the caller's `root` (`cli.py:56`). `src/nl_shell/gate/command_table.py:169-176` then loads `commands.toml` only from the global `targets.TARGETS_ROOT`. `tests/test_teacher_endpoint.py:86-94` builds a synthetic `testos-1` target under `tmp_path`, so every proposal becomes decision C and `:637` sees `Command rejected.`
  - Reproduced: `classify('df -h', origin='proposal', label='read-only', target_id='testos-1')` returns `privileged`, rejected, `('could not class', 'cannot read command table')`.
  - The patch adapted the same seam in `tests/test_backend.py` and `tests/test_turn_pipeline.py` but not this file, and C4 never selects it.
  - Carry-forward item 1 ("T3 must be green") is unmet.
  - The new plumbing test `tests/test_gate_commands.py:263-278` stubs `gate.classify`, so it cannot detect a plumbed id that does not resolve.

- NEEDS-HUMAN [impl] — **The suite is green only on the reference host; about 184 tests fail on any host that matches no shipped target.** With `target_id=None`, `command_table.py:170-171` calls `targets.select(None, root)`, which reads the host's `/etc/os-release`. Every caller that omits the id then gets `('could not class', 'internal error (NoMatchingTarget)')`. That includes `Repl(...)` built without `target_id` (`src/nl_shell/repl.py:156`, `:268`), `src/nl_shell/confirm.py:45-46`, and direct calls such as `tests/test_gate_words.py:29`.
  - Simulated by pointing `targets.select`'s default os-release at an `ID=ubuntu`, `VERSION_ID=24.04` file: the patched tree gives **184 failed, 1460 passed**; the pre-fix base under the identical simulation gives **1506 passed, 0 failed**.
  - Failures by file (from a second run over 13 gate-related files, 177 failed): `test_backend` 60, `test_charsafety` 49, `test_gate_words` 33, `test_repl` 26, `test_input_modes` 4, `test_agent_loop` 2, `test_turn_pipeline` 2, `test_teacher_endpoint` 1.
  - Upstream CI runs `python -m pytest` on `ubuntu-latest` (`.github/workflows/tests.yml:14`), so this would be red there.
  - The brief says fixture-driven tests "run everywhere" and that on other CI hosts "only the live test is inapplicable". T3 on the reference host cannot see this.

- NEEDS-HUMAN [impl] — **The mandatory audit is a false green for the sudo family: `sudo-rs -p` / `--prompt` is real, forbidden by §5, and not rejected.**
  - The installed man page advertises it (`/usr/share/man/man8/sudo-rs.8.gz` line 131, `p, --prompt=prompt`), and the installed binary's help text contains `-p, --prompt=prompt  use the specified pass…`.
  - Neither `tests/fixtures/gate_help/sudo-rs.txt` nor the `sudo-rs` row (`targets/ubuntu-26.04/commands.toml:73`) declares it.
  - Typed `sudo-rs -p x true`, `sudo-rs --prompt=x true`, `sudoedit -p x f` and `sudoedit-rs -p x f` all return `privileged`, **rejected=False**, reason "option the gate does not know". `sudo -p` is rejected only because of the union row.
  - Why the audit passed: for the five sudo-family records, `tests/gate_help_audit.py:318-323` checks a digest of the man source and then parses the **checked-in fixture**. It never reads option content from the host. The two-way comparison for the most security-critical rows is therefore fixture against table, and both omit the same option.
  - The man line also lacks its leading dash, so the `mode="man"` filter (`gate_help_audit.py:155`) would skip it even if it were in the fixture.

- NEEDS-HUMAN [impl] — **An unreadable `env` word erases the `SUDO_PROMPT` / `SUDO_ASKPASS` rejection.** `scan` stops at the first non-literal word (`src/nl_shell/gate/rules.py:157-160`) before the env-assignment branch (`:260-266`) records the name, so the conservative path (`:577-578`, `opaque` → `sudo_input`) receives stale names.
  - Typed `env SUDO_PROMPT=$x sudo true` and `env SUDO_ASKPASS=$HOME/ap sudo true` return `privileged`, rejected=False.
  - Typed `env FOO=$x SUDO_PROMPT=p sudo true` is also not rejected, although the `SUDO_PROMPT=p` word and `sudo` are fully literal.
  - By contrast `SUDO_PROMPT=$x sudo true` and `env SUDO_PROMPT=demo sudo true` are rejected.
  - This breaks the brief's invariant that an unreadable word cannot silently erase a rejection. The tests cover only all-literal env words (`tests/test_gate_commands.py:145-147`).

- NEEDS-HUMAN [human] — **Under proven elevation, a shell behind an unknown intermediary is not rejected for proposals.** Proposed `sudo setsid bash`, `sudo foo sh`, `sudo ionice python3` and `sudo foo bash script.sh` return `privileged`, rejected=False, `('elevation', 'not allowlisted')`. `rules.py:387-391` excludes interpreter and code rows from the conservative raise whether or not `elevated` is set.
  - The same wrapper is conservative for other rows: `sudo foo su` and `sudo foo rm -rf /` are rejected.
  - Brief B asks to "retain the v4 proposal rejection for shell-opening or text-running commands reached through argv, including through intervening argv". Carry-forward 5 says interpreters behind unknown wrappers (`setsid bash -c …`) stay a gap, but its example is unelevated.
  - The spec text at `docs/design/specs/policy-gate/v1.md:165` narrows the brief to "intervening argv *wrappers*". Decision needed: does the "do not build" gap cover the elevated case?
  - The wrapper test (`tests/test_gate_commands.py:392-394`) and `:162-163` never try `sudo <unknown> bash`.

- NEEDS-HUMAN [human] — **The "argument containing `/` never matches" rule (carry-forward 3) also hides full-path spellings of the commands decision A exists for.** `argument_name` returns `None` for any word with a slash (`rules.py:50-52`).
  - Typed `setsid /usr/bin/sudo -S true` returns `mutating`, rejected=False, `('not allowlisted',)`. Proposed `setsid /usr/bin/sudo -i` returns the same. Typed `foo /bin/rm -rf /` is `mutating`.
  - The bare-name forms are caught: `setsid sudo -S true` is rejected, `foo rm -rf /` is `destructive`.
  - The rule was motivated by `cat /etc/passwd`. `tests/test_gate_commands.py:128` pins `cat /usr/bin/sudo` as `mutating` but nothing pins the wrapper case.
  - `.oss-scanner/threat_model.md:238` now says an unproved boundary "can still raise from reviewed names or retain §5 rejection", and `:134-137` states the `-S`/`-p`/`-A` rejection, without this exception. The stub disclosure that used to qualify those lines was removed. Confirm the bypass is intended, or restrict the exemption to non-executable paths.

- NEEDS-HUMAN [human] — **xargs append mode is treated as fully-read argv under elevation.** Proposed `xargs sudo rm`, `xargs -0 sudo rm` and `sudo xargs rm` return `privileged`, rejected=False; `xargs sudo rm -rf` adds only "recursive removal". `visit_runtime` marks words unreadable only when a `-I` marker is present (`rules.py:593-595`, `:612-617`).
  - The equivalent `find . -exec sudo rm {} \;` proposal is rejected for "unreadable inner argv under elevation".
  - The brief calls runtime argument substitution an explicit grammar fact and binds only the `-I%` case. Decision needed: do appended stdin words count as unreadable inner argv for proposals?

- NEEDS-HUMAN [impl] — **The `kill` rule matches one exact spelling.** `rules.py:543` requires the literal argv to equal `["-9", "-1"]`. Typed `kill -s KILL -1`, `kill -9 -- -1` and `kill -- -1` return `mutating`; `kill -KILL -1` is `destructive` only by the unknown-option floor. No test covers `kill` at all. Low severity (class only, no rejection at stake).

## Attempted and could not refute

- **C4 red→green is genuine.** The green leg re-ran here as 477 passed. The frozen red log shows 138 executed assertion failures with zero import, collection or setup errors, including the three repro cases and the live audit failing at `tests/test_gate_commands.py:533` ("missing required reference inventory") before any load or probe. The tests call the public `nl_shell.gate.classify`, not a copy.
- **Every binding public-classifier row and grammar-family row in the brief reproduces**, typed and proposed, with the named reasons.
- **Table loading.** Traversal ids, symlinked folder or file, malformed TOML and bad arity all give decision C. Neither cwd nor environment selects a table.
- **§5 option forms on `sudo` / `sudo.ws`.** Clusters (`-nS`), attached values (`-pfoo`), long prefixes (`--stdi`, `--prom=x`), `-h [host] -S`, `sudo FOO=1 -S`, unreadable-then-literal (`sudo $x -S`), quoting and path spellings of the command word, and the wrappers `command`, `builtin`, `exec`, `time`, `env`, `nice`, `timeout`, `find -exec` and `xargs -a` are all rejected.
- **Redirect ordering and stdin attribution** (`2<f 0<&2` versus `0<&2 2<f`, `</dev/null`, `</dev/stdin`, `<&-`, pipes through known and unknown wrappers) behave as the brief states.
- **The non-sudo audit records are live.** 45 of 50 records probe fixed `/usr/bin` or `/usr/sbin` help modes with a controlled environment; only the five sudo-family records are recorded evidence.

Sanctioned by the carry-forward, so not filed: typed `echo pw | $runner true` is not rejected because the walker reports `unknown` stdin for the whole pipeline; `git -c alias.x='!…'` stays `mutating` per spec row 8; `watch <text>` is unread code, not argv.

<!-- pdca:leaf-complete -->
