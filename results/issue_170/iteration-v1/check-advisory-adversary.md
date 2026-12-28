# Adversarial review: issue 170, ctrl-c-cancels-model-request

**Verdict: not refuted within the brief's scope.** One narrow residual window is noted for the human.

- NEEDS-HUMAN [human] — `src/nl_shell/repl.py:402` and `:405` (P3, scope decision): the new `except` covers only `backend.complete`. A Ctrl-C that lands just after the answer arrives still ends the REPL, because parsing and gate classification run unguarded under `Repl.run` (`src/nl_shell/repl.py:226`).
  - **Failing case:** the server answers the session's first request, and SIGINT arrives about 1 ms later. `KeyboardInterrupt` left `Repl.run()` in 40 of 40 trials at each delay from 1 to 2 ms, inside the policy gate's first-use rule loading (`rules.py:_decode`).
  - **Size of the window:** in one measurement, about 34 ms for the first proposal in a process and 0.6 ms for the second.
  - **Why it is not an `[impl]` finding:** the brief limits scope to a Ctrl-C "while the REPL waits for a model proposal", so the patch meets it. The window also predates the patch. Decide whether a follow-up issue is wanted; it need not block this fix.

## Attempted and could not refute

- **Red→green evidence** (`tests/test_teacher_client.py:846`): re-run in a scratch environment. With `repl.py` from the base commit, both parametrized cases fail; with the patch, both pass. They passed in 25 of 25 repeat runs. The frozen C4 log agrees: 2 of 84 failed without the fix, for the intended reason (`KeyboardInterrupt` after 1 read).
- **Unrelated local failures:** three other tests in that file failed both with and without the fix here, because my sandbox forbids Unix sockets (`PermissionError`). They pass in the frozen C4 and T3 logs, so they are not evidence against the patch.
- **Production path:** the test uses the real `Repl.run`, the real `TeacherClient` and a real TCP socket. It checks that the server sees the connection close, both request bodies in order, and that only the follow-up's command reaches the gate.
- **Real terminal:** I ran `nl_shell.cli.main` on a PTY with `--dev-teacher` pointed at a server that never answers, and typed Ctrl-C. The request was cancelled, the server saw end of file within a few milliseconds, `:status` then worked and Ctrl-D exited. prompt_toolkit's own signal handling does not defeat the fix. The terminal's echo puts `^C` directly before the reply (`^CModel request cancelled.`); this is cosmetic.
- **Impatient double Ctrl-C** against a hung server: 210 trials with gaps from 0 to 50 ms, none escaped. The signals came from a thread in the same process, so this does not sample every interleaving.
- **Agent loop** (`src/nl_shell/repl.py:460`): it calls the backend itself, not through `_propose`, so its "Agent loop did not complete." reply and credential cleanup are unchanged (by reading).
- **T2 threat-model row (unverifiable):** I found no new input, trust boundary or execution path in the diff. The cancel returns before parsing, the gate and review, and the reply is a fixed string. The final call stays with sign-off.

<!-- pdca:leaf-complete -->
