# Build notes — issue 204

The patch is against the harness's `69aeda5` target base, `main` plus #280, not the unstacked `main` named in the repro. References below are to that base unless marked **patched**. The build leaves the parser, live resolution, sensitive-data checks and the allowlist unchanged. No commit, push or PR action was taken.

## Why this change

| Changed path | Target anchor and rationale |
|---|---|
| `src/nl_shell/gate/rules.py` | `src/nl_shell/gate/rules.py:26` had a constant verdict. One engine now separates unknown commands, known argv, and unreadable heads as specified in `docs/design/specs/policy-gate/v1.md:69`, `:90`, `:112` and `:127`. It understands options and inner argv, and applies the maximum class. Under elevation it follows declared inner argv and inspects non-text operands, even in otherwise opaque inner commands. Text effects raise the class without scanning the payload or looking up command names in text-option values. |
| `src/nl_shell/gate/commands.py` | The fixed data root follows `src/nl_shell/targets.py:28` and the containment and TOML validation pattern at `:145–170`. The loader accepts no caller-supplied path and checks the resolved member, not only its directory. It rejects undeclared fields and malformed grammars and validates class-7 markers in subcommands as well as root grammars. |
| `src/nl_shell/gate/__init__.py` | Pass the origin through the existing command-layer call at `:201`. A single table check in the no-invocation path at `:207` closes the gap where a broken table otherwise stayed unnoticed for assignment-only input. All failures still use the original decision C sink at `:143–157`. |
| `targets/ubuntu-26.04/commands.toml` | Put the reviewed command meanings in target data, following `docs/design/specs/policy-gate/v1.md:101–135` and the review model at `:248–253`. The table preserves the fixture floors in `:272–291`. It does not activate the separate allowlist in `targets/ubuntu-26.04/allowlist.toml:1–13`. |
| `scripts/harvest_inventory.py`, `targets/ubuntu-26.04/inventory.toml` | The harvest is an explicit generator following `scripts/gen_unicode_tables.py:1–17` and the reviewed per-target data model at `docs/design/specs/policy-gate/v1.md:248–257`. It records the OS VERSION and how each name was found. The checked-in inventory records the cited Ubuntu 26.04.1 reference snapshot. The build host's re-harvest differed, including absence of the reference Ruby binaries and presence of extra aliases already covered by the table. Per the brief's coverage criterion at `brief.md:184–190`, retain that reviewed snapshot and have the reviewer re-harvest on the reference host. No test harvests the builder's host or prunes names. |
| `targets/ubuntu-26.04/gate-vectors.toml` | Keep the existing vector schema at `:8–10` and append command vectors. Raise row 16 at `:44–50` and add a proposal vector. New rows 53–55 exercise decision D through the same conformance loader. See `docs/design/specs/policy-gate/v1.md:255–257` and `:280`. |
| `docs/design/specs/policy-gate/v1.md`, `.oss-scanner/threat_model.md` | Describe the table, raised floors and §5 scope at the target anchors `docs/design/specs/policy-gate/v1.md:90–91`, `:112–134`, `:280`, `:312–324` and `.oss-scanner/threat_model.md:121–135`, `:229–232`, `:257`. Retain the #205/#206, #192 and walker gaps. The failure classifier has a different scope and is unchanged. |
| `tests/test_gate_commands.py` | Test production via `src/nl_shell/gate/__init__.py:147–156`, covering the decisions and table properties at `docs/design/specs/policy-gate/v1.md:69–73`, `:101–135` and `:255–257`. Verify a missing table, a malformed table and an out-of-root symlink through the real loader and gate. |
| `tests/test_policy_gate.py` | Keep the shell-layer fixtures and raise their expectations when the real command layer now gives a higher verdict. Existing peer tests at `:764`, `:823`, `:863` accept the new origin argument. The walk spy asserts that proposal origin is actually forwarded. |
| `tests/test_targets.py` | The blanket no-OS-name assertion at `:680–689` conflicts with the exact literal `TARGET_ID` required by `brief.md:270–281`. Permit that one line in the one loader module. No OS detection or generalized exception was added. This is the one test-file scope extension. |

### Carry-forward findings

- **Unread appended argv.** The `xargs` row declares `appends = true` (**patched** `targets/ubuntu-26.04/commands.toml:1162`). The same inner-argv engine that handles replacements passes a nonliteral word to the real inner command (**patched** `src/nl_shell/gate/rules.py:360`). The check does not depend on inspecting input content or on whether `-a` or `-o` is present. For replacements, a declared placeholder changes the affected argv word to an unreadable word. The relevant target contracts are `docs/design/specs/policy-gate/v1.md:112–134` and `brief.md:374`.
- **Default system manager.** The default `systemd-run` execution carries an elevation effect. An explicit system-manager request also elevates, while a plain user-manager invocation still has the ordinary floor (**patched** `targets/ubuntu-26.04/commands.toml:205`). The engine applies the same inner-argv rules as for other elevating commands, preserving the privileged floor described at `docs/design/specs/policy-gate/v1.md:112–115`.
- **Unknown stdin.** A known terminal does not trip the §5 feed rule. Unknown stdin cannot exclude a pipe, here-doc or here-string, including fd 0 alias redirects. The rejection reason says when the feed cannot be ruled out (**patched** `src/nl_shell/gate/rules.py:79`). This preserves the closed-world side of the contract at `.oss-scanner/threat_model.md:219–232` and resolves the carrying finding without restoring parser workarounds. The typed non-rejection clause remains blocked below.

### Alternatives ruled out

- Reusing the cited v5 parser repair would add 194 lines and remove two in `src/nl_shell/gate/parse.py`. It would change the owner of shell facts after #280, contrary to `src/nl_shell/gate/parse.py:1–12` and `brief.md:26–43`. This patch adds zero parser lines. There is also no fallback tokenizer or command-text scan. #205 owns that feature.
- Leaving unknown stdin unclassified is a one-line bypass, not a way to restore the invariant. The focused mutation replacing the terminal-only early return with a terminal-or-unknown return failed all six §5 feed cases. A second parse, source delimiter heuristic, or command-specific exemption would exceed the frozen walker contract at `brief.md:65–99`, `:323–338`. Do not infer a terminal from missing redirect facts.
- Hiding the required target string as fragments would change one assignment without changing the loader's behavior, but would defeat the intent of the existing source check at `tests/test_targets.py:680–689`. The five-line exception preserves the check everywhere else and makes the one planned bootstrap constant visible.

### Existing verdicts raised, never lowered

These assertions in `tests/test_policy_gate.py` are cited at **target-base** lines.

- `:140–141` now privileged and rejected for a feed into an elevating command. `:145` now destructive for a shell reading code in the already-rejected process substitution. `:146` now privileged and still rejected for sudo in a process substitution.
- `:147` now privileged and rejected under unknown stdin in the function body. `:148` now destructive for shell stdin in a function. `:151` now destructive for shell code on stdin.
- `:171` and `:173` now destructive for recursive removal. `:172` now privileged for sudo with the output redirection reason retained.
- `:177` now privileged and rejected because the earlier exec makes stdin unknown. `:178` now session-altering for exec.
- `:192–193` now privileged and rejected because the heads are unreadable and stdin is unknown. The shell's nonliteral reason is retained.
- `:213` now privileged and rejected. The untrusted parse already produced a nonliteral command word for the redirect-only assignment shape. The assignment reason is retained.
- `:230` now session-altering for declaration and unset.

## Evidence and refutation

- **(a) Genuine red — yes.** The configured C4 wrapper (`pdca.toml:948`, `engine/scripts/run-verify.sh:167–195`) reported 480 passing with the patch. It then reverted production and reported 228 test failures among 466 executed cases, including verdict assertions, 14 separate setup errors from tests that require the absent loader, and zero collection errors. It restored the patch after the red leg. A targeted mutation run also put the three carry-forward mechanisms back into their inadequate forms while leaving the rest of the table and engine intact. All 15 selected assertions failed (seven appended-argv, two system-manager, six stdin).
- **(b) Production path — yes.** The regression calls the public classifier at `src/nl_shell/gate/__init__.py:147–156` and reaches the real command-layer call at `:199–203`. The shell strings are classified, never executed. The failure-path tests change the loader's actual root and cache, not the verdict implementation.
- **(c) Fixture contains the fault — yes.** The carry-forward cases keep the real xargs and systemd-run rows in the production table and supply the actual pipeline, here-doc and here-string syntax to the pinned walker at `pyproject.toml:17–22`. Path fixtures include the basename match, and coverage includes the reference aliases, not an inventory curated by the test. The negative-control mutations leave these fixtures intact.
- The configured target pre-commit hook passed both Gitleaks checks on the full proposed index, using a local alternate index and object directory. The machine-local file check found no matching files. The target config has no formatter hook (`.pre-commit-config.yaml:14–38)). `git diff --cached --check`, the intact patch's reverse-apply check and a byte comparison of the bundle test and worktree test also passed.

## Needs human

NEEDS-HUMAN external dependency: bashwalker-stdin-provenance — the pin collapses standalone and piped unreadable commands to the same Invocation, so the requested typed non-rejection cannot coexist with the carry-forward §5 feed rejection while using only published facts

```toml
[[doctor.checks]]
id    = "bashwalker-stdin-provenance"
cmd   = '''.venv/bin/python3 -c 'from bashwalker.core import walk; plain = walk(chr(36) + "cmd true").invocations[-1]; piped = walk("printf text | " + chr(36) + "cmd true").invocations[-1]; assert plain.stdin.kind == "terminal" and piped.stdin.kind == "pipe"' '''
hint  = "Use an approved bashwalker pin or API that preserves the structural stdin source for an unreadable head, or accept fail-closed typed input pending that API."
level = "MISSING"
```

The same `Invocation` equality holds for a leading-tilde sudo path. Bashwalker 0.2.0 stores `unknown` without redirects in both cases (`bashwalker/core.py:2843–2851`, `:3191–3204`). The build prioritizes §5 on a potential feed for both origins and does not claim the typed non-rejection cases at `brief.md:260–261` are met. The bracket-glob walker limitation remains with bashwalker (#205 does not own it). No upstream issue was filed from Do.

NEEDS-HUMAN external dependency: local-socket-capability — the sandbox denies loopback TCP and Unix sockets, so the configured whole-suite T3 check cannot establish a green result here

```toml
[[doctor.checks]]
id    = "local-socket-capability"
cmd   = '''.venv/bin/python3 -c 'import os, socket; tcp = socket.socket(); tcp.bind(("127.0.0.1", 0)); unix = socket.socket(socket.AF_UNIX); unix.bind(chr(0) + "nl-shell-doctor-" + str(os.getpid()))' '''
hint  = "Run the configured T3 suite in a workspace that allows local IPv4 and Unix-domain sockets."
level = "MISSING"
```

T3 reported 1,693 passing, 2 skipped and 52 failures, all in the reader, teacher-client or teacher-endpoint modules. The same first failure, `PermissionError: [Errno 1] Operation not permitted` at `tests/test_reader.py:291`, occurs on an unchanged export of `69aeda5`. The teacher tests use the same local-only services (`tests/test_teacher_client.py:112–117`). No network fixture or test was shimmed or skipped to manufacture a green T3.
