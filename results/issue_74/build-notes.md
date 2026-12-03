# Issue 74 build notes

The patch is based on `origin/main` at `e77b11325de46860e759ef33eac0bc47de5f8aec`. The iteration 5 carry-forward calls for one behavior change. I used the cited v5 patch as the implementation baseline and compared the resulting hunks. The rendering, REPL preview, and threat-model hunks match v5 byte for byte. The changes from v5 are confined to the typed-operand guard and its test.

## Target citations

- `src/nl_shell/render.py:159` supplies the existing escape formatting. The patch adds brace spelling and a shared row renderer there. `src/nl_shell/prompts.py:219` supplies the literal-backslash convention. `src/nl_shell/proposal.py:133` and `src/nl_shell/gate/__init__.py:168` anchor the shared hidden-character policy.
- `src/nl_shell/repl.py:57` frames the preview, and `src/nl_shell/repl.py:170` hands off the parsed proposal. The patch gives that call a terminal width and retains ordinary Unicode in the preview. `tests/test_backend.py:131` provides the recording-backend fixture, `tests/test_backend.py:439` anchors the long-command test update, and `tests/test_charsafety.py:209` retains short ordinary-Unicode preview coverage.
- `src/nl_shell/gate/__init__.py:147` classifies the exact source. Its shell-layer call at `src/nl_shell/gate/__init__.py:174` and the invocation result at `src/nl_shell/gate/parse.py:199` anchor the parsed count. The new confirmation entry point applies that count to the gate verdict, collects fresh metadata on each edit, and returns the approved source unchanged. See `src/nl_shell/confirm.py:64` in the patch and the consent requirements at `docs/design/architecture/08-crosscutting-concepts.md:73` and `docs/design/specs/pty-protocol/v1.md:442` on the target.
- `docs/design/adr/0015-sudo-handling-v2.md:68` supplies the warm-cache warning and `docs/design/adr/0015-sudo-handling-v2.md:72` anchors privileged presentation. `docs/design/adr/0025-sensitive-paths.md:31` requires naming the current match. `src/nl_shell/session.py:844` supplies the pending flag pattern. The documentation at `.oss-scanner/threat_model.md:135` and `.oss-scanner/threat_model.md:153` records the confirmation interaction and pending notice available for #78.

## Iteration 5 finding

For destructive and privileged approvals, `src/nl_shell/confirm.py:102` in the patch checks emptiness and the yes/no vocabulary using `strip().casefold()`. It retains the ESC and ETX exclusions and uses the existing cannot-approve path for collisions. An exact-spelling denylist would still accept mixed case and padded variants. Applying normalization only to the denylist preserves exact literal matching for other operands at `src/nl_shell/confirm.py:155` and preserves the explicit no-operand `yes` path at `src/nl_shell/confirm.py:101`. The consent rule is grounded in `docs/design/architecture/08-crosscutting-concepts.md:73` on `main`.

## Test refutation

- **(a) Genuine red.** With the v5 guard in place, the focused test at `tests/test_backend.py:798` in the patch failed 18 cases because the interaction returned the `printf` source as approval. With the new guard, all 26 cases passed. The configured `run-verify.sh` also reverted the production hunks while retaining the test file. The base preview then failed at 109 columns against the width of 80 at `tests/test_backend.py:466` in the patch. The patched C4 leg passed all 151 tests. The base leg collected 151 tests with zero collection errors. Its failures include the two behavioral preview assertions and tests whose confirmation entry point is introduced by this patch.
- **(b) Production path.** The preview enters `Repl.run()` through the recording-backend fixture at `tests/test_backend.py:131` on `main`. The focused test enters the real `confirm()` and observes its return, output, and prompt calls. The classifier injects only the caller-owned verdict and literal operand. Parsing, rendering, and the approval guard run in production code at `src/nl_shell/confirm.py:85` and `src/nl_shell/confirm.py:102` in the patch.
- **(c) Fixture includes the fault.** The preview fixture contains the full over-width source and `final-label`. The focused fixture puts each colliding operand in the actual quoted `printf` argument, hands that exact value to confirmation as current metadata, and scripts the same value as the reply. It checks refusal, the cannot-approve notice, and zero prompts for both classes. See `tests/test_backend.py:461` and `tests/test_backend.py:798` in the patch.

## Commit readiness

`git diff --cached --check` and the target's installed `git hook run pre-commit` passed against the five staged paths using a temporary index and object directory inside the worktree. Both secret scans ran. The machine-local filename check had no matching paths. The target's configured hook list at `.pre-commit-config.yaml:14` has no formatter or linter entry. The bundled test is byte-identical to the test included in `patch.diff`.

## Full-suite limitation

`run-suite.sh` encountered a socket permission error and reached the 90-second cap. A fail-fast run isolated the error at `tests/test_reader.py:291` after 897 passes and one skip. The same test failed at socket creation with `PermissionError: [Errno 1] Operation not permitted` on unpatched `main` exported into the worktree. The confirmation criterion was exercised by C4 and the focused regression run.

NEEDS-HUMAN external dependency: ipv4-loopback-listener — the builder sandbox denies socket creation, blocking full-suite T3 evidence at `tests/test_reader.py:291` on both the patched and unpatched target

```toml
[[doctor.checks]]
id    = "ipv4-loopback-listener"
cmd   = "python3 -c 'import socket; s=socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Run the full target suite in an environment that permits IPv4 loopback listeners. Run this probe under the same sandbox as the suite."
level = "MISSING"
```
