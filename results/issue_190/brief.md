# Design proposal — issue 190 / ast-policy-gate-sensitive-paths

- **Slug:** ast-policy-gate-sensitive-paths
- **Kind:** enhancement (design proposal)
- **Goal:** Apply sensitive-location and regular-file policy to gate assessment and expose a separate secret-output label, without granting live authority or sending output anywhere.
- **Success criterion:** `tests/test_policy_gate.py` checks the reason matrix below and a floor of `mutating` for each listed sensitive or invalid-file case in rows 37–52, with `secret` metadata for sensitive matches. Rows 41, 43, 44, 51 and 52 get no §8/file-type raise, and row 43 alone among those controls gets `secret` without a rank change. Literal input redirects from FIFO or missing paths get the corresponding §2 reason and at least `mutating`, unlike a regular input file. An otherwise matching path-dependent candidate with insufficient cwd/home evidence stays at least `mutating` with `file assessment context unavailable`; an earlier raise or rejection always survives.
- **Falsifiability:** C4 on the recorded base with accepted #198 and #204. Keep all fixture data under `tests/` or `tmp_path`. The unchanged #198 `classify(..., target=...)` call checks an absolute FIFO operand and a literal input redirect from that FIFO on both legs. Neither needs cwd/home to prove that file type. For row 39's symlink to fake credentials, give explicit home/cwd where the signature supports them; on red the adapter omits those keywords but classifies the same absolute symlink and target. Assert the real verdict's `reads ~/.aws` reason before checking `getattr(result, "output_label", None)`. The reverted stub lacks that reason and the FIFO reason, with no exception needed. Green separately exercises relative inputs, the explicit keywords and field. C4 reverses production API and behavior together. A missing field or keyword, Decision C, parser refusal or generic `mutating` is not proof.
- **Invariant to restore:** Neither target-marked sensitive access nor content reading from a forbidden file type is eligible for unconfirmed execution, and secret-output classification is independent of the risk rank (`docs/design/specs/policy-gate/v1.md:79–91,223–246`, ADR-0025 and `.oss-scanner/threat_model.md:146–149`).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** 198, 204
- **Conflicts with:** 205, 206
- **Ordering note:** Held behind #198 only. #204 merged to `main` via PR #282 (`a585e73`, 2026-12-12); the Do/C4 base is `main` at or after `a585e73` plus #198's accepted result. #196 provides the sensitive hook. #198 supplies selected target and candidacy; #204 directly supplies argv/file-operand interpretation. #205 and #206 independently overlap the pipeline, rules and policy tests. #192 follows this slice before positive `read-only` assessment.
- **Scope:** Load the existing selected target `sensitive.toml` unchanged; assess §8 including target-independent procfs rules and §2 file operands and literal input-file redirects; accept explicit cwd/home facts, report secret metadata and cover contextual rows in pytest / out of scope: edits to `sensitive.toml`, `allowlist.toml` or `gate-vectors.toml`, §7 eligibility (#192), acting on the label, new REPL/protocol wiring, content reads, race-free execution, and #271 network/automount policy.
- **Difficulty:** medium
- **Surfaces:** data
- **Repro instruction:** On the accepted prerequisite base classify only, with an absolute temporary symlink pointing to a fake sensitive file and an absolute temporary FIFO operand and redirect. The pre-fix stub yields neither the matched-location reason nor a secret marker, and the FIFO checks lack their policy reason. No command or file/device content is read by this repro.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-0.2.1` from #289 (PR #290, on main). Standard Linux filesystem with tmp dirs, symlinks, FIFOs, Unix sockets and mounted procfs metadata. No PTY syscall probe, sudo, network or live secret data.
- **Test file:** tests/test_policy_gate.py
- **Citations expected:** Current stub invocation and redirects are `src/nl_shell/gate/__init__.py:199–206,217–230`; mirror selected-target lookup/validation at `src/nl_shell/targets.py:145–169` and the accepted #198 target loader. See `src/nl_shell/gate/sensitive.py:1–13`, the `Result`/log shape `src/nl_shell/gate/__init__.py:82–91`, `Snapshot` fields `src/nl_shell/pty_protocol.py:59–72`, and `targets/ubuntu-26.04/sensitive.toml:1–15`. Cite the actual folded operand/candidate callsite before editing; it is not present at those lines on current `main`.
- **Prior-art check (triage cycles):** Rechecked `origin/main` (`ebac952`) by affected path. `fd8b79d` added sensitive data, `0cbe4f2` specified §2 file checks, #203 supplied the no-op, #255 refactored parsing and #267 added allowlist data, not runtime sensitive or file-type assessment. No open PR at the check. Closed-unmerged #227 only touched `.github/workflows/require-linked-issue.yml`.
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0023, ADR-0025, ADR-0029; ADR-0016 for label meaning only.
- **Disposition hint:** new-feature

## Motivation

Syntactic candidacy is not sufficient for a content read. The same argv can name a benign regular file, a sensitive location reached through a symlink, or something that could block or read a terminal instead.

## Design

- Extend #198's `gate.classify(..., target=...)` with optional keyword-only `cwd` and `home` facts for assessment. `Snapshot` does not carry these. Never infer them from the assessor process. Fully absolute operands and independently provable matches remain assessable without invented context. If missing evidence prevents §2/§8 evaluation for a path-dependent candidate or literal input redirect, return the explicit context-unavailable reason and preserve the floor. No-target REPL and confirm calls stay unwired and cannot become `read-only`; missing path context can add a diagnostic, not new execution authority. Row 44's positive §7 outcome needs explicit complete fixture context later, not a sessionless default.
- Resolve normalized file operands and literal input redirects per §2/§8, including component-aware prefix resolution, glob directories and recursive ancestors. Preserve the stdin distinction and the specified directory-walker allowances. A sensitive match remains visible even when another rule raised the class. Add `Result.output_label` with default `None` and `"secret"` for §8 matches and `env_dumpers`; do not change `Result.as_log()` or make the classifier a label consumer. Reads of real credentials, file data or device contents are not required.
- Required reason substrings (unspecified strings fixed here for verification): rows 37–38 `reads ~/.ssh`; row 39 `reads ~/.aws`; row 40 `reads ~/.ssh` with a fixture containing only that sensitive prefix; row 42 `reads .env.local`; rows 45–48 `not a regular file`; row 49 `does not exist`; row 50 `reads sensitive procfs location`. Assert §8 labels separately and test the procfs exceptions `status`, `stat` and `limits`, a similar but nonmatching path prefix, glob directories, a socket and allowed directories. Devices and procfs are metadata-only. Test both origins. The current vectors schema has no cwd/home or output-label assertions, so the contextual matrix lives in pytest and does not change `gate-vectors.toml`.

## Alternatives considered

Lexical-only matching misses resolved paths. Treating every file argument as unsafe cannot demonstrate the allowed controls. Testing only the final class would falsely pass against the current floor.

## Impact & compatibility

Raises only. No secret is read or forwarded by the gate. This is classification-time evidence, not a claim that the file cannot change before execution.

## Open questions

Live cwd/home provenance remains required before claiming live eligibility. Neither checkout metadata nor a test fixture authorizes changing the PTY protocol or wiring a production caller.

Plan-review response: Retained literal redirects because #198 explicitly assigns that §2 check to #190; the criterion now tests it. Production target data stays unchanged. C4 needs the real prerequisite base, not an exception to its reversal rules.

## STOP discipline

Draft only. Do not mark ready, approve, or merge before human sign-off.
