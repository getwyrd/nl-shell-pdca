# Design proposal — issue 13 / sudo-passthrough-state-machine

- **Slug:** sudo-passthrough-state-machine
- **Kind:** enhancement (design proposal)
- **Goal:** Keep sudo authentication on the PTY and out of every observation or persistence path while a confirmed privileged command runs.
- **Success criterion:** In unmarked pytest, `tests/test_sudo_passthrough.py` drives `tests/fakes/sudo` on an isolated PTY. With confirmed privileged authority bound to the exact command, normal sudo authentication and a same-session typed `sudo -v` case recognise the expected prompt, forward a fake password with echo off and reach authenticated `D`. The terminal mirrors the prompt and feedback, but neither those bytes nor the password enter capture, state, history, log inputs, `:context` or the recording backend's messages. Wrong prompt, non-privileged/rejected verdict and approval for different text do not activate sudo passthrough. Harmless output before the prompt, beginning on the next safe post-authentication line per clarified §6.1, and from a subsequent ordinary command remains observable. A generic input-forwarding case still stops capture at the first key.
- **Falsifiability:** Under plain C4 pytest, use a real Bash child and the `os.openpty()` stand-in. For the binding red assertion, keep the same unprivileged fixture and terminal input/mirror, and drive the prompt on the reverted tree with the existing `Session.run(command, terminal=...)` signature. Provide the fixture with a test-only prompt on that baseline where no session prompt is exported. Wait until it is visible on the terminal before typing the sentinel, then observe that it incorrectly remains in `CommandResult.output` despite generic capture stopping at the first key. Keep this assertion executable without the new handoff API and do not count an import or signature error as red. On green, source prompt and authority via the intended session boundary and verify that EOF/interruption/timeout restore terminal ownership without treating printed text as `D`.
- **Invariant to restore:** Only privileged authority confirmed for the exact command and the corresponding recognised authentication prompt open sudo passthrough. Credentials and the protected output span are terminal-only across forwarding, capture, state, history, logging and model inputs. Normal completion comes only from the trusted `D` record. Neither a per-module filter nor prompt text alone can establish this property. Sources: ADR-0014, ADR-0015 decisions 1–4 (`docs/design/adr/0015-sudo-handling-v2.md:41-56`), and `.oss-scanner/threat_model.md:121-125,325-333,341-347`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0014, ADR-0015 (supersedes ADR-0006).
- **Depends on:** 24
- **Conflicts with:** 119, 191
- **Ordering note:** #24 is open, has no resolved prerequisite bundle in this run and owns the exact sudo-rs/PAM prompt and feedback observations. #65, #66, #73 and #16 are complete. The test supplies authority at the session boundary. Production privilege classification is #197 and live orchestration is #78, neither is produced here. #18 builds on this session result. #119 and #191 independently edit the threat model.
- **Repro instruction:** At `262c116`, use the existing terminal ownership test setup to let the fake prompt before writing any keystroke. Compare the terminal mirror and `Session.run(...).output`. Do not run real sudo.
- **Scope:** The ADR-0015 decisions 1–4 authentication lifecycle, confirmation binding, per-session prompt identity and protected capture/state boundaries, with the fake sudo-rs fixture, a narrow clarification to draft PTY protocol v1 §6.1, and threat-model text limited to the changed boundary. Out of scope: privilege classification (#197), live orchestration (#78), real sudo-rs VM tests (#75), a session logger (#18), history retrieval, full-duration typed root-shell passthrough (ADR-0015 decision 5), and credential-cache housekeeping and warm-confirm policy (decision 6). No automatic `sudo -v`.
- **Difficulty:** high
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`. Use the existing Linux/Bash ≥5.1 PTY test environment and fake sudo only; no VM, root, or live authentication.
- **Test file:** tests/test_sudo_passthrough.py
- **Citations expected:** Start at `src/nl_shell/session.py:436-453,920-933,1105-1124` and follow raw terminal ownership and capture in `src/nl_shell/session_terminal.py:215-220,242-267,425-442` and `tests/test_session_terminal.py:607-623`. Use the confirmation peer `src/nl_shell/confirm.py:65-82` and the public verdict `src/nl_shell/gate/__init__.py:82-91`. The stub at `src/nl_shell/gate/rules.py:1-7,26-28` shows why the positive test supplies rather than discovers the privilege verdict. Follow the downstream example in `src/nl_shell/repl.py:168-183` and `src/nl_shell/backend.py:51-60`, and the fixture isolation in `tests/conftest.py:36-70`. Reconcile `docs/design/specs/pty-protocol/v1.md:449-475` with `docs/design/adr/0015-sudo-handling-v2.md:41-56`.
- **Prior-art check (triage cycles):** Merged path history through `262c116`: `5998858` added generic raw terminal ownership and already stops capture after a forwarded byte, `90f5a06`/`53c8d8f` preserve lifecycle boundaries, and `262c116` added gate-bound confirmation. No sudo-specific session transition, prompt export or fake fixture is on this base. Rechecked the GitHub all-state PR file list: the only unmerged PR, closed #227, changes only `.github/workflows/require-linked-issue.yml`.
- **Disposition hint:** new-feature

## Motivation

Raw input already goes directly to a running command. That alone does not distinguish an authenticated prompt, remove what sudo printed before the first key, or tell downstream consumers which span was protected.

## Design

Follow ADR-0015 decisions 1–4. The per-session sudo prompt and the PAM variants for `su` and `pkexec` are part of the decision #13 implements (ADR lines 81–87), and must match #24's observed fixture data. A so-called verdict is not itself evidence that a command was approved. The trusted caller supplies the non-rejected public `gate.Result` class `privileged` and approval for precisely the final command; edited text needs a new gate and approval result bound to that text. Only the test substitutes the decision at this boundary, using an explicit `gate.Result` and the same exact-command binding the caller must use. No authority may come from the backend, display or PTY text, or the diagnostic helper `failure_classes.is_privileged`. This is a session-boundary test, not a claim that today's REPL can classify and run sudo.

The maintainer chose to keep ADR-0015 decision 4 and review a sudo-only clarification of the draft PTY spec. The generic stop-on-forwarding rule remains intact. For authenticated sudo handling only, the protected prompt and feedback line is irrevocably excluded, and capture may resume from the next demonstrably safe post-authentication line or at completion. No protected bytes may be replayed. A further protected prompt or ambiguous authentication boundary must not reopen capture. This capture rule does not end passthrough: normal exit from the privileged lifecycle still requires authenticated `D`. Tie the clarification to positive controls for permitted capture and negative controls for forwarded input and the protected span.

The fixture runs unprivileged, reads only the known sentinel with echo off and exposes success without reflecting it. Parameterize the positive prompt check with the `sudo`, `su` and `pkexec` observations from #24, and check that another ordinary command in the same PTY restores normal capture. Select only fixtures ahead of the autouse privilege guards without making host sudo-family commands reachable. Exercise real captured data at the state and prompt consumers, with a harmless positive control visible in `:context` and the backend messages. Check real isolated shell history and the data that the future session logger and history reader can receive. Do not count “no log file exists” as proof. #18 owns verification at the eventual JSONL file boundary.

## Alternatives considered

Generic raw mode alone leaves the prompt in the captured prefix. Prompt-text matching alone lacks the confirmed privilege decision. Waiting for the reference VM would make the only regression opt-in; the VM remains a separate validation of the real sudo-rs program.

## Impact & compatibility

No sudoers changes, new packages or gate exemptions. The terminal still shows authentication as usual. The session reports the passthrough fact and only safe capture to callers; update the threat-model coverage accordingly.

## Open questions

**Plan block — do not dispatch until #24 delivers fixture data on the build and C4 base.** The current §6.1 text is not the final contract for this slice. Review the scoped draft-spec clarification and its conformance evidence together at Check. If #24 cannot support a safe distinction between protected and post-authentication output, return to Plan rather than broadening the exception.

Read “include `sudo -v` once per session” as one user-issued verification case in the scripted session, consistent with ADR-0015's typed case and the tracker limiting #13 to the state machine. #109 delivered the decision-6 specification, not the runtime producer. Housekeeping and warmth tracking, and full root-shell passthrough, require separate implementation ownership. No owner is inferred here.

## STOP discipline

Draft only until human Check sign-off.

Plan-review response: Made test-only authority injection and the behavioural red explicit, incorporated the approved sudo-only spec clarification, and retained the #24 hold.
