# Design proposal — issue 18 / jsonl-session-log

- **Slug:** jsonl-session-log
- **Kind:** enhancement (design proposal)
- **Goal:** Record completed REPL turns in a private, parseable session-log/v1 JSONL file without retaining credentials or secret output.
- **Success criterion:** On the completed-turn producer base, unmarked `tests/test_session_log.py` drives the real REPL and an isolated Bash session under a temporary XDG state directory. It parses exactly one v1 object per completed turn, including ran, edited and declined cases, verifies final text and gate/decision against the turn, and verifies sequence/exit/pipestatus against the real `D` for commands that ran. It checks per-item labels and aggregate taint, confirm timing and warm/cold values from the actual confirmation, the no-confirm/no-run cases below, directory `0700` and file `0600` at creation, and a separate file for the next session. The completed fake-sudo turn has `passthrough: true` with no password or protected span, and the secret-labelled turn has `secret_output: true` with no corresponding context item. A retained benign control remains in the JSONL, and raw capture and known scrubbed secret sentinels occur nowhere in it.
- **Falsifiability:** C4 keeps the unmarked test but removes only this bundle's changes, leaving the completed-turn, capture, classification and scrub producers on the same base. Drive the existing `Repl.run` entrypoint and walk the real temporary XDG state directory, with no collection-time import of a new writer. On that reverted base a real completed turn must end without the expected record, failing a disk assertion. Exercise #13's fake sudo, the recording backend, #20's known scrub case and the real secret-label path. Do not count the missing file on today's stub REPL as a reproduction of the full criterion. Current main cannot exercise the turn records at all and the full producer base has not been assembled.
- **Invariant to restore:** Persist only completed turn data and model context approved for storage, and never persist forwarded keystrokes or secret output. D is the sole source of exit information and versioned readers get one object per line. Sources: `docs/design/specs/session-log/v1.md:25-73`, ADR-0014, ADR-0016 decision 4, ADR-0025 decision 3, and `.oss-scanner/threat_model.md:121-125,209-214,341-359`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0014, ADR-0015, ADR-0016, ADR-0020, ADR-0025.
- **Depends on:** 13, 11, 20, 78, 190, 197
- **Conflicts with:** 119, 191
- **Ordering note:** #13 supplies the passthrough metadata and fixture, #11 supplies labelled context, #20 owns the scrub rules, #78 supplies completed-turn execution, #190 supplies sensitive-location facts, and #197 supplies real privileged gate verdicts. Only #13 is in this batch. The local #197 bundle says COMPLETE, but #197 is still open and the target's command layer is still a stub. Verify #197's actual change on the build and C4 base before counting it. #119 overlaps on REPL integration and threat-model text, and #191 overlaps on the threat model. #121 consumes the log for restart events later and is not a prerequisite.
- **Repro instruction:** On the prerequisite base, run and confirm a known command in the scripted REPL with a recording backend and isolated `XDG_STATE_HOME`. Verify that the command actually gets its `D` before checking the missing JSONL on the reverted tree. At `262c116` both direct typed branches still return the placeholder, so the first part of this repro is currently blocked.
- **Scope:** v1 record construction, private per-session persistence, and consumption of real completed-turn facts. Limit threat-model changes to the now-implemented disk boundary and its verified modes and exclusions. Out of scope: restart-event emission or a dedicated restart API (#121), retention/history retrieval, gate and turn execution (#78), authentication (#13), scrub policy (#20), sensitive-path detection (#190), and credential cache management. Terminal output is not a diagnostic fallback.
- **Difficulty:** high
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope` for the real Linux/Bash PTY conformance case using #13's fake sudo. No VM, real credentials or live model.
- **Test file:** tests/test_session_log.py
- **Citations expected:** Follow the scripted REPL and prompt composition in `src/nl_shell/repl.py:127-175` and `src/nl_shell/backend.py:51-60`. Use `src/nl_shell/gate/__init__.py:82-91` for gate log serialisation and `src/nl_shell/session.py:436-453,1105-1124` for `D` data, rather than recreating either shape. Verify and cite the actual completed-turn, confirm, cache, label and scrub producers before dispatch. See `docs/design/specs/session-log/v1.md:33-73`, `docs/design/adr/0025-sensitive-paths.md:36-41` and the explicit deferral of restart records to #121 at `docs/design/specs/pty-protocol/v1.md:432-439`.
- **Prior-art check (triage cycles):** Merged path history through `262c116`: `821e6e4` builds prompt inputs and exposes `:context`, the session core supplies structured `D` results, and the public gate already supplies the log shape. `b4f1e5b`, `fd8b79d`, `d80720a` and `8e4f4e3` are specification work, not the runtime producers. No session JSONL writer is present. Rechecked the GitHub all-state PR file list: the only unmerged PR, closed #227, changes only `.github/workflows/require-linked-issue.yml`.
- **Disposition hint:** new-feature

## Motivation

History and diagnostics need a trustworthy record of what was decided and what Bash actually ran. Keeping a terminal transcript would expose data that v1 deliberately excludes.

## Design

Use the draft v1 schema without changing field types. For a turn with no command run, `seq`, `exit` and `final` are null, `pipestatus` is empty, and `final_by_user` is false. When no confirm was shown, `sudo_cache_warm` is false because no shown confirm observed a warm cache, and `confirm_ms` is null. A shown confirm records the actual state and elapsed time even if the command is declined. `passthrough` and `secret_output` are false when those events did not happen, not when producer facts are missing. Omit optional `event` from ordinary turn records. Do not emit a record while sudo passthrough is active. Labelled-secret output is terminal-only.

Use completed-turn facts and the scrub policy before persistence. Context holds only the truncated and scrubbed items used for the turn. Preserve authorised final command text per v1 and exclude typed-ahead terminal bytes. Verify permissions at creation under a permissive test umask and use a known retained value so empty output cannot pass the exclusions test.

## Alternatives considered

Deriving exit status from visible text breaks the control-channel contract. Writing a terminal transcript and scrubbing it later would persist precisely the data the design excludes before that later step can run.

## Impact & compatibility

This introduces a private state file under `$XDG_STATE_HOME/nl-shell/sessions/`. Update the threat model to describe that concrete boundary: the modes and exclusions exercised by `tests/test_session_log.py`, not unimplemented history or event handling. Do not rename fields or add a format migration.

## Open questions

**Plan block — do not dispatch.** Resolve the declared dependencies and verify that the build and C4 base exposes every fact. #190 owns sensitive matching, but marking and propagating secret output must be verified at the #11/#78 boundary. #109 specified the warm policy and #113 specified confirm levels/timing metadata. Neither is evidence of a shipped producer. Identify and confirm ownership for real cache state at confirmation and elapsed confirmation time, and make those producer changes available on the base, before dispatch. Do not guess data or replace the integration with a writer-only test without human scope approval.

## STOP discipline

Draft only until human Check sign-off.

Plan-review response: Kept the real turn-to-disk contract, clarified field semantics and missing producers, and deferred restart emission to its existing owner, #121.
