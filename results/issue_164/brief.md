# Brief — issue 164 / altscreen-ignore-lone-9b

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.

- **Slug:** altscreen-ignore-lone-9b
- **Defect:** The capture filter reads a lone byte `0x9b` (one that is not part of a UTF-8 character) as the 8-bit CSI. UTF-8 terminals decode that byte as U+FFFD and do nothing. So output can fake a reset: capture resumes while the real terminal is still on the alternate screen. On `main`, `_AltScreen` fed `b"\x1b[?1049hS"` then `b"A\x9b?1049lLEAK"` returns `b"LEAK"` with `mode=None`. [Issue #164](https://github.com/getwyrd/nl-shell/issues/164).
- **Success criterion:** In `tests/test_session_terminal.py`, for each input fed whole and one byte at a time: (1) after `ESC [?1049h`, a `?1049l` introduced by a lone `0x9b` leaves the mode at 1049 and captures nothing, for a `0x9b` after ASCII, after a finished UTF-8 character (`C3 A9 9B`), after `F5` and after `C0`; a following real `ESC [?1049l` then resumes capture. (2) On the main screen a lone `0x9b` before `?47h` does not stop capture, and all its bytes are kept in the capture unchanged. None is held back: `filter(b"A\x9b?47")`, `filter(b"A\x9b?")` and `filter(b"A\x9b")` each return their whole input from that call, before any `flush()`. (3) `C2 9B` (U+009B in UTF-8) still works as CSI for set and reset, also when split between reads. (4) `C3 9B`, `D1 9B` and `E2 80 9B` stay plain text.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs; confirmed at Plan. The leak above returns `b"LEAK"`, the `F5` form does too, and `A\x9b?47hHIDDEN` returns only `b"A"`. So do the three unfinished inputs in (2). `_AltScreen` exists on `main`, so the red leg imports. Parts (3) and (4) pass on `main` by design and guard against overreach.
- **Invariant to restore:** Only a byte sequence that a UTF-8 terminal itself acts on changes the capture filter's alternate-screen mode (`_AltScreen.mode`). This is about how bytes are read. It does not promise that filter and terminal always agree: a reset lost from a full mirror queue (`src/nl_shell/session_terminal.py:363-367`) still reaches the capture. Source: pty-protocol v1 §6.2 (capture resumes only on the reset of the same mode); ADR-0014 Decision 4.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** No prerequisite. #163 depends on this one because its output filter must agree on what counts as an 8-bit control. #176 edits the same test file, so the two may not share a wave.
- **Conflicts with:** 176
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** What the alternate-screen capture filter accepts as the 8-bit CSI. In the same patch, correct pty-protocol v1 §6.2 (the spec is a draft, so v1 changes in place) (`docs/design/specs/pty-protocol/v1.md:464-473`), which today requires the lone byte to count ("alone, or as U+009B, C2 9B"), and the module comments that say the same (`src/nl_shell/session_terminal.py:62-70`, `:79-82`). State both costs in §6.2, for a non-UTF-8 terminal that does act on a raw `0x9b`: it can enter the alternate screen without capture stopping, which adds untrusted text to an already untrusted capture; and it can leave a screen entered with `ESC [?47h` by a raw `9B ?47l`, so capture stays paused and later main-screen output is missing from it. Add the UTF-8 assumption to the capture rule in architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:139-141`), which `AGENTS.md` "Docs currency" requires. / out of scope: a reset lost because the mirror queue is full; how `C2 9B` is treated; filtering what is copied to the terminal (#163); any other terminal mode.
- **Repro instruction:** `_AltScreen().filter(b"\x1b[?1049hS" + b"A\x9b?1049lLEAK")` from `nl_shell.session_terminal`.
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`
- **Test file:** `tests/test_session_terminal.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change. The recogniser is `src/nl_shell/session_terminal.py:70-114` (`_PRIVATE_MODE`, `_PRIVATE_MODE_START`, `_c1_csi_at`, `_held_tail`) and `:134-164` (`_AltScreen.filter`).
- **Prior-art check (triage cycles):** By path `src/nl_shell/session_terminal.py`: #102 (`5998858`) added this reading on purpose and accepted it as a known gap; `cd8c9d2` does not touch it. No open PR. No closed unmerged PR touches the file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype (assigned by the maintainer, 2026-12-09). **ADRs:** ADR-0014. **Threat-model input:** 1 (command output).

## Tests that pin the old behaviour

Two existing expectations assert the defect and must change; no other expectation may:

- `tests/test_session_terminal.py:226`: `(b"A\x9b?47hX\x9b?47lB", b"AB")`. The whole input is now captured.
- `tests/test_session_terminal.py:187`, `printf '\233?47hHIDDEN8\233?47lA7\n'`, with the `A7` part of `expected`. `HIDDEN8` is now captured. `result.text` decodes with `replace`, so each lone `0x9b` shows as U+FFFD there. The check that `HIDDEN8` reaches the screen stays.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: findings 1 to 4 accepted (narrower invariant, no held-back prefix, both costs, architecture §8.4). Confirmed on `main`: all three unfinished inputs return only `b"A"`.
- Milestone: the brief stands. The triage comment is from 2026-10-22; the maintainer (`eduralph`) put the issue on "M0 — REPL prototype", which is open, on 2026-12-09 (GitHub issue timeline). `notes.json` does not carry the milestone field.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Decide whether to qualify the threat model’s alternate-screen claim with the UTF-8 assumption. Command output remains untrusted, but raw-C1 terminals can expose alternate-screen text to capture (.oss-scanner/threat_model.md:65–68,528–532, gate-logs/T2-threat-model.log:10).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
