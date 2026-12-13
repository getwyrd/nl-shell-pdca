# Build notes — #204

Target is `getwyrd/nl-shell@main` with #280 applied, as supplied by the harness
at `69aeda5`. The diff includes the canonical test. The bundle copy is byte-for-byte
the same. No remote or primary checkout was changed.

## What changed and why

The target baseline has one unconditional command verdict at
`src/nl_shell/gate/rules.py:26-28`. Replaced that stub with one argv interpreter
for the reviewed per-target table, retaining the existing shell-first composition
at `src/nl_shell/gate/__init__.py:199-207` and failure sink at
`src/nl_shell/gate/__init__.py:143-157`. The engine uses literal and part facts
from the #280 adapter at `src/nl_shell/gate/parse.py:17-34`. It does not repair
or reparse shell input. These changes are in `src/nl_shell/gate/rules.py:34-105`,
`:169-239`, `:289-384`, and `:508-666` on the patch.

- **Closed-world argv.** The new table encodes arity, conditions, names,
  subcommands, terminal/no-command behavior, text grammar metadata, and argv
  boundaries. The reviewed data replaces the default at
  `src/nl_shell/gate/rules.py:26-28` and implements the command rules at
  `docs/design/specs/policy-gate/v1.md:103-125`. Missing tables, invalid schemas,
  and internal errors reach the existing decision-C sink. Loader schema and root
  checks are anchored to `src/nl_shell/targets.py:28` and `:145-170`.
- **Target selection.** Use the target the CLI already selected
  (`src/nl_shell/cli.py:55-65`), carrying its id through both invocations at
  `:99-113` and the assessment-only REPL fallback at
  `src/nl_shell/repl.py:152-201` and `:263`. The loader accepts an id, not a
  caller's path. Package code has no OS identifier and does not guess the only
  folder. Tests pin the existing default-target seam alongside isolation in
  `tests/conftest.py:50-70`. The existing teacher fixture gets a reviewed table
  at its trusted injected test root (`tests/test_teacher_endpoint.py:85-95`,
  `:600-605`). The backend fake and gate observer accept the added plumbing
  (`tests/test_backend.py:237-241`, `tests/test_turn_pipeline.py:403-408`).
- **Elevation and fd 0.** The policy named at
  `docs/design/specs/policy-gate/v1.md:129-146` now reaches argv wrappers and
  unreadable command words. Sudo-family rejecting flags and feed rejection are
  explicit data. Self-dups of fd 0 are transparent when walking redirects
  backwards. Stdin aliases normalize repeated slashes, dot components and a
  trailing slash. If a redirect forwards fd 0 but the walker lost what it fed,
  the reason says a feed *may* exist. With no feed evidence, a typed tilde path
  does not acquire a misleading pipe reason. Feed rules for run0, systemd-run,
  and machinectl were not extended at this sign-off.
- **Carry-forward.** The table distinguishes watch argv with `-x` from its
  default sh text, declares watch's value-taking `-q` and no-color flag, and
  handles capsh as a shell/text runner. The Bash and BusyBox rows distinguish the
  shell applets from unrelated applets. The sudo and sudoedit rows declare
  `-N/--no-update` as a flag. Elevation inspects parsed non-code option values,
  including attached and long-equals forms, rather than only the operands left
  after parsing. Tests exercise sudo-family and other elevating value options
  as a property. The systemd-run and machinectl short arities were checked
  against this host's help. Unknown options before an elevating subcommand
  cannot drop its privilege floor. xargs-appended and replacement argv words
  remain unreadable, rather than disappearing from the inner invocation.
  The matching rows are in patched `targets/ubuntu-26.04/commands.toml:21`,
  `:72`, `:200`, `:264`, `:362`, `:1155`, `:1188`, `:1471`, and
  `:2234`. The baseline policy is
  `docs/design/specs/policy-gate/v1.md:112-146`.
- **Inventory and docs.** The generator follows the checked-in generation model
  at `scripts/gen_unicode_tables.py:16-21`. It harvests the reference host's
  actual modes, capabilities, interpreter packages and aliases and records
  the VERSION line. The required `ruby` spelling was absent on this host.
  Inventory records it with no installed path and an explicit absent reason
  (`targets/ubuntu-26.04/inventory.toml:522-524` on the patch). No test treats a
  host-installed binary as required to classify its name or executes it.
  Spec changes are anchored at `docs/design/specs/policy-gate/v1.md:93-95`,
  `:112-146`, `:273`, `:280`, and `:317`. Threat-model changes supersede
  `.oss-scanner/threat_model.md:134-135`, `:229-232`, and `:257`. Vectors
  raise row 16 and add three decision-D rows
  (`targets/ubuntu-26.04/gate-vectors.toml:44-50`, `:73-79` on the base).
- **Only raised existing expected outcomes.** In
  `tests/test_policy_gate.py:140-148`, pipe consumers become privileged and
  rejected, the process substitution with sh becomes destructive, the existing
  rejection with sudo gains a privileged class, and stored function bodies
  inherit their new argv/text floors. At `:151` bash from a here-string
  becomes destructive. At `:171-178`, rm, sudo and exec raise their previous
  floors. At `:192-193`, the unreadable words rise to privileged and retain the
  shell-layer reason. At `:213`, the walker publishes an unreadable command
  word in the redirect-after-assignment example and D raises the class. At
  `:230`, declaration and unset gain the session floor. Mock signatures at
  `:764`, `:823`, and `:863` accept the extra classifier context without
  changing what they exercise.

## Alternatives and scope

The brief explicitly offered the argv portion of its cited v5 seed. I reused
the grammar shape and reviewed rows from that seed, rebuilt against the #280
API, and removed the text scanner, ANSI-C decoding and old parser workarounds
from the proposed implementation. Text is still opaque under decision B.
Checking text for command names would violate the #205 boundary, regardless
of patch size. Mutating bashwalker's treatment of unknown stdin was ruled out
because the command layer cannot invent facts the walker did not provide.
The spec and threat model now name the walker follow-up and keep the typed
unreadable-command gap visible. Literal fd-0 forwarding evidence is handled
in the command layer. See baseline `src/nl_shell/gate/parse.py:1-14` and
`docs/design/specs/policy-gate/v1.md:122-134`.

No OS-name exception, fallback table, or broad unknown-stdin rejection was
used. No claim is made for path identity or live session names (#192),
allowlist reads (#198), text inspection (#205), or protected-variable and
stored-code rules (#206). The sandbox's socket restriction was not worked
around by replacing real network behavior with a mock.

## Verification and forced refutation

- **(a) Genuine red — yes.** The configured C4 wrapper ran 682 cases with
  production applied and all passed. It then reversed production hunks and
  reran the same tests. 260 failed of the same 682, with zero collection or
  setup errors. Public classifier assertions fail against the original
  `mutating` stub, including elevation, destructive and decision-D cases.
  The local C4 run deselected only two pre-existing teacher endpoint tests
  requiring real sockets. See the dependency note below.
- **(b) Production path — yes.** The verdict assertions call the public
  `nl_shell.gate.classify` against the real walker, table loader and argv
  engine (`src/nl_shell/gate/__init__.py:143-157`, `:199-207` on the base).
  Tests cover the reviewed table and inventory separately. Tests for invalid
  and alternate tables write actual TOML and use the same production loader.
- **(c) Fixture includes the fault — yes.** The verdict cases give the
  classifier the original source forms, including the actual wrapper slot,
  replacement string, attached option value and fd-0 redirects. They do
  not invoke any classified command. The inventory property iterates the
  full harvested inventory without filtering failures. The CLI target
  fixture retains its selected `testos-1` id, and the explicit-target test
  proves that a non-default reviewed table supplies the result.
- **Commit hook.** The target's configured pre-commit hook ran on the complete
  proposed index. Both secret guard scans passed, and the machine-local-files
  check had no matching paths. The target config defines no formatter
  (`.pre-commit-config.yaml:12-37`). The alternate index and objects stayed
  in the harness worktree. `git diff --cached --check` and reverse-apply
  checking passed.

## Verification that needs the host runner

NEEDS-HUMAN external dependency: local-socket-bind — the sandbox denies Unix socket binding (tests/test_teacher_endpoint.py:181) and loopback TCP socket creation (tests/test_reader.py:291), so the real endpoint checks and a fully green T3 are not established here

```toml
[[doctor.checks]]
id    = "local-socket-bind"
cmd   = ".venv/bin/python3 -c 'import socket, tempfile; from pathlib import Path; d = tempfile.TemporaryDirectory(dir=\".\"); a = socket.socket(socket.AF_UNIX); a.bind(str(Path(d.name) / \"s\")); a.listen(); b = socket.socket(); b.bind((\"127.0.0.1\", 0)); b.listen()'"
hint  = "Run on the reference host or a runner that permits filesystem Unix sockets and loopback TCP bind/listen"
level = "MISSING"
```

On the reference host, run the configured C4 and T3 wrappers with no deselections.
The existing teacher endpoint test must still show the proposal from the Unix
socket and make no TCP connection (`tests/test_teacher_endpoint.py:623-638` on
the target base). Also re-harvest inventory on the reference host using the
script's `--output` option and compare with the proposed inventory. Confirm the
reported absent required spelling if the host inventory differs.

The unfiltered T3 wrapper reached 86% before the 180-second local timeout.
Its fail-fast rerun reported 1,236 passing tests and one skipped before the
first failure at `tests/test_reader.py:291` (TCP socket creation denied with
EPERM). The two teacher tests independently failed at Unix socket binding on
the unfiltered C4 run. These are observed runner limitations, not evidence that
the skipped endpoint behavior passes. A second local run of the inventory
generator compared byte-for-byte equal to the proposed inventory.
