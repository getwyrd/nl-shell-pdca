# Build notes for issue 205

## Base

The shipping target is `getwyrd/nl-shell@main`. Do supplied the dependency-integrated worktree at `eff3be440408dfd979a51e3826074b782ac94358`, which folds in #204 and #280. The patch starts at that commit and contains only #205. The local `origin/main` at `0085a2d` has the 0.2.0 pin but lacks #204's command-policy dispatch. The brief's earlier ordering note describes the pre-integration state. The accepted test baseline for this build is the supplied worktree. The patch passes a forward application check against a clean archive of that base. Sources: `brief.md:7–19`, `pyproject.toml:19–20`, `src/nl_shell/gate/__init__.py:193–200`, `src/nl_shell/gate/rules.py:641–644`, `docs/INTEGRATION.md:43–59`.

## Changes and rationale

- The gate loads the selected policy once. Nested Bash source uses the same character, walk, redirect, assignment, word, command, live, and sensitive checks with the original origin. The model label remains an outer input. The nested verdict merges before final escaping so its reasons are escaped once, and its rejection and class can raise the enclosing verdict. Base anchors: `src/nl_shell/gate/__init__.py:100–135,138–208,227–242` and `src/nl_shell/gate/rules.py:56–60`.
- The shell walk reserves its maximum before walking. The root keeps the default 4,096-work ceiling and the shared allowance is 8,192. Nested walks reserve the public parse tree's descendant count clamped to 64–4,096. The default byte and depth limits still apply. The descendant count only sizes a ceiling. bashwalker 0.2.0's public `Limits.max_work` enforces it, and unused reservation is not refunded. Base anchors: `src/nl_shell/gate/parse.py:19–34,212–229`, `pyproject.toml:19–20`, and `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42–45`. API reference in the installed pin: `bashwalker/core.py:42–58,95–97,2758–2773`.
- Command effects preserve the walker's literal stdin instead of collapsing it into a generic feed. The gate can assess Bash `-c`, `eval` and literal Bash stdin as source. Bash's `-c` data arguments and stdin remain data. A file option adds the unreadable floor independently of readable stdin. Known command names in Bash source survive bounded unknown operands. Unresolved executable positions, unsupported interpreters, file and pipe inputs, and unavailable `fc` history retain Decision B. Base anchors: `src/nl_shell/gate/rules.py:263–282,350–380,401–423,477–510,557–637` and `targets/ubuntu-26.04/commands.toml:395–423,575–589,654–657`.
- `src/nl_shell/gate/text.py` recognizes the reviewed literal split-string forms and a limited integer arithmetic grammar. Split tokens go back through `env`'s real option and argv dispatch, and `watch --exec` uses its declared command position. Split strings that require environment expansion or unsupported escapes retain Decision B. The prior independent elevation decision for a one-word split value is preserved. Known arithmetic writes, including writes through a numeric subscript, use the same assignment rule. Evaluation that reads an unknown variable retains Decision B and can still carry a known write. Base anchors: `src/nl_shell/gate/__init__.py:227–242`, `src/nl_shell/gate/rules.py:311–344,401–423,477–488,635–637` and `targets/ubuntu-26.04/commands.toml:229–239,513–519,575–580`. Split-string reference: [GNU Coreutils manual §23.2.3](https://www.gnu.org/s/coreutils/manual/coreutils.pdf#page=234).
- Updated §4.1 and the threat model for the tested immediate-text behavior and appended four conformance rows. Existing gate assertions remain in place except that the `eval` elevation case now expects a higher class and the existing nested proposal rejection, while retaining the opaque reason from the inner `su` assessment. Existing policy-test doubles accept the added internal callbacks without changing their assertions. Base anchors: `docs/design/specs/policy-gate/v1.md:53–77,127–162`, `.oss-scanner/threat_model.md:123–135`, `targets/ubuntu-26.04/gate-vectors.toml:1–9`, `tests/test_gate_commands.py:99–123`, and `tests/test_policy_gate.py:819–875,904–922`.

## Alternatives tried or ruled out

The initial baseline run reproduced the loss of the rejection through a literal Bash wrapper. Keeping the same opaque fallback would leave that red. Calling only the command-rule entry point would bypass the character, parser, redirect, assignment, and word checks preceding dispatch. A fresh 4,096-work ceiling per walk would authorize up to 36,864 walker work units for the root and eight sibling fragments, beyond this slice's 8,192-unit shared allowance. Charging every recursive walk 4,096 from that 8,192 allowance would stop after the root and one child, including the nine-level control. The implemented reservations allow individual readable payloads while binding the aggregate. Sources: `brief.md:6–8`, `src/nl_shell/gate/__init__.py:161–200`, `src/nl_shell/gate/rules.py:374–376,641–644`, and `src/nl_shell/gate/parse.py:212–229`.

## Regression test refutation

- **Genuine red.** The project's C4 runner reverted the production hunks and executed all 37 cases from `tests/test_gate_text.py`. Twenty-five failed and twelve passed on reversal, with zero setup or collection errors. The pre-fix literal Bash result was `destructive` with `runs code the gate cannot read` and `rejected=False`, while the direct sentinel still rejected. The sibling case also failed independently with `destructive`, without budget exhaustion. With the production patch restored, all 37 passed. Evidence: `docs/INTEGRATION.md:95–99`, `pdca.toml:955–961`, and `tests/test_gate_text.py:48–84,177–191` in the patch.
- **Production path.** The test calls public `gate.classify`. Its policy fixture copies the real loaded target policy and adds two leaf rows. The wrappers, grammar recognition, walker, and decision merge are production code. The fixture never evaluates a payload. Sources: `src/nl_shell/gate/__init__.py:138–155,188–200`, `src/nl_shell/gate/rules.py:641–644`, and `tests/test_gate_text.py:19–45` in the patch.
- **Fixture includes the fault.** The rejected sentinel and the destructive sentinel actually occur in the Bash, argv, or split-string data the gate receives. The sibling test feeds eight copies of the same fragment, checks the combined bytes against the real cap, and separately checks that one fragment fits. The nested case feeds nine real literal stdin layers and uses a standard-library ten-second alarm. It establishes a hang backstop and does not measure a one-second performance target. Sources: `brief.md:6–8`, `src/nl_shell/gate/parse.py:19–34,212–229`, and `tests/test_gate_text.py:48–191,194–210` in the patch.

## Verification and environment

C4 was scoped to the new regression module using the project's runner and pytest's normal selector, because the patch also updates two existing modules. The focused gate suite was additionally run with the existing live-usage audit deselected after reproducing that audit's failure on the unpatched base. The target's installed pre-commit hook ran against the exact patch staged in an isolated index. Both secret scans passed and the machine-local-files rule found no matching files. The target config supplies no formatter hook. `git diff --cached --check` passed. Sources: `docs/INTEGRATION.md:52–59,95–99`, `pdca.toml:955–961`, and `.pre-commit-config.yaml:17–39`.

NEEDS-HUMAN external dependency: privileged-ubuntu-26.04-reference — the sandbox sets NoNewPrivs and lacks the audit and setuid access required by the existing live command-usage audit, which fails identically on the base and patch. The full-suite gate cannot be verified green here.
```toml
[[doctor.checks]]
id    = "privileged-ubuntu-26.04-reference"
cmd   = '''grep -qx 'VERSION_ID="26.04"' /etc/os-release && grep -Eq '^NoNewPrivs:[[:space:]]+0$' /proc/self/status && test -u /usr/bin/sudo.ws && test -u /usr/bin/sudo-rs'''
hint  = "Run on the Ubuntu 26.04 reference VM with both sudo variants installed, setuid enabled, and access to the audit interface."
level = "MISSING"
```

The live audit matched 68 option sets and validated four permission exclusions before the same nine environment-dependent scopes failed in both runs. The audit failure does not block the scoped C4 result. Audit anchor: `tests/test_gate_commands.py:725–823`.

NEEDS-HUMAN external dependency: local-socket-listeners — network isolation rejects the local TCP and Unix sockets required by the existing reader and teacher integration tests, so the full-suite gate cannot verify those paths here.
```toml
[[doctor.checks]]
id    = "local-socket-listeners"
cmd   = '''python3 -c 'import os, socket; tcp = socket.socket(); tcp.bind(("127.0.0.1", 0)); tcp.listen(); unix = socket.socket(socket.AF_UNIX); unix.bind(bytes(1) + str(os.getpid()).encode()); unix.listen()' '''
hint  = "Run the suite where IPv4 loopback and Unix-domain socket listeners are permitted."
level = "MISSING"
```

The project's runner reproduced the same `PermissionError` at listener creation with the patch and with the clean dependency-integrated base. The focused gate run passed 856 tests with the live command-usage audit deselected. Reader anchor: `tests/test_reader.py:287–291`. Gate runner anchors: `docs/INTEGRATION.md:57–59` and `pdca.toml:955–961`.

The unfiltered T3 run finished with 2,096 pass, 53 fail and two skips. Running the affected audit, reader, and teacher tests on the clean dependency-integrated base reproduced the exact list of 53 failing node IDs. Runner anchor: `pdca.toml:955–961`.
