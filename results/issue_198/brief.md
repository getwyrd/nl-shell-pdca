# Design proposal — issue 198 / ast-policy-gate-allowlist

- **Slug:** ast-policy-gate-allowlist
- **Kind:** enhancement (design proposal)
- **Goal:** Assess read-only candidacy against the active target's reviewed allowlist using the command engine's argv grammar, while leaving authorization fail-closed.
- **Success criterion:** `tests/test_gate_allowlist.py` shows that a full selected-target `ls -la` fixture match gives `mutating` with `live-session resolution not implemented` and without `not allowlisted`, while each named shape denial identifies its argument or count. Bare and explicit-stdin `cat` at the terminal get `reads the terminal`, unlike the file, downstream-pipe and redirected controls. Mixed file/explicit-stdin at the terminal is not a candidate and reports the stdin reason. Matching `cat` with a literal here-doc or here-string does not get `here-input to non-allowlisted command`; `foo <<<x` does and is at least `mutating`. Missing, malformed, other-target, cwd and environment policy cannot create candidacy. No `read-only` result, masked higher verdict, or lost rejection is accepted.
- **Falsifiability:** Ordinary C4 pytest on the recorded base containing accepted #204 and its #280 parser pin. Keep fixture TOML under `tests/`. On that base `classify` already takes the keyword `target_id`, and a call without it fails into Decision C before parsing (`src/nl_shell/gate/__init__.py:138–149`, `src/nl_shell/gate/rules.py:218–225`), so no anchor relies on a no-target call. The here-input anchor calls `classify("foo <<<x", target_id="ubuntu-26.04")` on both legs and asserts the new §2 reason; on the base it returns `mutating` with `not allowlisted` and without that reason. For fixture `ls -la` and bare `cat`, a test adapter inspects the signature: on red it calls `classify(..., target_id="ubuntu-26.04")`, which must return an actual verdict without the live-stub or terminal reason respectively; on green it passes the fixture through the new explicit `target` keyword. Separate green assertions require the explicit `target` API. A missing keyword, missing fixture, collection failure or Decision C is not behavior evidence. Confirm folded #204 actually accepts these benign inputs before claiming red.
- **Invariant to restore:** An invocation is only a candidate when its complete argv fits reviewed policy for the selected target and every preceding rule permits it. Untrusted policy is never live authority, and an allowlist match never lowers the gate's highest result (`docs/design/specs/policy-gate/v1.md:53–77,149–164`, `.oss-scanner/threat_model.md:110–126`).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** 204
- **Conflicts with:** 205, 206
- **Ordering note:** Unblocked. #204 merged to `main` via PR #282 (`a585e73`, 2026-12-12), together with its #280 parser pin, since raised to bashwalker 0.2.1 by #289 (PR #290, `a9af7af`), so the Do/C4 base is `main` at or after `a9af7af`; no prerequisite fold is needed. Use #204's merged argv grammar on the real Do/C4 base, not a second scanner. #205 and #206 independently overlap gate dispatch/rules and tests or vectors. #190 and #192 consume this slice's candidate/argument facts. A tracker issue or draft by itself does not put code on the base.
- **Scope:** Explicit selected `Target` input for assessment, §6 file loading and candidacy, §2 terminal reads and both the here-input rule and its exception, tests/vectors 19–20 and assessment-only threat-model exercise text / out of scope: CLI/REPL/confirm wiring, new authority or installed-policy ownership verification, widening reviewed data, versioned target-conformance reconciliation (#12), §2 file types or §8 (#190), §7 eligibility (#192), and NFS/autofs (#271).
- **Difficulty:** medium
- **Surfaces:** data
- **Repro instruction:** On the accepted #204 base classify, with `target_id="ubuntu-26.04"`, fixture `ls -la`, bare `cat` and non-allowlisted `foo <<<x` without executing them. Each returns `mutating` with `not allowlisted`; the new live-stub, terminal and here-input reason assertions, respectively, must fail. `ebac952` still has the command stub and is not the behavior baseline.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-0.2.1` from #289 (PR #290, on main). No pin change here.
- **Test file:** tests/test_gate_allowlist.py
- **Citations expected:** Mirror the validated target-id/folder and TOML loading boundary at `src/nl_shell/targets.py:145–169`, and take the `Target` from existing `Selection.target` (`:268–277`). `src/nl_shell/gate/__init__.py:147,199–206` is the current public signature and command-to-live seam, not a citation for #204's future argv API. See stub `src/nl_shell/gate/live.py:12–19`, assessment-only fallback `src/nl_shell/repl.py:242–264`, and reviewed input `targets/ubuntu-26.04/allowlist.toml:27–38,53–57,225–240`. Cite the actual #204 argv and input facts on the accepted base before editing.
- **Prior-art check (triage cycles):** Rechecked `origin/main` (`ebac952`) by path across the gate, allowlist, vectors, tests, spec and threat model. #203 supplied stubs, #255 moved the parser, and #267 supplied reviewed data and its data test, not a runtime matcher. No open PR at the check. Closed-unmerged #227 touched only `.github/workflows/require-linked-issue.yml`, outside this slice.
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** new-feature

## Motivation

The checked-in allowlist is data, not classification. The gate can neither explain why a particular argument shape is outside policy nor distinguish an approved stdin reader consuming a pipe from one waiting for keyboard input. This slice proves candidacy without turning off confirmation.

## Design

- Add optional keyword-only `target: Target | None = None` to `gate.classify`, beside the existing `target_id` keyword, not in place of it: `target_id` callers keep their current behavior. Existing no-target callers get no allowlist candidates and retain no execution authority. No global selection, cwd or environment fallback. Load only `allowlist.toml` inside the supplied validated target folder, with absence equivalent to empty policy and unreadable, malformed or escaping data unable to confer candidacy. Test file/folder containment without claiming root ownership was verified. The installed trust verifier remains a prerequisite to real live authority under #12, not an implicit second implementation in #198 or #192.
- Check flags, value options, subcommands, operand limits and stdin using #204's normalized argument facts, including clusters/attached values, long equals and end-of-options. Reasons name the offending argument or operand count. Decision A stops at ordinary allowlisted operands. §2 adds at least `mutating` with `here-input to non-allowlisted command` for an applicable here-doc/string without a full allowlist match, as well as the exemption when there is a match. Neither input rule can erase a stronger outcome. Treat the reviewed stdin aliases as stdin, not file evidence. For mixed real-file/explicit-stdin at the terminal, retain the conservative no-candidacy result required by the shipped target data, with a specific stdin reason. Do not claim §2's literal no-file predicate is amended or that ordinary file input is terminal input.
- Exercise the shipped `ls` entry with its reviewed flags, e.g. `ls -a`, and shipped `cat`. The seeded `ls -la` example, unshipped entries and explicitly broader grammar examples belong in a fixture, not in production policy. Cover option/subcommand/operand denials for `ls`, `apt`, `sort`, `grep`, `xxd`, `uniq` and `man` with harmless option values and temp paths. Include `which`/`man` ordinary operand controls, bare and explicit-stdin `cat`, leading versus downstream pipeline `cat`, an actual fixture file, an input redirect, a here-doc and here-string, a non-allowlisted consumer, and an already raised command. Assert class and specific reason (or its absence) and reject generic `could not class` as evidence. Include absent/malformed selected policy and cwd/environment non-authority. No source under classification is run.
- Encode rows 19–20 with the shipped target when the vector caller explicitly supplies that target. Row 12 is fixture pytest evidence only: shipped `sort` is absent, so a class-only vector would pass for the wrong reason on red. Keep stub-only assertions separate from the durable candidacy and terminal coverage. C4 retains test fixtures and runs both added and modified pytest files from the diff.

## Alternatives considered

A duplicated argv parser would let the rules layer and candidate matcher disagree on the same invocation. Test-only production entries would quietly broaden reviewed policy. Reuse the grammar, keep deliberate fixture/production distinctions, and leave the authority boundary closed.

## Impact & compatibility

No broadened production allowlist or production wiring. The deliberate shipped narrower shapes for rows 1, 2, 3, 5, 6, 28, 41 and 52, and the `cd` question, remain open under #12 for versioned spec/vector reconciliation. A fixture result does not clear that debt. Describe only executed assessment checks in the threat model.

## Open questions

Confirm at human sign-off that #12 owns the installed-policy verification and versioned conformance reconciliation, including whether to amend §2's mixed real-file/explicit-stdin wording. This slice keeps the documented conservative result without changing the spec. #271 remains outside it.

Plan-review response: The repo move is verified by INTEGRATION §2, `origin`, and merged PR #208. The hold was lifted once #204 reached `main` (`a585e73`). Neither wiring nor authority nor outstanding Ubuntu conformance is inferred from this matcher.

Re-plan (nl-shell-pdca#72): the earlier Do attempt (`build-notes.md`) showed that the bare-call anchor cannot reach behavior on the post-#204 base, because a call without a target is Decision C. The anchors now pass the existing `target_id` keyword, and `target` is added beside it. Verified on nl-shell `main` `56a981f`: `classify("foo <<<x")` is `privileged` (Decision C); with `target_id="ubuntu-26.04"`, `foo <<<x`, `ls -la` and `cat` are each `mutating`.

## STOP discipline

Draft only. Do not mark ready, approve, or merge before human sign-off.
