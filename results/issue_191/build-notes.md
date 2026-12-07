# Build notes — #191

## Target and rationale

The patch is based on the harness worktree's `da545f6`, the local and remote-tracking
`main` tip at build time. The brief's `262c116` is the earlier reproduction reference.
The citations below are to the patch base unless noted as new.

- Replaced the per-invocation no-op with one proposal-only word-policy pass over the
  shell layer. The stub had no policy (`src/nl_shell/gate/words.py:1-13`). The gate
  already selects proposal origin and handles untrusted parse facts
  (`src/nl_shell/gate/__init__.py:147-181`), owns the invocation ordering
  (`src/nl_shell/gate/__init__.py:183-205`), and accumulates reasons and rejection
  without lowering class (`src/nl_shell/gate/__init__.py:109-140,207-210`).
  Sensitive-location checks remain per invocation. The mixed-script verdict uses
  the same tally and reason escaping.
- Use only decoded, literal evidence in the walker's word list, redirect targets
  and assignment values (`src/nl_shell/gate/parse.py:159-185,199-229`). The bounded
  comparison splits that decoded text on dot/slash, never the source. A raw-source
  splitter fails the invariant on the quote/escape cases, and expanding a nonliteral
  word would cross the parser policy boundary
  (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-49`).
- Intersect effective script sets after adding each matching permitted writing-system
  group. One surviving script or group is sufficient. Neutral Common/Inherited
  do not restrict the intersection, but explicit Script_Extensions can. This is
  the script component of [UTS #39 §§5.1–5.2](https://www.unicode.org/reports/tr39/tr39-30.html#Detection_Mechanisms),
  not an identifier profile. Rejecting everything non-ASCII would also discard the
  required compatibility controls (`tests/test_gate_words.py:38-57`, new).
- Extended the pinned generator and the vendored runtime pattern
  (`scripts/gen_unicode_tables.py:30-41,59-79,122-164`,
  `src/nl_shell/_unicode_tables.py:1-9`, `src/nl_shell/render.py:42-50`).
  Use `PropertyValueAliases.txt` from the same declared `unicode-data` package to
  reconcile the long Script names and short Script_Extensions names. Check its
  header along with both script property files. Extend the existing interpreter
  database guard and require the complete pinned input set for reproducibility
  (`tests/test_charsafety.py:220-225,251-275`). Runtime classification reads only
  the generated table.
- Carry-forward correction: both documents now name the exact published fields
  and explicitly exclude literal source words the walker does not publish there.
  Nonliteral evidence, cross-component mixtures and skeleton matching are also
  outside the check. This corrects the previous coverage claim without treating
  richer parser evidence as part of this slice
  (`docs/design/specs/policy-gate/v1.md:127-138,239-244`,
  `.oss-scanner/threat_model.md:239-252`; the previous reference is at
  `262c116:.oss-scanner/threat_model.md:231-237`).

## Refuting the test

- **(a) Genuine red — yes.** The configured `engine/scripts/run-verify.sh`
  reversed the production hunks while retaining both changed test files.
  With bashwalker 0.1.5 (`pyproject.toml:17-22`), the seven tracker rows and
  two position controls individually returned `(rejected, mixed-script reason)
  = (False, False)` rather than `(True, True)`
  (`tests/test_gate_words.py:10-35`, new). The two extra script cases and the
  privileged-label check also failed, for 12 ordinary assertion failures,
  with no setup or collection errors. Restoring the fix gave 106 passes,
  including the byte-for-byte regeneration test against the complete Unicode
  16.0.0 files (`tests/test_charsafety.py:265-275` on the base).
- **(b) Production path — yes.** The test imports existing public `classify`
  (`tests/test_gate_words.py:5,28-35`, new) and drives the real shell layer,
  table lookup and tally (`src/nl_shell/gate/__init__.py:147-202`,
  `src/nl_shell/gate/parse.py:212-229` on the base). No shell is executed and no
  parser, Unicode policy or gate is mocked. The tests distinguish Decision C
  and the existing untrusted-parse refusal from a word-policy verdict.
- **(c) Fixture includes the fault — yes.** The public inputs contain the
  actual incompatible Latin/Cyrillic text, including the quote and escape
  boundaries, and carry it in a real redirect destination and assignment value
  (`tests/test_gate_words.py:13-21`, new). The Greek/Latin filename and
  Cyrillic path only mix across separators. The opaque expansion stays mutating
  or higher without a mixed-script reason, the physical continuation still
  rejects under the pre-existing parser rule, and typed counterparts do not
  gain the new reason (`tests/test_gate_words.py:33-78`, new).
  `cat сー.txt` binds use of informative Script_Extensions instead of neutral
  Script fallback, and `cat aㄅ한.txt` binds a single common group for the
  whole component rather than pairwise compatibility
  (`tests/test_gate_words.py:22-25,47-49`, new).

The target's active pre-commit hook ran with the eight patch files staged in a
worktree-local index. Both secret scanners passed and the machine-local-file check
had no matching paths (`.pre-commit-config.yaml:14-38`). No formatter is configured
in that hook. `git diff --cached --check` and reverse patch applicability also passed.

## Whole-suite limitation

The unfiltered T3 run reached a reader failure and later hit the 120-second outer
timeout. A fail-fast T3 run identified the failure after 930 passes and one skip.
The runner's sandbox denied creation of the TCP socket for the existing localhost
HTTP fixture (`tests/test_reader.py:291` on the base). A focused run through the
same wrapper with the production patch reverted failed at the same line with the
same `PermissionError`. No test was altered or skipped to report a green suite.
This does not affect the headless C4 verification above.

NEEDS-HUMAN external dependency: ipv4-loopback-listener — the builder sandbox denies the existing reader test's TCP socket, so a green full-suite result could not be established here
```toml
[[doctor.checks]]
id    = "ipv4-loopback-listener"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Run the suite in an environment that permits IPv4 loopback TCP listeners."
level = "WARN"
```
