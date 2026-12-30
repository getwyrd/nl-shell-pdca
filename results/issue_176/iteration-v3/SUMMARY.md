# Result — issue 176 / mirror-until-done-record

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: While a command runs, its output is copied to the real terminal only until the end-of-output marker is seen (`src/nl_shell/session.py:498-500`, `:522-528`, `:533-536`). A command can read that marker from the shell's own `__nls_done` function and print it early. Everything it prints afterwards, prompts included, never reaches the user's terminal, while their keystrokes still go to the command. `mirror_dropped` stays False. [Issue #176](https://github.com/getwyrd/nl-shell/issues/176).
- Success criterion: In `tests/test_session_terminal.py`, with a real bash and the stand-in terminal, a command reads the marker with `declare -f __nls_done`, prints it, and goes on: (1) text printed after it reaches the stand-in terminal. (2) If the command then asks a question with `read -p` and waits, the question is on the terminal while the command is still waiting, before any answer is typed. (3) The same holds when the marker is printed twice, and when the extra text is read last: the test controls the reads so that the forged marker is consumed, then `D` and `E` are handled while the rest of the PTY is still unread. The extra text then appears on the terminal exactly once, without any text from the prompt hook. (4) For a command that does not print the marker, `CommandResult.output` is byte for byte what it is on `main`. (5) With a user `PROMPT_COMMAND` in `~/.bashrc` that prints a line but not the marker, neither that line nor the shell prompt reaches the terminal, for a command that prints the marker and for one that does not. (6) The session stays healthy and the next command's output is complete. In (1) to (3) `mirror_dropped` is False, since the terminal takes everything.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Which part of a command's PTY output is copied to the real terminal. In the same patch: pty-protocol v1 §6.2 gets the rule and the limits from "Which bytes are the command's"; the marker's definition in §1.3 (`docs/design/specs/pty-protocol/v1.md:231-234`) says that the marker bounds the capture and not the copy; §6.6 (`:618-628`), which bars bytes read after a done record from the screen, allows the command's own last bytes read between `D` and the end of the run; and architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:148-158`) says how far the copy goes, which `AGENTS.md` "Docs currency" requires. The threat model changes in two places (`.oss-scanner/threat_model.md`), worded as under "Threat model": the must-hold entry "Completion and exit codes can't be forged by output" (`:182`), and new Known gaps entries beside the §6 mirror entries (`:561-581`). / out of scope: any change to the records or the rcfile; making the marker unreadable or unforgeable; what the capture keeps after a forged marker (a separate gap, below); filtering the copied bytes (#163); forged fd-3 records (#135); runs without a terminal, whose results must not change.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (32 of 200 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/pty-protocol/v1.md src/nl_shell/session.
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #176 asks that commands which print Bash’s end marker still show their output and interactive questions without exposing prompt hooks or changing ordinary capture.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art search covered closed and rejected work on both session paths. The brief records merged changes and the #157 deferral, but the supplied history has only the synthetic base and cannot establish whether other proposals settled the ambiguity (`brief.md:20`, `brief.md:27`). |
| C2 Reproduction (red pre-fix) | PASS | With only production changes stashed, 32 of 200 failed. Real Bash lost LAST and the delayed AFTER, and the question tests degraded while waiting for input (`tests/test_session_terminal.py:1703`, `tests/test_session_terminal.py:1715`, `gate-logs/C4-verify.log:350`). |
| C3 Change | NEEDS-HUMAN | Decide whether to expand the meaning of `mirror_dropped` to suspected loss. Even an ordinary command with complete output now reports a drop when the hook changes its counter (`brief.md:9`, `tests/test_session_terminal.py:1920`, `docs/design/specs/pty-protocol/v1.md:578`). |
| C4 Verification (red→green) | PASS | After stash pop all 200 passed locally, including the question before input, repeated markers, delayed reads, ordinary capture and the next command. This matches the frozen run (`tests/test_session_terminal.py:1724`, `tests/test_session_terminal.py:1781`, `tests/test_session_terminal.py:1983`, `gate-logs/C4-verify.log:14`, `gate-logs/C4-verify.log:1227`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Report lost command text when only a prompt prefix matches, and keep hook text off screen on a broken channel. I reproduced both silent loss of AFTER and a new HOOK-TEXT leak when the hook exited Bash (`src/nl_shell/session.py:620`, `src/nl_shell/session.py:1241`, `src/nl_shell/session.py:609`). |
| T1 Structure | PASS | The post-marker copy still passes through the terminal filter, and forwarding stops at D independently of capture or the final drain (`src/nl_shell/session.py:574`, `src/nl_shell/session.py:591`, `src/nl_shell/session.py:1142`, `src/nl_shell/session_terminal.py:624`). |
| T2 Shape | PASS | The touched-path check and my diff inspection confirm coverage in the threat model, protocol and architecture. The specific mismatch in the loss exception is detailed under C5 (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:183`, `docs/design/specs/pty-protocol/v1.md:538`, `docs/design/architecture/08-crosscutting-concepts.md:160`). |
| T3 Runtime | PASS | The frozen full suite reports 8,502 passed, two skipped and five forkpty warnings. Missing `bashwalker` blocked local full-suite collection, while all 200 terminal tests ran here (`gate-logs/T3-suite.log:136`, `gate-logs/T3-suite.log:140`, `pyproject.toml:20`). |
| T4 Contribution | N/A | The PR description is drafted after Check and publish reruns the substantive audit. The separate host docs checks passed independently, including six tests, immutability, 94 links and 30 ADRs (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`, `gate-logs/host-docs.log:23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Recheck the deadline after readiness and before reading. In three real PTY trials the drain consumed background bytes written at 65 ms despite the 50 ms limit and returned `unread=False` (`src/nl_shell/session.py:1270`, `tests/test_session_terminal.py:2074`, `AGENTS.md:89`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the bounded wait and ambiguity when a hook prints the marker are acceptable for interactive use. Late command text can disappear silently and hook text can appear as command output (`brief.md:34`, `docs/design/specs/pty-protocol/v1.md:570`, `docs/design/specs/pty-protocol/v1.md:576`). |

### Independent reproductions

**C5 — A partial match suppresses the loss report.** With the real PTY held until E as in `tests/test_session_terminal.py:1901`, I set `PROMPT_COMMAND='echo AFTERNOON'`, printed `mine`, the session marker and `AFTER`, then ran `exec >/dev/null 2>&1`. The session degraded on fd 1. Its status-0 result reported `mirror_dropped=False` three times, with only `mine` on screen. Changing AFTERNOON to OTHER made the flag true. The protocol allows prefixes at `docs/design/specs/pty-protocol/v1.md:565`, but its stated limit at `docs/design/specs/pty-protocol/v1.md:581` and the threat model at `.oss-scanner/threat_model.md:589` promise an exact match. A nonempty proper prefix needs a loss report.

I also reproduced this with a healthy session three times. The hook restored stdout using `exec 1>&2` and ran `printf "AFTER\033[?2004h$ EXTRA"` only on startup. The command printed the same text and marker as above, then redirected stdout alone. The dropped AFTER followed by the real prompt matched the start of the longer startup text. The screen again showed only `mine` and the flag stayed false.

**C5 — Bash can exit inside the hook.** Using the delayed read at `tests/test_session_terminal.py:1801`, I set `PROMPT_COMMAND='if [[ -n $leave ]]; then echo HOOK-TEXT; exit; fi'` and ran `leave=1; printf 'mine\n'; exec 3>&-`. No marker was forged. The base showed only `mine` in three runs. All three patched runs also showed a bad-fd diagnostic and HOOK-TEXT. Removing the hook’s exit restored the expected screen. An exited process with no accepted D cannot establish that the hook never ran. Cover the combined case alongside `tests/test_session_terminal.py:1835` and `tests/test_session_terminal.py:1848`.

**T5 — A ready descriptor can outlive the deadline.** On a real idle PTY prepared as at `tests/test_session_terminal.py:2050`, I queued `early`, paused for 85 ms after the real select reported readiness, and wrote `LATE` from a thread at 65 ms. All three reads returned `earlyLATE` with nothing left for the background reader. A 1 ms pause returned only `early`. The existing test sleeps after reading. The loop checks the previous wait duration before reading and consults the clock only afterward (`src/nl_shell/session.py:1271`, `src/nl_shell/session.py:1278`). Exercise a delay before the read and leave late bytes queued.

The local runs used real Bash and ptyprocess, readable child syscall information, disabled legacy TIOCSTI and ptrace scope 1 (`brief.md:17`). The restored worktree matched the patch applied to the supplied base. The path-limited history query returned only `700acd2` and the disposable copy had no remote.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 176, round 3

Both findings were reproduced against the unmodified `$PDCA_TARGET/src` (bash 5.3.9, 16 cores). "Under load" means 64 busy loops running at the same time. No read was delayed for the counts below. The exit and stop counts were taken with logging wrappers around `_exited` and `finish`; they return the original results, and the `_exited` wrapper re-checks only after its result is taken.

- NEEDS-HUMAN [impl] — **Command text is lost when bash exits, because `_exited()` is checked too early** (`src/nl_shell/session.py:1241`, `:1565-1574`).
  - Failing case: the command reads the marker, prints it, then runs `printf 'AFTER\n'; exit`. Under load, `AFTER` never reached the terminal in 5 of 60 runs. With `x=$(seq 1 3000); echo "$x"; exit` after the forged marker, the end of the output was lost in 3 of 60 runs. Both were 0 of 60 without load. The same `AFTER` command without the forged marker lost nothing in 60 runs under load.
  - Cause: a dying bash closes fd 3 and the PTY before it becomes a zombie. nl-shell sees the closed channel and reads `/proc/<pid>/stat` once, while the state is still `R`. So `no_hook` is False and the held text is dropped as the prompt hook's. In every one of the 8 losses the logged state was `R`, and a second check 100 ms later said "exited".
  - This breaks the patch's own rule, "if bash exited before `D`, no hook ran, so it is the command's and is copied" (`docs/design/specs/pty-protocol/v1.md:557-559`), and it is not among the listed limits. The internal `mirror_dropped` is set, but the caller never sees it: `SessionDegraded.result` is None because there was no `D`.
  - Possible fix: when the channel closed without `D`, wait a short, bounded time for bash to exit before deciding.

- NEEDS-HUMAN [impl] — **The exit test cannot catch that race** (`tests/test_session_terminal.py:1848`, and the job variant after it).
  - Both tests use `_read_the_pty_late`, which sleeps 0.15 s in every PTY read. Bash is a zombie long before `_exited()` runs. I ran the first test 80 times under the same load and it passed 80 times, while the undelayed command loses text.
  - A deterministic test can make the first `stat` read report `R` and the next one `Z` (`proc_root` is already injectable), then require `AFTER` on the screen.

- NEEDS-HUMAN [impl] — **If the shell is stopped, unread output is lost with no report, and the new spec text does not list this** (`src/nl_shell/session.py:1231-1233`, `:1239`; `docs/design/specs/pty-protocol/v1.md:538`, limits from `:568`).
  - Failing case, with no forged marker: `x=$(seq 1 3000); echo "$x"; kill -STOP $$`. Under load the screen stopped early in 29 of 60 runs (for example after 8,190 of about 16,900 bytes) with `mirror_dropped` False. It was 0 of 60 without load.
  - Cause: `_end_output` skips the last read when there is neither `D` nor a broken channel. That output was written before the stop, and no hook ran, so it can only be the command's (or a background job's).
  - The unpatched code loses it at a similar rate (11 of 25, against 11 of 25 patched), so this is not a regression. But the patch adds the claim that the copy "covers everything the command writes before its `D` record", and its docstring chooses to skip this case. Either do the bounded read and show it, or add it to the limits in §6.2 and in the threat model.

## Attempted to refute, could not

- **Red to green.** `gate-logs/C4-verify.log` shows 200 passed with the fix, and 32 failed with production code reverted. The end-to-end tests drive a real `Session.run` with a real bash. I ran the new tests (39 selected) three times under load, and all passed. Some of the 32 red results are unit tests of new helpers (`_read_tail`, `finish`), which fail on the old code only because the helpers do not exist. The behavioural tests are red on their own, so this does not weaken the proof.
- **Text lost in a healthy session with `mirror_dropped` False.** Tried moving fd 1 away with the hook restoring it, over repeated commands, and a forged marker followed by 3,000 lines under load. Every run showed the text.
- **Hook or prompt text leaking for ordinary commands.** Tried `cd`, `false`, `stty -echo`, `stty cols`, `read -e`, output without a newline, the alternate screen, and job notices. No leak, and no false `mirror_dropped`.
- **`mirror_dropped` True without a loss.** It happens when a background job writes at the end of a run, as the spec's limits already say.
- **Not covered here:** bash 5.1 and 5.2, and the full suite. For the suite I relied on `gate-logs/T3-suite.log` (8502 passed, 2 skipped).

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: command stdout/stderr (including forged end markers), prompt-hook and background output, and shell state changed by `~/.bashrc` or earlier commands.

No finding. These inputs reach the PTY copy in `src/nl_shell/session.py:525-612` and the final drain at `src/nl_shell/session.py:1228-1279`. Checked marker timing and splitting, broken control records, prompt-hook separation, filter use, and the time and byte limits. The patch's real-PTY tests cover forged markers, a waiting `read -p`, late output after `E`, hostile hooks, and bounded drains; frozen C4 evidence is red before the fix and green after it, and T3 reports 8,502 passing tests. The remaining capture and late-output limits are recorded in the target threat model.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the prior-art search covered closed and rejected work on both session paths. The brief records merged changes and the #157 deferral, but the supplied history has only the synthetic base and cannot establish whether other proposals settled the ambiguity (`brief.md:20`, `brief.md:27`).
- [ ] C3 Change — Decide whether to expand the meaning of `mirror_dropped` to suspected loss. Even an ordinary command with complete output now reports a drop when the hook changes its counter (`brief.md:9`, `tests/test_session_terminal.py:1920`, `docs/design/specs/pty-protocol/v1.md:578`).
- [ ] C5 Causal adequacy — Report lost command text when only a prompt prefix matches, and keep hook text off screen on a broken channel. I reproduced both silent loss of AFTER and a new HOOK-TEXT leak when the hook exited Bash (`src/nl_shell/session.py:620`, `src/nl_shell/session.py:1241`, `src/nl_shell/session.py:609`).
- [ ] T5 Judgment — Recheck the deadline after readiness and before reading. In three real PTY trials the drain consumed background bytes written at 65 ms despite the 50 ms limit and returned `unread=False` (`src/nl_shell/session.py:1270`, `tests/test_session_terminal.py:2074`, `AGENTS.md:89`).
- [ ] Validation — fitness-to-purpose — Decide whether the bounded wait and ambiguity when a hook prints the marker are acceptable for interactive use. Late command text can disappear silently and hook text can appear as command output (`brief.md:34`, `docs/design/specs/pty-protocol/v1.md:570`, `docs/design/specs/pty-protocol/v1.md:576`).
- [ ] **Command text is lost when bash exits, because `_exited()` is checked too early** (`src/nl_shell/session.py:1241`, `:1565-1574`).
- [ ] **The exit test cannot catch that race** (`tests/test_session_terminal.py:1848`, and the job variant after it).
- [ ] **If the shell is stopped, unread output is lost with no report, and the new spec text does not list this** (`src/nl_shell/session.py:1231-1233`, `:1239`; `docs/design/specs/pty-protocol/v1.md:538`, limits from `:568`).
- [ ] `brief.md:7–9,27–29` promises every command byte and no prompt-hook output, but `D` carries no PTY byte offset. Bash writes the real marker before `D`, then runs the user hook (`src/nl_shell/session.py:208–218`). With `D` already queued, the same PTY bytes `M X M` can mean a command printed `M X` before the real marker, or the real marker preceded a hook printing `X M`. Only the first case should display `X`. Specify how to distinguish these cases or explicitly bound the guarantee and flag any required protocol change.
- [ ] Case (3) does not force the ordering claimed in `brief.md:30`. Printing just before exit can put the entire tail in the first PTY read, which runs before control handling (`src/nl_shell/session.py:1040–1043,1412–1415`). A fix that still skips queued bytes at `E` could pass. Require a controlled read sequence with the forged marker already consumed, `D` and `E` processed while the tail remains unread, and an assertion that the tail appears exactly once without hook text (`src/nl_shell/session.py:1004–1016,1091–1096`).
- [ ] `brief.md:15` scopes the documentation change to §6.2. Reconcile the marker definition in `docs/design/specs/pty-protocol/v1.md:210–213` and the ban on directly displaying bytes read after done at lines 489–498 with the required late drain. Include §8.4 of `docs/design/architecture/08-crosscutting-concepts.md:137–146` in the same patch as required by `AGENTS.md:69–71`.
- [ ] `brief.md:23` asserts M0, but the only tracker comment says “Milestone left for the maintainer” (`notes.json`), and the supplied record has no milestone field. Mark M0 as unconfirmed or cite the maintainer’s assignment. `docs/design/adr/0026-issue-priority-scheme.md:119–121` reserves that decision for the maintainer.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm that the path-based review covers closed or rejected alternatives that could affect the chosen output rule. `brief.md:20` lists both session files, merged work and the earlier #157 review, but the supplied history contains only one synthetic base commit and no PR refs or remote.
- [ ] C1 Spec — Confirm the prior decision on #157 still permits this scope. The brief records path-based review of both session files, merged work and the earlier deferral, but the disposable history has only one base commit and cannot establish the closed-work disposition (`brief.md:20`).
- [ ] C3 Change — Decide whether to accept a third limit on prompt isolation. A missing D on a still-open channel can expose the hook and prompt even when the hook prints no marker. The plan allows two limits and excludes forged control records (`brief.md:15`, `brief.md:32`, `docs/design/specs/pty-protocol/v1.md:565`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): The core fix is right, but the brief's invariant ("all text it writes before its `D` record reaches the real terminal, or `mirror_dropped` says it did not") can't be met. `D` carries no position in the PTY stream, so nl-shell has to guess whose the last text is. Three attempts guessed in different ways and each left new holes. Narrow the guarantee in the new brief. Keep (from the iteration 3 patch): - The copy goes on past a printed marker until `D`, with the filter in place, and the held text before the last marker is shown. - The bounded read at the end of the run, and the tests for both. Drop: - The comparison with the first prompt (`_is_prompt`, `_first_prompt`, `_Ownership.shown`). `mirror_dropped` keeps the meaning it has on `main`. Reproduced at sign-off: with `PROMPT_COMMAND='echo in $PWD'`, every command after `cd /` reports a loss though nothing was lost; with a hook that prints `AFTERNOON`, a lost `AFTER` is still silent because it matches the start. List as a known limit in pty-protocol v1 §6.2 and the threat model: - A command that prints the marker and then keeps the real one off the PTY (fd 1 moved, `stty olcuc`) can lose its last text without a report. Reliable detection becomes a separate issue; it probably needs a protocol change. - The third limit on prompt isolation (`D` kept from arriving while the channel stays open) needs an explicit decision in the brief, which allows only two limits now. Fix, each with a test that forces the timing: - Regression: when the prompt hook itself exits bash after the command closed fd 3, the hook's text is shown (`PROMPT_COMMAND='if [[ -n $leave ]]; then echo HOOK-TEXT; exit; fi'`, command `leave=1; printf 'mine\n'; exec 3>&-`, late PTY reads: 3 of 3 runs, never on `main`). An exited bash without `D` does not prove that no hook ran. - Race (adversary, not re-run at sign-off): `_exited()` reads `/proc/<pid>/stat` once, while a dying bash can still be `R`, so the last text before `exit` was lost in 5 of 60 runs under load. The present test sleeps in every read and can't catch it. - Deadline (reviewer, not re-run at sign-off): `_read_tail` does not check the clock between readiness and the read, so it took bytes written at 65 ms despite the 50 ms limit. Decide in the brief: a shell that is stopped (`kill -STOP $$`) loses unread output without a report under load. `main` does this too. Either cover it with the bounded read or list it as a limit.
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
