# Build notes — #204, iteration 17 carry-forward

## Target and implementation

The patch targets `getwyrd/nl-shell@main` at `0085a2d`. The harness checked out
the folded `69aeda5` base. Both refs had tree
`7479be00f6ad7efaa233013750af117d964acb09`, and the builder tree was clean before
the edits. No changes were made to the primary checkout and no PR action was
taken.

The following citations are to the target branch. Added paths are anchored to
the target-branch contract they implement.

| Change | Target-branch anchor and rationale |
| --- | --- |
| `src/nl_shell/gate/rules.py`, new `targets/ubuntu-26.04/commands.toml` | `src/nl_shell/gate/rules.py:1-7,17-28` was the single command-layer stub. `docs/design/specs/policy-gate/v1.md:68-77,101-147` specifies composition, floors and rejection. Reviewed rows describe grammar, arity, effects, aliases, whether a child exists and how stdin reaches it. The evaluator interprets rows using published word and redirect facts, not shell text or live command resolution, per `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`. |
| Target policy load and public verdict | Followed the trusted target-root and containment convention of `src/nl_shell/targets.py:27-28,145-169` for both the directory and file. `docs/design/adr/0023-os-targets.md:35-54` puts target semantics in data. The gate takes an optional keyword-only target ID and requires it to classify successfully. The loader rechecks the selected policy path and reads the file each call. The bounded parse cache keys immutable validated rules by content, not by process-global selection. Decision C and the highest-verdict tally are reused at `src/nl_shell/gate/__init__.py:143-156,199-206`. |
| CLI, REPL and standalone confirmation | Both startup branches carry the same target ID already selected for prompts at `src/nl_shell/cli.py:56-65,99-113`. The REPL fallback passes the ID at `src/nl_shell/repl.py:242-264`. The confirmation callback at `src/nl_shell/repl.py:311-339` retains its existing signature. Standalone confirmation binds its supplied target only on the default classification path, leaving the injected protocol unchanged at `src/nl_shell/confirm.py:41-46,65-85`. |
| Direct callers and synthetic seams | Explicit reviewed ID or trusted synthetic policy in `tests/test_policy_gate.py:56-58,721,762-769,821-875`, `tests/test_gate_words.py:5`, `tests/test_backend.py:135,237-239,428,619`, `tests/test_charsafety.py:71`, `tests/test_input_modes.py:79,164`, `tests/test_repl.py:35,178`, `tests/test_targets.py:139-168,703,727`, `tests/test_turn_pipeline.py:126,384,403-441`, `tests/test_agent_loop.py:150`, `tests/test_teacher_client.py:737`, and `tests/test_teacher_endpoint.py:212-225`. Kept the original shell-layer reasons and raised only stale verdict expectations where command rules add a protective floor. The unrelated classifier at `tests/test_failure_classes.py:79-82` is unchanged. |
| Spec, vectors and threat model | Preserved the published §4 list at `docs/design/specs/policy-gate/v1.md:112-125`. Documented unresolved typed pager stdin, accepted §5 feeds and §7-dependent live truncation at `docs/design/specs/policy-gate/v1.md:127-147,244-253`. Updated the command cases from `targets/ubuntu-26.04/gate-vectors.toml:1-10,44-58` using the vectors defined at `docs/design/specs/policy-gate/v1.md:255-291`. Replaced the stale stub claim at `.oss-scanner/threat_model.md:231-232` and left the §7/§8 and #205/#206 gaps explicit. |
| New inventory, harvester, regression and usage audit | `docs/design/adr/0023-os-targets.md:35-54` and `docs/design/specs/policy-gate/v1.md:112-147,255-265` anchor the inventory and evidence scope. `scripts/harvest_inventory.py` records the release, installed package sections/versions, shells, mode bits, capabilities and realpath alias groups. It is not invoked by pytest. The CLI repro follows the base seam at `tests/test_targets.py:139-168`. The pytest case table is independent of the runtime table, and the required path/scope list is independent of the harvested inventory. |

## Iteration carry-forward and alternatives

- The sudo help parser merges a bare option and its attached-value form into
  optional arity. The independent test supplies conflicting fallback behavior
  and asserts the live listing wins. The two fixed implementations are audited
  independently and the alternatives alias policy is checked against their
  union. The runtime cannot consume a following option-like token as a
  separate value in that union grammar. `sudoedit` and `sudo -e` do not treat
  their file operands as commands. These choices preserve
  `docs/design/specs/policy-gate/v1.md:114-116,127-147`.
- Text/argv runners recognize whole risk-bearing arguments without parsing
  strings of shell code. The regression exercises both elevated-looking
  whole argv and the quoted multiword control, including watch with an option
  terminator. Filesystem aliases, destructive Git push forms and script's
  command option get independent typed/proposal cases, grounded in
  `docs/design/specs/policy-gate/v1.md:117-125`.
- Rejected per-program handwritten classify functions because they would
  separate enforcement of the same arity, option-boundary and child-stdin
  semantics. Rejected local re-lexing and resolving command paths because
  they would assert facts beyond `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`.
  Overlapping spellings are not a reason to run any classifier input. The
  assessment-only seam does not create an execution session.
- The pinned walker marks `git log | $PAGER` and some descriptor-duplication
  recipients unknown. The tests retain that boundary. In contrast, an
  invocation-local here-string can be followed through published redirects
  in order, and a known pipe recipient is asserted separately. Shell controls
  in `src/nl_shell/gate/__init__.py:167-197,217-265` remain in place.
- Reference audit source judgment remains with Check. The matched host is
  Ubuntu `26.04.1 LTS (Resolute Raccoon)`, with sudo
  `1.9.17p2-1ubuntu3.2` and sudo-rs `0.2.13-0ubuntu1.3`. Both binary help
  entry points were tried and failed with the sandbox's explicit no-new-privileges
  diagnostic. The audit used installed version-matched man pages for those
  aliases. Others use live help where available, including both su variants.
  The mtr-packet protocol helper has no non-executing help mode. Its no-option
  evidence records the installed package version, executable digest and
  [upstream 0.95 entry point](https://github.com/traviscross/mtr/blob/v0.95/packet/packet.c#L72-L134),
  corroborated by the installed protocol man page. Check should confirm those
  sources and audit scope, including on the unsandboxed reference lane.

## Refute the test

1. **Genuine red — yes.** The configured C4 wrapper, with only the socket-dependent
   teacher modules deselected locally, ran 1,083 tests green. It then actually
   reversed production and reran those same tests. The red log reports 971
   assertion failures and zero import/collection errors. In particular,
   `test_public_stub_verdicts[recursive-removal]`, `[ordinary-elevation]`,
   `[proposal-stdin]` and `[typed-stdin]` each failed at the public verdict
   assertion. Each got the baseline `mutating`, “not allowlisted,” and false
   rejection, not an import error or missing-table assertion. The wrapper restored
   production afterwards. `engine/scripts/run-verify.sh:130-149,156-205` and
   `tests/test_targets.py:139-168` anchor the runner and seam.
2. **Production path — yes.** The same shipped target is passed to the real
   assessment-only `cli.main` in both legs. The scripted interactive seam forwards
   all startup kwargs to the real `Repl` and captures the real
   `_assess(...).assessment.verdict`. No classifier is replaced, and no
   production API added by the patch is imported by the repro. See
   `src/nl_shell/cli.py:56-65,99-113`, `src/nl_shell/repl.py:242-264` and
   `src/nl_shell/gate/__init__.py:199-206`.
3. **Fixture includes the fault — yes.** The fixture passes the literal repro
   command strings and real typed/proposal origins through the pinned walker
   to the production command layer. The fake nonmatching os-release exercises
   explicit named target selection rather than matching by host. The fixture
   does not exclude recursive removal, elevate a fake command, or supply an
   artificial stdin verdict. The scoped positive feed cases exercise actual
   walker-published stdin facts. See `src/nl_shell/gate/rules.py:26-28` and
   `docs/design/specs/policy-gate/v1.md:63-73,112-147`.

The green focused C4 leg ran the live usage test without a skip on the reference
topology. It required 60 executable aliases and 63 alias/scope pairs, then compared
spelling and arity sets in both directions. The inventory independently
regenerated byte-for-byte. The target's managed pre-commit hook passed both
gitleaks checks on the exact staged patch in a worktree-local temporary index
(`.pre-commit-config.yaml:17-34`). Staged diff whitespace validation and comparison
of the standalone test with the patched test also passed.

## Unverified criterion

NEEDS-HUMAN external dependency: local-socket-capable pytest runner — sandbox denies loopback TCP socket creation and Unix socket binding. Full C4 and T3 cannot go green here, even though the focused C4 verdict regression and reference audit ran. Re-run both unchanged wrappers on the provisioned lane with local socket support.

```toml
[[doctor.checks]]
id    = "local-socket-capable pytest runner"
cmd   = '''python3 -c 'import os, socket; a=socket.socket(); a.bind(("127.0.0.1", 0)); b=socket.socket(socket.AF_UNIX); b.bind(bytes(1)+("nl-shell-doctor-"+str(os.getpid())).encode())' '''
hint  = "Run on the reference test host or in a worker that permits loopback TCP and local Unix socket binds."
level = "MISSING"
```

The ordinary T3 run exceeded its outer bound. The same runner's first-failure
diagnostic stopped after 1,432 passes and one skip at
`tests/test_reader.py:287-291`, where creating the existing loopback HTTP
fixture returns `PermissionError: [Errno 1] Operation not permitted`. The C4
first-failure diagnostic with no tests deselected reached 635 passes then failed
at the same operation in `tests/test_teacher_client.py:161,222`. These failures are
before application/model requests and are not replaced with mocks, alternative
tests or a passing gate status. The focused run is supporting evidence, not a
claim that unfiltered C4 or T3 passed.
