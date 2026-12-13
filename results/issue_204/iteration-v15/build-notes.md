# Issue 204 builder notes

## Base and rationale

The patch is against folded #280 commit `69aeda5`. It and `origin/main` at
`0085a2d` resolve to tree `7479be00f6ad7efaa233013750af117d964acb09`. Citations
to existing code below use folded-base line numbers. New files are cited at
their lines in the patch.

- The original `src/nl_shell/gate/rules.py:26-28` supplied one mutating verdict
  for every invocation. The replacement accepts only the word, part, fd and
  stdin facts introduced through `src/nl_shell/gate/parse.py:19-34` and the pins
  at `pyproject.toml:17-22`. `src/nl_shell/gate/rules.py:32-145` distinguishes a
  command basename from an argument and reconstructs invocation-local fd
  effects in order. It retains a separate walker-unknown stdin state for the
  typed carry-forward. `src/nl_shell/gate/rules.py:145-301` scans option/value
  roles, permits continued explicit flag checks without proving an ambiguous
  boundary, and computes the highest declared effect. The evaluator at
  `src/nl_shell/gate/rules.py:301-637` composes those facts and uses a separate
  conservative argument path. It neither re-lexes shell input nor evaluates
  text, and does not invent an interpreter boundary behind an unknown wrapper.
- At the `src/nl_shell/gate/__init__.py:199-210` composition point, read trusted
  target data once per public classification and feed the same table to each
  command verdict. Leave the mixed-script check and model-label raise intact.
  The loader at `src/nl_shell/gate/command_table.py:78-183` follows the trusted
  root and validated-read boundary at `src/nl_shell/targets.py:145-169` and
  reuses decision C at `src/nl_shell/gate/__init__.py:143-156`. It has no
  cross-target fallback. The already selected target from
  `src/nl_shell/cli.py:60-65` goes through the two constructors at baseline
  `src/nl_shell/cli.py:99-114` to the assessment call at baseline
  `src/nl_shell/repl.py:263`. The unbound public API uses existing
  `targets.select` (baseline `src/nl_shell/targets.py:249-299`), not an OS
  literal in source. This carries forward ADR-0023's rule at
  `docs/design/adr/0023-os-targets.md:35-54`.
- `targets/ubuntu-26.04/commands.toml:1` holds the target's declarations,
  including the distinct sudo forms and stricter union, systemd property keys
  and argv grammar effects. The systemd key is identified without reading its
  payload. The inventory records 63 installed and tracker-family names
  (`targets/ubuntu-26.04/inventory.toml:2` and following entries).
  `scripts/harvest_inventory.py:55-131` captures the reference host's package
  metadata, login shells, executable modes/capabilities and realpath aliases.
  Regeneration matched the checked-in inventory byte for byte. Regeneration is
  independent review evidence, not the live pytest audit.
- Preserve the original live/model and per-invocation assertions at baseline
  `tests/test_policy_gate.py:819-850` and `:858-877`. The doubles accept the
  new command-layer arguments without changing what they record or return.
  Update the old low policy expectations at baseline
  `tests/test_policy_gate.py:138-230` only where the command-layer class rose.
  The observer at baseline `tests/test_turn_pipeline.py:397-459` now records
  the target id on the real gate call. Its authority fixture at baseline
  `:354-394` uses inert text with the same privileged authority verdict and
  terminal constraints. The backend fixture at baseline
  `tests/test_backend.py:220-247` forwards the selected target without changing
  its model stub, prompt assertions or authority behavior.
- Retain the enumerated destructive contract (including `mkfs*` and
  `kill -9 -1`) in baseline `docs/design/specs/policy-gate/v1.md:112-125`.
  Document the unimplemented truncating redirect, unknown-wrapper interpreter,
  group/subshell redirect, follow-on text and other scoped gaps there, and
  update the guarantee and former stub disclosure in
  `.oss-scanner/threat_model.md:131-135` and `:228-232`. The existing raw-shell
  and quote-escape backslashes are retained. Row 16 says privileged and not
  rejected for typed input in both the spec (base `v1.md:280`) and
  `targets/ubuntu-26.04/gate-vectors.toml:45-50`.

## What the tests drove

- **Genuine red.** The configured C4 wrapper first tests the patch, then
  reverses production and tests again with the same pytest files
  (`nl-shell-pdca/engine/scripts/run-verify.sh:130-149`, `:156-205`).
  The public assertions for typed `rm -r build`, typed `sudo true` and proposed
  `sudo -S true` actually returned the original mutating / not-allowlisted /
  not-rejected verdict on reversal. The live test failed its in-body assertion
  that the required inventory exists. These were executed assertions, not a
  collection/setup failure (`tests/test_gate_commands.py:35-63`, `:169` and
  `:530-547`).
- **Production path.** The named regressions call the public gate, do not
  execute the input, and check class, reason and rejection, including the
  ANSI-C raise-only inputs, typed and proposed unreadable words, explicit
  `--` as a counterexample, unproven wrappers, stdin order, sudo variants,
  systemd code properties and refspecs. Additional tests assert the actual
  production `find` scanner's inner words and control the loader's trusted
  root to exercise decision C (`tests/test_gate_commands.py:46-317`).
- **Fixture includes the fault.** The unsafe option/operand and the contrasting
  ordinary operation stay in the same fixture. For example, the `find` fixture
  keeps the first `+`, the later `-r` and the literal `{}`, and exercises both
  terminators; the xargs fixture retains the upstream pipe and changes only
  ownership of stdin. The live audit reads this host's exact Ubuntu version,
  mandatory aliases and package versions. The audit compares both directions
  across 50 usage scopes, with a threshold over 450 recognized options and
  coverage assertions for installed elevating/argv aliases. It uses only
  fixed system metadata probes or, for sudo help blocked by the sandbox,
  the installed man source's hash and corresponding package version.
  Deterministic other-host fixtures are never counted as live evidence
  (`tests/test_gate_commands.py:281-300`, `:411-563`,
  `tests/gate_help_audit.py:223-325`,
  `tests/fixtures/gate_help/usage.toml:4-65`).

## Rejected or corrected approaches

- Treating all stdin reported as unknown as a typed feed would itself reject
  typed `"$EDITOR" f`, `$HOME/bin/x`, and `${CC:-gcc}`. Only known or
  invocation-locally attributable feeds carry the typed rejection. Applying
  basename matching to all words would make an argument such as
  `/etc/passwd` look like elevation. Separate matching, plus a proof barrier
  at `--`, restores the invariant without modifying the walker
  (`src/nl_shell/gate/parse.py:19-34`, new `rules.py:32-145`,
  `tests/test_gate_commands.py:90-168`).
- A negative fd-order fixture using `2<<<` after a duplicate was itself
  rejected by the pinned parser's shell layer. I switched to a real
  invocation-local input redirect on fd 2 and its two ordered duplicates,
  kept the separate heredoc/here-string cases, and left the shell rejection
  untouched (`src/nl_shell/gate/__init__.py:217-230`,
  `tests/test_gate_commands.py:125-160`).
- I did not use a binary-name branch per wrapper, a source re-parser, or an
  audit toggle. The grammar supplies the distinction between an argv child,
  names, opaque code and an unclassified suffix. Reinterpreting a known payload
  or inferring argv after an unknown option would violate the proof boundary,
  regardless of diff size (`src/nl_shell/gate/parse.py:19-34`, new
  `rules.py:145-280`, `tests/gate_help_audit.py:34-46`). The slice remains
  unsplit. The scanner, loader and harvester total 34,822 bytes before counting
  the small gate and CLI callsite edits.

## Verification and limits

The final reference-host C4 run passed 477 tests with the patch. Reversal
ran 477 tests with 138 assertion failures and zero collection or setup
errors. The configured
`git hook run pre-commit` passed both gitleaks checks on an alternate,
worktree-local index staged from exactly the bundled patch. The machine-local
file check had no candidate files. The staged diff has no whitespace errors,
and Ruff passed lint and format checks on the new Python. The target's
pre-commit contract is `.pre-commit-config.yaml:16-38`.

T3's unfiltered wrapper is `nl-shell-pdca/engine/scripts/run-suite.sh:11-26`.
The unfiltered run reported 1,585 passes, two skips and 52 failures, all in
the untouched socket-dependent reader and teacher tests. Those tests try to
create an IPv4 socket or configure a Unix-domain socket with
`SO_REUSEADDR`, operations denied by this sandbox. For examples see
`tests/test_reader.py:291` and `tests/test_teacher_client.py:153-161`.
After the final usage-evidence cleanup, a focused wrapper run exercised
138 command tests including the mandatory live audit. That run does not
replace T3. No socket test was modified, suppressed or shimmed.

NEEDS-HUMAN external dependency: loopback-sockets — sandbox denies local TCP socket creation and Unix-domain socket configuration, blocking an unfiltered green T3 run even though C4 and the reference-host command audit pass

```toml
[[doctor.checks]]
id = "loopback-sockets"
cmd = """python3 -c 'import os,socket; a=socket.socket(); a.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); a.bind(("127.0.0.1",0)); b=socket.socket(socket.AF_UNIX); b.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); b.bind(bytes([0])+str(os.getpid()).encode())'"""
hint = "Run the nl-shell pytest gate on the reference host with sandbox access to local IPv4 loopback and Unix-domain sockets."
level = "MISSING"
```

No commit, push or PR was made.
