# Issue #204 build notes

**Status: portable regression proved. The full success criterion is not verified.**
The patch targets `origin/main` (`0085a2d`). The harness worktree was at the folded
`69aeda5`; both resolved to tree `7479be00f6ad7efaa233013750af117d964acb09`.
No branch, commit, push or PR was created.

## Why this change

Citations in the first column are against the target base. New files are cited
against the base rule or callsite they implement, rather than fictitious base
line numbers.

| Target base | Change and rationale |
| --- | --- |
| `src/nl_shell/gate/rules.py:1-8,26-28`; `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`; `pyproject.toml:16-23` | Replace the unconditional stub with a bounded interpreter for reviewed option arities and effects. The walker still owns word, redirect and stdin facts. Do not split runner text, decode an option locally, or resolve an executable against a live filesystem. |
| `src/nl_shell/gate/__init__.py:143-156,199-206`; `src/nl_shell/targets.py:27-28,145-169`; `docs/design/adr/0023-os-targets.md:35-54` | Add keyword-only `target_id`, resolve its command file inside the validated target directory and feed the result into the existing tally. Missing and invalid policies take decision C. Preserve the shell checks and model-label order. |
| `src/nl_shell/cli.py:56-65,99-113`; `src/nl_shell/repl.py:147-199,242-264,311-339`; `src/nl_shell/confirm.py:41-46,65-87` | Pass the same CLI target used for prompts to both REPL startup paths and then to assessments. Standalone confirmation uses its supplied ID. The injected `Classifier` and REPL callback still take the original arguments. No assessment confers execution authority. |
| `docs/design/specs/policy-gate/v1.md:101-147,255-301`; `targets/ubuntu-26.04/gate-vectors.toml:1-49,73-79` | Put reviewed command declarations in target data. In particular, keep the alternatives aliases conservative about option boundaries, distinguish sudo-rs from sudo.ws, recognize the find terminator only in its declared action context, and retain protective floors under indeterminate find and env argv. Add command-owned vectors. Retain the published §4 list, including the still-open live file-truncation rule. |
| `docs/design/specs/policy-gate/v1.md:112-147`; `docs/design/adr/0023-os-targets.md:35-54` | Harvest the target's package section, login-shell, executable mode, capability and alias facts into `inventory.toml`. Cargo's executable directory is part of inventory, not part of the gate's conservative system-directory set. Audit live help in pytest separately. |
| `.oss-scanner/threat_model.md:121-135,227-232`; `docs/design/specs/policy-gate/v1.md:196-245` | Replace the command-stub statement, distinguish the live-session and sensitive-location gaps, and document why the walker-unknown typed pager case does not prove a pipe into the dynamic recipient. |
| `tests/test_targets.py:139-168`; `tests/test_backend.py:135,237-239,430,583-594,619`; `tests/test_teacher_endpoint.py:86-95,217-224`; `tests/test_turn_pipeline.py:126,384,403-416,441` | Drive the real CLI and assessment seam with unchanged kwargs in the public regression. Give other synthetic-target tests local reviewed-schema test data or pin their REPLs to the shipped ID. |
| `tests/test_policy_gate.py:56-57,140-230,717-768,819-875`; `tests/test_gate_words.py:29-76`; `tests/test_repl.py:35,178`; `tests/test_agent_loop.py:150-155`; `tests/test_teacher_client.py:737`; `tests/test_charsafety.py:71`; `tests/test_input_modes.py:79,164` | Migrate direct gate calls and REPLs. Where the old exact class represented only the stub floor, update it to the composited class, while retaining the existing shell reason and rejection assertions except where §5 adds rejection. Do not touch the unrelated failure classifier. |

## Refutation and observed evidence

- **(a) Genuine red — yes for the shipped portable regression.** The configured C4
  wrapper ran 377 portable cases successfully, reversed production, and reran the
  same selection. There were 373 failures, four passes and no collection or setup
  errors. Every `test_public_stub_verdicts` case failed on the class assertion
  after reversal (`recursive-removal`, `ordinary-elevation`,
  `forbidden-proposal`, `forbidden-typed`), reporting the original
  `mutating`, “not allowlisted”, nonrejected verdict. See the production
  baseline at `src/nl_shell/gate/rules.py:26-28` and the run at
  `.pdca-c4-portable.log:3713-3716,4086-4088` in the worktree.
- **(b) Production path — yes.** The seam captures
  `Repl._assess(...).assessment.verdict` from the real REPL that the real
  assessment-only CLI constructs. Only input, output and the detected OS are
  scripted. The same shipped target is explicitly requested before and after
  reversal. Neither a classifier nor a signature probe stands in for production
  (`tests/test_targets.py:139-168`, `src/nl_shell/cli.py:99-105`,
  `src/nl_shell/repl.py:242-264`).
- **(c) Fixture contains the fault — yes for those public cases.** The source
  strings contain the recursive option, elevation command word and forbidden
  stdin option, and the latter is evaluated for both origins. The nonmatching
  os-release is deliberate. No classifier source string is executed. Companion
  cases isolate the carry-forward operand, option and stdin boundary changes
  (`docs/design/specs/policy-gate/v1.md:112-147`). The live usage fixture is
  deliberately separate and does not count as live evidence.

I ruled out re-lexing nonliteral find words, treating an option-looking word as a
sudo host/user value, and interpreting env/watch payloads. Each would turn missing
evidence into a claim about a shell/argv boundary
(`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`). In the usage
audit, successful help is authoritative. The sudo usage excerpts exercise the
single-space timeout row, attached-value short/long groups, the `-h` forms and the
bare terminator, but never supply observations to the live test. The live test
also records missing alias/scope evidence and compares the scopes it could
observe. It does not mark incomplete coverage green
(`docs/design/specs/policy-gate/v1.md:112-147,255-301`).

The actual configured secret-guard pre-commit hook passed against the final
patch's staged blobs in an isolated index. Cache initialization first hit the
sandbox's DNS restriction. The approved pinned repository and built executable
were already cached at the exact revision in `.pre-commit-config.yaml:23-38`.
I copied that cache into the worktree and reran the unchanged hook. The target
does not configure a formatter in `.pre-commit-config.yaml:14-38`. All changed
Python files parsed on 3.12 (`pyproject.toml:12-23`), and the patch passed staged
whitespace and reverse-apply checks.

## Unverified criterion and reference-lane handoff

The ordinary C4 run failed on the green leg (52 failures, 1,145 passes and one
skip in the unfiltered run before the final portable additions). That failure
includes the live audit and socket-bound teacher tests, not the four public
regressions. The final targeted runtime selection (command, policy, character
safety, input modes, backend, targets, turn pipeline and mixed-script tests,
excluding only the reference live audit within that selection) passed 911 tests.
The unfiltered T3 wrapper timed out at 110 seconds after reporting failures in
progress, so it did not provide a complete suite result. A targeted live run selected the reference Ubuntu topology and
**failed without skipping**. Available probes reconciled, but the result is
incomplete. Sudo/sudoedit could not emit help under `NoNewPrivs: 1`. Both CIFS
aliases reported that they were not running setuid root, and `chage` and
`gpasswd` could not open the audit interface. The live test still needs
reviewed package/interface evidence for `dbus-daemon-launch-helper`,
`mtr-packet`, `pam_extrausers_chkpwd`, `pppd`, `unix_chkpwd` and `utempter`;
no successful live help or package record was invented for those entries.
This is also an outstanding implementation/evidence gap, not merely an
environmental excuse. Equality for sudo variants and CIFS remains unverified
(`docs/design/specs/policy-gate/v1.md:112-147`,
`tests/test_teacher_client.py:161,222`, and the worktree
`.pdca-live.log:4-8`).

NEEDS-HUMAN external dependency: reference-setid-help — the sandbox blocks genuine installed sudo/CIFS usage and the audit interface needed by chage/gpasswd, so complete live option and arity evidence could not be produced

```toml
[[doctor.checks]]
id    = "reference-setid-help"
cmd   = "awk '/^NoNewPrivs:/ { ok=($2==0) } END { exit !ok }' /proc/self/status && /usr/bin/sudo.ws --help >/dev/null 2>&1 && /usr/bin/sudo-rs --help >/dev/null 2>&1 && /usr/sbin/mount.cifs --help 2>&1 | grep -q '^Options:'"
hint  = "Run on the provisioned Ubuntu 26.04.1 lane with intact package ownership, normal set-ID help behavior and an available audit interface."
level = "MISSING"
```

NEEDS-HUMAN external dependency: local-socket-tests — sandbox permission errors on local TCP and UNIX endpoints prevented full C4/T3 verification of the existing teacher integration tests

```toml
[[doctor.checks]]
id    = "local-socket-tests"
cmd   = "python3 -c 'import socket; s=socket.socket(); s.bind((\"127.0.0.1\",0)); u=socket.socket(socket.AF_UNIX); u.bind(\"\\0nl-shell-doctor\")'"
hint  = "Provide a reference runner that allows loopback TCP and local AF_UNIX sockets."
level = "MISSING"
```

On the reference lane, finish gathering the missing, version-matched package usage
records, then let the configured `engine/scripts/run-verify.sh` and
`engine/scripts/run-suite.sh` run unfiltered with the prepared worktree. Confirm
`test_reference_live_usage` ran with no skip and that the ordinary C4 log contains
the four named public failures on the reverted leg. Regenerate the inventory with
`python3 scripts/harvest_inventory.py` and compare it to the shipped target file
(`docs/design/adr/0023-os-targets.md:35-54`). Do not treat the portable subset as
the full acceptance result.
