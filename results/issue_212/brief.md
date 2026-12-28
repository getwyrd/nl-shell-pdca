# Brief — issue 212 / refuse-feed-behind-stdin-redirect

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.
> `FEED` is the reason `forbidden stdin feed`. Every sample is inert text passed to the
> classifier; nothing here is executed.

- **Slug:** refuse-feed-behind-stdin-redirect
- **Defect:** A pipe or here-string into `sudo` is refused, but adding a redirect that changes nothing switches the refusal off. `echo hi | sudo tee /etc/y` is `privileged`, rejected, with `FEED`. `echo hi | sudo tee /etc/y </dev/stdin` is `privileged` and **not** rejected, for typed input and for proposals, although bash gives `sudo` the same pipe. [Issue #212](https://github.com/getwyrd/nl-shell/issues/212) is about wrong facts, and those are right on `main` for all three of its forms (checked at Plan); for this one the fact is now `unknown`, which the issue accepts. What is left is that the §5 refusal does not act on that `unknown`.
- **Success criterion:** New cases in `tests/test_policy_gate.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both the `typed` and `proposal` origin. Every input under "Must be refused" gives `privileged`, `rejected=True`, with `FEED` and `requests elevation` among its reasons. Every input under "Must not change" keeps exactly the class, rejection and reasons it has on the base. Every input under "Already right" has the class, reason and stdin fact given there.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs; no VM, sudo or live shell. Confirmed at Plan by running every input through the classifier: none under "Must be refused" has `FEED` today, in either origin, and only the `/dev/fd/0` one is already rejected, for its path. The cases use existing public API only. "Must not change" and "Already right" pass on the base by design.
- **Invariant to restore:** If a command is refused because an established feed reaches an elevating command, adding a redirect that can leave that command's stdin on the same feed does not remove the refusal. Only a redirect that proves another stdin does. **This is a policy decision for the human at sign-off, not something v1 already says:** §5 presumes an inherited feed only for "text that a shell with an established feed runs" (`docs/design/specs/policy-gate/v1.md:690-695`), and this brief extends that presumption, with the proofs of §4.1 "Inherited feeds", rule 1 (`:224-235`), to commands and groups on the line itself. It may only raise a verdict. Sources: policy-gate v1 §5 (`:690-696`); ADR-0015 point 5; the walker's contract, "Consumers MUST treat `unknown` as the worst case … as a pipe where a pipe is the danger" (`bashwalker/core.py:124-125`, 0.2.1).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** 213
- **Ordering note:** No dependency. #213 also edits the gate, `tests/test_policy_gate.py`, policy-gate v1 §5, the threat model's gate section and architecture §8.2, so the two must not be built on the same base.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** The §5 feed refusal for commands on the line itself, when a redirect on the command or on a group around it can keep the incoming pipe, here-string or here-document on descriptor 0. In the same patch, update policy-gate v1 §5, the matching text in `.oss-scanner/threat_model.md`, and the paragraph on feeds into `sudo` in architecture §8.2 (`docs/design/architecture/08-crosscutting-concepts.md:70-81`), which `AGENTS.md` "Docs currency" requires. / out of scope: scripts read inside `-c` text or from stdin (#305, already done); commands whose stdin is unknown for another reason (`exec …;`, `eval`, a function body, an unreadable command word such as `$x`); commands other than the §5 recipients; new rows in `targets/ubuntu-26.04/gate-vectors.toml` (below); changes to bashwalker, which stays pinned at 0.2.1.
- **Repro instruction:** `classify("echo hi | sudo tee /etc/y </dev/stdin", origin="proposal", target_id="ubuntu-26.04")`.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-0.2.1`
- **Test file:** `tests/test_policy_gate.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change. The peer is the nested case: `may_keep_stdin` (`src/nl_shell/gate/parse.py:182`) and its use at `src/nl_shell/gate/rules.py:1705-1712`. The refusal is at `src/nl_shell/gate/rules.py:1095-1096`, and the local feed facts come from `_stdin` (`:563`).
- **Prior-art check (triage cycles):** By paths `src/nl_shell/gate/parse.py` and `src/nl_shell/gate/rules.py`: `e77b113` (#255, for #245) moved the walk to bashwalker and changed `</dev/stdin` from `file` to `unknown`; `43a0e8e` (#204) added the feed refusal, which acts on `pipe` and `literal` only; `37c52a2` (#305) treats `/dev/stdin` as the feed, but only inside nested scripts. No open PR and no closed unmerged PR touches either file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype. **ADRs:** ADR-0013, ADR-0015, ADR-0029. **Threat model:** High row "a privileged or destructive step is classed lower".

## Must be refused

Real bash was checked at Plan with `cat` in place of the elevating command: `cat` reads the feed for each kind of redirect here.

- `echo hi | sudo tee /etc/y </dev/stdin`, and with `<//dev/stdin`, `<&0`, `0<&0`
- `echo hi | sudo tee /etc/y <stdin` and `<fd/0` (the working directory can be `/dev`)
- `echo hi | sudo true 2<&0 </dev/stderr`
- `echo hi | { sudo tee /etc/y; } </dev/stdin`, `echo hi | { sudo tee /etc/y </dev/stdin; }`, `echo hi | (sudo tee /etc/y </dev/stdin)`
- `echo hi | env sudo tee /etc/y </dev/stdin`, `echo hi | doas id </dev/stdin`
- `sudo tee /etc/y <<< hi </dev/stdin`, and the same with a here-document before the redirect
- `echo hi | sudo tee /etc/y </dev/fd/0`: already rejected for the path. It keeps that reason and gains `FEED`, as §4.1 does for the same redirect in a nested script (`tests/test_gate_bash_stdin.py:352-354`). The rule does not depend on whether the redirect was accepted.

## Must not change

- No feed on the line: `sudo ls`, `sudo ls <&0`, `sudo tee /etc/y </dev/stdin`, `sudo tee /etc/y <stdin`, `exec 2>/dev/null; sudo ls`. None may gain `FEED`: a rule that simply refuses these redirects on `sudo` would wrongly change three of them.
- Another stdin is proven: `echo hi | sudo tee /etc/y </etc/hostname`, `… </dev/null`, `… <&-`
- A copy of a descriptor that is not the feed: `sudo true 0<&2 2<<EOF` with a body (pinned at `tests/test_gate_commands.py:891`)
- Not a recipient: `echo hi | cat </dev/stdin`
- Rejected for the path, with no feed on the line, so no `FEED`: `sudo tee /etc/y </dev/fd/0`
- The feed goes to another command: `echo hi | cat </dev/stdin; sudo ls </dev/stdin` and `echo hi | cat; sudo ls </dev/stdin`. Both are `privileged` and not rejected today, in both origins. A rule that looks for a feed anywhere on the line would wrongly refuse them; §5 applies "at the invocation that receives the feed".

## Already right on `main`

The issue asks for a test for each of its forms and `main` has none, so pin these:

- `PATH=/tmp/evil $(true)` and `LD_PRELOAD=/tmp/x.so $empty`: `privileged`, with `assignment to PATH` and `assignment to LD_PRELOAD`, not a prefix assignment. A proposal is rejected. The issue expected `session-altering`; `privileged` ranks higher.
- `coproc sudo tee /x`: `privileged`, `requests elevation`, with a reason naming `coproc`. A proposal is rejected.
- Stdin facts, which `Result` does not expose: through `shell_layer`, as `test_rule3_stdin_sources` does with `stdin_of` (`tests/test_policy_gate.py:500-514`), `coproc sudo tee /x` gives `unknown` for `coproc`, and `echo hi | sudo tee /etc/y </dev/stdin` gives `unknown` for `sudo`. Neither may go back to `terminal` or `file`.

The issue says "vector". These cases go into `tests/test_policy_gate.py` and not into the target's `gate-vectors.toml`: a vector there has no field for a stdin fact, and that file follows the rows of the spec's Conformance table, which this change does not extend.

## Limits from the design documents

- ADR-0029 gives stdin facts and parsing to bashwalker and keeps only policy here. Do not work out the stdin of a command in nl-shell by reading the shell text again with a parser or rules of its own; ask bashwalker.
- ADR-0015 point 5 rejects a pipe, here-document or here-string into `sudo`, `su`, `pkexec` or `doas` without exception, and ADR-0013 point 6 applies that to typed input too.
- policy-gate v1 §Versioning (`:810-815`) names new allowlist entries and class raises as compatible changes, not new rejections. This one only makes a verdict stricter, so it stays in v1 here, but the human decides that too (`docs/design/adr/0013-policy-gate-v2.md:115-116`). Say so in the build notes, with the list of inputs whose verdict changes.

## Fact Do needs

The walker reports only a command's final stdin, so the piped and the plain `sudo tee /etc/y </dev/stdin` both arrive as `unknown`, yet the criterion treats them differently. The difference can be established without changing bashwalker: at Plan, walking the same line without the redirect gave `pipe`, `terminal` and `literal` for the piped, plain and here-string forms. The walker publishes no positions (`src/nl_shell/gate/parse.py:504-508`), so a feed found by a second walk must be tied to the same invocation and not handed to another one. Any extra walk has to spend the gate's existing work budget, and running out stays "could not class".

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: all four findings accepted. The top-level rule is marked as a policy decision; the walker facts are pinned and the vector corpus is ruled out, with the reason; two controls guard against a match anywhere on the line; `/dev/fd/0` now needs both reasons. Every new input was run through the classifier and the walker on `main` and gave the results stated above.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep an unrelated fd 2 here-document from blocking confirmation — both origins now reject `sudo true 2<<E </dev/stdin\nhi\nE` even though Bash retained the original stdin. The feed check counts every descriptor (`src/nl_shell/gate/rules.py:585`, `docs/design/specs/policy-gate/v1.md:696`).; T5 Judgment — Extend the no-feed budget control to comments — a pipe character in a comment alone changed a confirmable `cat` list into a privileged rejection for both origins (`src/nl_shell/gate/__init__.py:266`, `tests/test_policy_gate.py:651`, `docs/design/specs/policy-gate/v1.md:656`).; `src/nl_shell/gate/parse.py:357` (used at `src/nl_shell/gate/rules.py:598-600`): **the same bypass still works when `sudo` runs through `exec`.** On the patched tree, `echo hi | exec sudo tee /etc/y` is rejected with `FEED`. Each of these is `privileged` and **not rejected**, for typed input and for proposals:; `.oss-scanner/threat_model.md:292`, `docs/design/specs/policy-gate/v1.md:698-705`: **the documents do not disclose that gap.** The threat model lists only a command "after `exec` with a redirect", which does not describe `exec sudo ls </dev/stdin`. The spec says without exception that redirects on the command "end the refusal only when they prove another stdin", which is false for the inputs above. Fix the code, or name this form as a residual gap in both places.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep an unrelated pipe from blocking confirmation when `exec` is spelled `e\xec` — Bash delivers the original stdin to both spellings, yet only the escaped one gets the feed refusal in both origins (`brief.md:66`, `src/nl_shell/gate/parse.py:441-448`, `tests/test_policy_gate.py:670`, `tests/test_policy_gate.py:717-718`).; T5 Judgment — Assert `requests elevation` for `coproc` in both origins — removing just that required reason from each result still let the test pass (`brief.md:53`, `tests/test_policy_gate.py:727-734`).; `src/nl_shell/gate/parse.py:339-349`, used at `:394-396`: **a space in `<< E` anywhere on the line makes the gate reject an unrelated `sudo` as fed.**. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Fix one bug before this is accepted; keep the second-walk approach and the rest of the patch. What is wrong: `_exec_of_command` (`src/nl_shell/gate/parse.py:382-391` in the patched tree) only checks that `exec` is not the last word. A lone `exec` with options but no command is therefore taken for `exec COMMAND`, and an unrelated `sudo` on the line is refused as fed. Reproduced at sign-off for both origins: `echo hi | { exec -- </etc/hostname; sudo ls; }`, and the same with `exec -c` and `exec -a x`, are `privileged` and not rejected on the base, but rejected with `forbidden stdin feed` on the patch. In real bash the next command reads /etc/hostname, not the pipe. The plain `exec </etc/hostname` form is not rejected. This contradicts the function's docstring and the new §5 text in `docs/design/specs/policy-gate/v1.md` about a lone `exec` with redirects. What to change: account for `exec`'s own options (`-c`, `-l`, `-a NAME`, `--`, and combined forms) before deciding that a command follows. A lone `exec` with options must get the same verdict as a plain lone `exec`. Tests: add the three forms above as no-change controls for both origins. `echo hi | exec -a x sudo ls </dev/stdin` must stay refused; add refused cases for `exec -c sudo ...` and `exec -- sudo ...` too.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Fix one bug before this is accepted; keep the second-walk approach and the rest of the patch.

  What is wrong: `_exec_of_command` (`src/nl_shell/gate/parse.py:382-391` in the patched tree) only checks that `exec` is not the last word. A lone `exec` with options but no command is therefore taken for `exec COMMAND`, and an unrelated `sudo` on the line is refused as fed. Reproduced at sign-off for both origins: `echo hi | { exec -- </etc/hostname; sudo ls; }`, and the same with `exec -c` and `exec -a x`, are `privileged` and not rejected on the base, but rejected with `forbidden stdin feed` on the patch. In real bash the next command reads /etc/hostname, not the pipe. The plain `exec </etc/hostname` form is not rejected. This contradicts the function's docstring and the new §5 text in `docs/design/specs/policy-gate/v1.md` about a lone `exec` with redirects.

  What to change: account for `exec`'s own options (`-c`, `-l`, `-a NAME`, `--`, and combined forms) before deciding that a command follows. A lone `exec` with options must get the same verdict as a plain lone `exec`.

  Tests: add the three forms above as no-change controls for both origins. `echo hi | exec -a x sudo ls </dev/stdin` must stay refused; add refused cases for `exec -c sudo ...` and `exec -- sudo ...` too.
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Fix one false refusal; keep the second-walk approach and the rest of the patch. What is wrong: `_is_one_argument` (`src/nl_shell/gate/parse.py:386` in the patched tree) treats any `!` or `@` in a double-quoted expansion as something that can vanish. So a lone `exec` with a valid quoted NAME is not recognised as a lone one, and an unrelated `sudo` on the line is refused as fed. Reproduced at sign-off for both origins: `echo hi | { exec -a "job-$!" </dev/null; sudo ls; }` and the same with `-a "${USER:-name@example}"` are `privileged` and not rejected on the base, but rejected with `forbidden stdin feed` on the patch. `-a "job-$$"` is not rejected. What to change: tell the expansions that can give zero or several arguments inside double quotes apart from those that only contain the character. Checked in bash with no positional parameters and an empty array: `"$!"`, `"${!}"`, `"job-$!"` and `"${USER:-name@example}"` always give one argument. `"$@"`, `"${@}"`, `"${@:1}"`, `"${a[@]}"`, `"${!r}"` (with r=@ or r='a[@]') and `"${!x@}"` can give none, so they must stay refused. When in doubt, keep refusing. Tests: add `-a "job-$!"` and `-a "${USER:-name@example}"` as no-change controls for both origins, next to the other lone `exec` controls. Keep the `-a "$@"` refused case, and add refused cases for `"${a[@]}"` and `"${!r}"`. Not build work: whether these refusals belong in v1, and whether the extra strictness (`<&2`, the halved length limit, the named gaps) is worth it, are follow-ups for the human. Do not change that behaviour in this round.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Fix one false refusal; keep the second-walk approach and the rest of the patch.

  What is wrong: `_is_one_argument` (`src/nl_shell/gate/parse.py:386` in the patched tree) treats any `!` or `@` in a double-quoted expansion as something that can vanish. So a lone `exec` with a valid quoted NAME is not recognised as a lone one, and an unrelated `sudo` on the line is refused as fed. Reproduced at sign-off for both origins: `echo hi | { exec -a "job-$!" </dev/null; sudo ls; }` and the same with `-a "${USER:-name@example}"` are `privileged` and not rejected on the base, but rejected with `forbidden stdin feed` on the patch. `-a "job-$$"` is not rejected.

  What to change: tell the expansions that can give zero or several arguments inside double quotes apart from those that only contain the character. Checked in bash with no positional parameters and an empty array: `"$!"`, `"${!}"`, `"job-$!"` and `"${USER:-name@example}"` always give one argument. `"$@"`, `"${@}"`, `"${@:1}"`, `"${a[@]}"`, `"${!r}"` (with r=@ or r='a[@]') and `"${!x@}"` can give none, so they must stay refused. When in doubt, keep refusing.

  Tests: add `-a "job-$!"` and `-a "${USER:-name@example}"` as no-change controls for both origins, next to the other lone `exec` controls. Keep the `-a "$@"` refused case, and add refused cases for `"${a[@]}"` and `"${!r}"`.

  Not build work: whether these refusals belong in v1, and whether the extra strictness (`<&2`, the halved length limit, the named gaps) is worth it, are follow-ups for the human. Do not change that behaviour in this round.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
