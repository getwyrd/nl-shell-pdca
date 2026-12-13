# Build notes · #204

Target is main with #280 folded in at `69aeda5738a246c93d733cbbf5d7b87a2122a234`.
References below are to that base unless marked **patched**. The build used the
brief and its carry-forward instructions, not archived iteration artifacts.

## Rationale and traceability

| Change | Target anchor and rationale |
| --- | --- |
| Generic argv interpreter in `src/nl_shell/gate/rules.py` | `src/nl_shell/gate/rules.py:1-28` was the mutating-only stub. The interpreter joins floors and rejections, parses reviewed argv shapes, uses the same dispatch for wrapper and multicall command slots, and applies A/D without opening shell code text. `src/nl_shell/gate/parse.py:1-11`, `:19-34` supplies the walker facts without any shell-layer edits. |
| New `src/nl_shell/gate/command_table.py` and target `commands.toml` | `src/nl_shell/targets.py:28`, `:132-169` establish target-root loading, plain IDs and containment. The table validates row shape, text grammar, wrapper defaults and the closed class-7 marker set. The loader reads one fixed file relative to the selected ID, resolves the file itself before opening, and treats missing or invalid data as C. |
| Pass origin and selected target into the command stage | `src/nl_shell/gate/__init__.py:143-163`, `:199-206` are the failure sink and per-invocation dispatch. The package overview at `src/nl_shell/gate/__init__.py:7-16` now reflects the implemented command stage. `src/nl_shell/cli.py:56-65`, `:99-114` already select the target and construct the REPL. `src/nl_shell/repl.py:146-175`, `:180-201`, `:242-264` hold the composition and assessment boundaries. The production selector carries an ID, not a file path or a guessed target directory. |
| Reviewed inventory and harvester | `scripts/gen_unicode_tables.py:16-21`, `:33-35` is the checked-in generation convention. `docs/design/specs/policy-gate/v1.md:112-125` is the command coverage anchor. The harvester matches both resolved paths and device/inode identities, so multicall hard links are reviewable. The generated Ubuntu 26.04.1 snapshot explicitly lists Ruby as required but not observed rather than representing it as installed. |
| Spec, threat model and vectors | `docs/design/specs/policy-gate/v1.md:93-95`, `:112-147`, `:273-280`, `:315-319` anchor the static floor, command rules, feed policy and vectors. `.oss-scanner/threat_model.md:131-135`, `:219-232`, `:257-262` anchor the password guarantee and limitations. `targets/ubuntu-26.04/gate-vectors.toml:44-50`, `:73-79` anchor row 16 and the appended vectors. Rejected vectors omit the class as required by `src/nl_shell/gate/vectors.py:99-105`. The independent regression assertions check privileged even when the vector format does not. |
| New public gate regressions and test seams | `tests/test_policy_gate.py:56-59`, `:798-807` are the established public-gate test paths. `tests/conftest.py:51-70` anchors the OS-independent test selection and keeps real policy loading intact. `tests/test_teacher_endpoint.py:85-95` already provides an injected target. Its fixture now supplies that target's valid policy and isolates the loader cache. `tests/test_backend.py:237-241`, `tests/test_turn_pipeline.py:397-408` and `tests/test_policy_gate.py:759-765`, `:819-867` anchor signature updates for test collaborators. |

### Carry-forward

- Tilde is exempt only if the first unresolved part is a bare leading prefix and later
  parts are literal with no unquoted glob or brace syntax. The shell's own nonliteral-word
  reason is unchanged (`src/nl_shell/gate/__init__.py:251-264`). Decision D covers the
  tilde-glob cases (**patched** `src/nl_shell/gate/rules.py:32`,
  `tests/test_gate_commands.py:298`, `:347`).
- Applet dispatch is data shared by busybox and coreutils, including the ash and hush
  shell aliases. Harvester identity comparison detects hard links that realpath alone
  cannot (`docs/design/specs/policy-gate/v1.md:122-125`; **patched**
  `targets/ubuntu-26.04/commands.toml:265`, `scripts/harvest_inventory.py:24`).
- The stdin rule carries the three descriptors in redirect order, including dups,
  fd-0 aliases and already parsed here feeds. An unresolved starting fact passed
  through explicit forwarding receives a **possible** feed reason. A bare unknown
  without forwarding does not itself trigger the feed rule. The alternative of
  inspecting just the final fd-0 redirect loses the distinction between the forward
  and reversed-dup cases, so it cannot restore the criterion. This logic uses redirect
  facts rather than re-reading command source (`src/nl_shell/gate/parse.py:19-34`,
  `docs/design/specs/policy-gate/v1.md:129-134`; **patched**
  `src/nl_shell/gate/rules.py:51-96`, `tests/test_gate_commands.py:256-264`).
- Preserved the scope of the earlier carry-forward: xargs' appended words are
  unresolved; systemd-run's `-d` is a flag; machinectl option values do not hide
  its verb, and an unknown option before an elevating verb is conservative; watch
  inherits stdin when passing argv and otherwise runs opaque sh text; capsh and
  sudo-family arities are represented in data. Elevated option values receive an
  operand check as well as being consumed by the grammar. The arity property covers
  separate short/long arguments, attached short arguments and long `=` values. Verified
  systemd-run, run0, machinectl and watch spellings against this host's help output.
  The sudo binaries' help was not available under this sandbox's no-new-privileges
  setting, so the property supplies the brief's alternative evidence
  (`docs/design/specs/policy-gate/v1.md:114-125`; **patched**
  `targets/ubuntu-26.04/commands.toml:7-119`, `:230-241`, `:354-362`,
  `tests/test_gate_commands.py:513`).
- Ruled out interpreting the contents of text effects and resolving unknown
  executables against the live session. They are separate policy boundaries, not
  cheaper equivalent designs (`docs/design/specs/policy-gate/v1.md:122-125`,
  `:196-221`). Recorded bashwalker's lost-stdin and unwalkable-invocation gaps in
  the two policy documents rather than changing the walker. The brief did not supply
  an issue number for the stdin-attribution follow-up, so the documentation does not
  invent one.

### Existing expectations raised, never lowered

Anchors in `tests/test_policy_gate.py` refer to the target base.

- `:140-141`: direct feeds into sudo/doas become privileged, rejected.
- `:145-148`: shell in process substitution is destructive and sudo in process
  substitution or a function body is privileged. Existing rejections stay in place.
- `:151`: a here-string into bash is destructive under B.
- `:171-173`: recursive rm is destructive and sudo rm is privileged, including when
  the argv word abuts a redirect.
- `:177-178`: the sudo line is privileged and exec remains session-altering.
- `:192-193`: decision D raises the two unreadable command words to privileged and
  leaves the shell's original reason in place.
- `:213`: bashwalker publishes a nonliteral command word at the separator on this
  input. D raises the typed result to privileged without changing the walker or
  dropping the assignment reason.
- `:230`: declaration/unset builtins are session-altering.
- `targets/ubuntu-26.04/gate-vectors.toml:44-50`: row 16 switches to proposal
  rejection. The typed floor remains asserted independently at
  `tests/test_policy_gate.py:192`.

## Verification and forced refutation

- **Genuine red.** With only the bundle-test module selected, the configured
  `engine/scripts/run-verify.sh` ran 298 tests on each leg. All 298 passed with the
  patch, all 298 failed after its production hunks were actually reverted, and both
  legs had zero setup and collection errors. Behaviour cases failed on the stub's
  mutating and non-rejecting result, not a missing test import. Loader and inventory
  cases independently failed on absent implementation/data. Confirmed the wrapper
  put the patch back with `git apply --reverse --check`
  (`src/nl_shell/gate/rules.py:26-28`; **patched** `tests/test_gate_commands.py:14-34`).
- **Production path.** Every behavioural verdict goes through the released entry
  point. That calls the unchanged walker, selected reviewed table and production
  command interpreter (`src/nl_shell/gate/__init__.py:147-157`, `:174`, `:199-206`).
  The selection pin supplies only the reviewed target ID. Decision C cases intentionally
  isolate the fixed root or inject a loader failure.
- **Fault in the fixture.** The inputs contain the suspect command words, options,
  real table rows, and redirects in the recorded order. The reversed case runs the
  same policy and asserts no feed reason or rejection. Neither replaces shell facts
  nor runs the command texts. Test table and inventory assertions read the versioned
  production files (`src/nl_shell/gate/parse.py:19-34`; **patched**
  `tests/test_gate_commands.py:256-264`, `:425-552`).
- **Commit readiness.** The target's actual secret-guard pre-commit hook ran on the
  full candidate index. The machine-local filename hook found none to check and both
  configured Gitleaks passes succeeded (`.pre-commit-config.yaml:12-35`). The index and
  new Git objects were isolated inside the harness worktree. Ruff formatting and lint
  passed on the new Python modules and replacement command layer. The staged patch
  passed `git diff --cached --check`. The bundle test is byte-identical to the test
  hunk's worktree file. No push, PR or commit was made.

NEEDS-HUMAN external dependency: local-socket-tests — the builder sandbox denies Unix socket binding and loopback TCP listeners, blocking the live teacher-endpoint check and a green T3 run

```toml
[[doctor.checks]]
id    = "local-socket-tests"
cmd   = """python3 -c 'import pathlib,socket,tempfile; d=tempfile.TemporaryDirectory(); u=socket.socket(socket.AF_UNIX); u.bind(str(pathlib.Path(d.name)/"test.sock")); u.listen(); t=socket.socket(socket.AF_INET); t.bind(("127.0.0.1",0)); t.listen(); t.close(); u.close(); d.cleanup()'"""
hint  = "Run Check on a worker that permits Unix socket binds and loopback TCP listeners."
level = "MISSING"
```

The unfiltered T3 wrapper reported **1,751 passed, 2 skipped, 52 failed**. The failures
were confined to `tests/test_reader.py`, `tests/test_teacher_client.py` and
`tests/test_teacher_endpoint.py`, which reported socket denials or their downstream
effects. The only patch edit after that run was the package overview docstring, and the
focused red→green wrapper and target hook were rerun on the final patch.
The independent socket probe returned EPERM for both domains. The existing
`tests/test_teacher_endpoint.py:178-190`, `:600-605` requires both and fails at bind
before handing a proposal to the gate. There is no substitute for that assertion in
this build. Re-run the unfiltered C4 and T3 wrappers on a worker with those sockets
available.
