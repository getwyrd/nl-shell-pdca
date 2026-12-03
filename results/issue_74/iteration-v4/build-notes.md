# Build notes · #74

Base for the patch and the citations below is `getwyrd/nl-shell@main`, resolved to `origin/main` at `e77b11325de46860e759ef33eac0bc47de5f8aec`.

## Changes and rationale

- The existing preview frames each physical command line (`src/nl_shell/repl.py:57`–`67`). The parsed-proposal handoff now supplies the terminal width, including the `COLUMNS` override (`src/nl_shell/repl.py:156`–`170`). The shared wrapper keeps ordinary Unicode and tabs in the preview and measures their display columns. The short Unicode contract is at `tests/test_charsafety.py:209` and the tab contract at `tests/test_backend.py:472`.
- The new `src/nl_shell/confirm.py` starts with the same exact source that the gate classifies (`src/nl_shell/gate/__init__.py:147`–`174`) and counts the invocations from the same shell-layer API (`src/nl_shell/gate/parse.py:199`–`229`). The classification result currently carries class, reasons and rejection (`src/nl_shell/gate/__init__.py:82`–`91`), so the presentation obtains the count in a separate bounded parse of the same source. This preserves the gate's result and session-log contract. A failed parse count declines consent.
- Confirmation uses the shared escaper in ASCII display mode, with brace escapes and doubled literal backslashes. This extends the formatting at `src/nl_shell/render.py:159`–`179` and follows the context backslash handling at `src/nl_shell/prompts.py:216`–`220`. The row wrapper receives a whole source character or escape at a time. The proposal parser and gate still own hidden-character rejection (`src/nl_shell/proposal.py:127`–`136`, `src/nl_shell/gate/__init__.py:167`–`174`). Reassembling the display to obtain a payload was ruled out because the exact source already satisfies the execution contract (`docs/design/specs/pty-protocol/v1.md:440`–`445`).
- The input adapter sends an Edit event carrying the complete replacement. Keeping Edit distinct from reply text preserves literal operand matching. The interaction requests a fresh verdict and prompt metadata on each edit as typed input with no model label (`docs/design/adr/0015-sudo-handling-v2.md:72`–`73`). Confirmation levels, cancellation and explicit operand matching come from `docs/design/architecture/08-crosscutting-concepts.md:73`–`85`. The caller supplies operand knowledge because the current command classifier supplies a mutating floor (`src/nl_shell/gate/rules.py:17`–`28`). Explicit approval requires a known operand or known absence. A privileged source span uses character offsets and gets marked rows. The display marks the entire command when the caller has no usable span. Command rows require enough width for their four-column frame and the largest indivisible escape in that source.
- The warm-cache warning follows `docs/design/adr/0015-sudo-handling-v2.md:62`–`69`. The sensitive match follows `docs/design/adr/0025-sensitive-paths.md:31`–`35` and travels with the fresh verdict. The waiting notice takes only the caller's flag (`src/nl_shell/session.py:843`–`857`). The threat model records confirmation and the notice as available for #78 (`.oss-scanner/threat_model.md:135`–`148`, `.oss-scanner/threat_model.md:153`–`160`).
- The regression tests extend the recording backend and captured output fixture (`tests/test_backend.py:95`–`105`, `tests/test_backend.py:131`–`139`). The old single-row 2,000-character expectation (`tests/test_backend.py:439`–`455`) now verifies wrapping and reconstruction.

## Test refutation

- **(a) Genuine red — yes.** With only the preview tests present, the configured runner measured a 109-column row and a 2,004-column row at `COLUMNS=80` on `origin/main`. The configured C4 verifier independently reverted production with the final tests in place. Three behavioral preview assertions failed among 82 executed tests, including the same 109-column row. The 56 standalone-interaction cases skipped because the entry point is absent at base. All 138 tests passed with the patch and there were zero import or collection errors on either leg. The baseline framing responsible for the failure is at `src/nl_shell/repl.py:61`–`67`.
- **(b) Production path — yes.** The red cases enter `Repl.run()` through the existing recording-backend fixture (`tests/test_backend.py:131`–`139`) and reach the proposal parser and renderer through `src/nl_shell/repl.py:156`–`170`. Green exercises those paths and calls the new standalone confirmation entry point with scripted input. Rejection, quoted line breaks, command lists and the real session-altering edit use the existing gate and parser (`src/nl_shell/gate/__init__.py:147`–`205`, `src/nl_shell/gate/parse.py:212`–`229`). Injected decisions furnish the metadata and classes that the base command rule cannot derive (`src/nl_shell/gate/rules.py:26`–`28`).
- **(c) Fixture includes the fault — yes.** The backend returns the complete long proposal with `final-label` beyond column 80, and the test checks the full body after removing only the frame markers. This exercises the source that formerly occupied a single row (`src/nl_shell/repl.py:61`–`67`). The confirmation fixtures retain the real control characters, ordinary Unicode, literal backslash, quoted newline and rejected redirect in the source sent to the gate (`src/nl_shell/gate/__init__.py:167`–`185`). Accepted cases check the original text or its UTF-8 bytes against the returned approval, per `docs/design/specs/pty-protocol/v1.md:442`–`443`.

## Commit checks

Ran the installed target `pre-commit` hook against all five staged patch files using an isolated index. Both secret scans passed and the machine-local-file hook had no matching paths. The target config defines these checks at `.pre-commit-config.yaml:14`–`38`. `git diff --cached --check` also passed on the staged patch.

## Suite environment

The configured suite runner passed all 211 tests in `tests/test_backend.py` and `tests/test_charsafety.py`. The unfiltered run reached an unrelated failure and timed out at the 60-second command limit. A fail-fast run isolated the first failure after 884 passes and one skip. The same test independently failed with the production patch reverted. Both runs reported `PermissionError: [Errno 1] Operation not permitted` at the loopback HTTP server constructor in `tests/test_reader.py:291` on the target.

NEEDS-HUMAN external dependency: loopback-tcp — the Do sandbox denies IPv4 TCP socket creation and blocks a full T3 suite result. C4 and the focused suites passed.
```toml
[[doctor.checks]]
id    = "loopback-tcp"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Run the suite in an environment that permits IPv4 TCP listeners on 127.0.0.1."
level = "MISSING"
```
