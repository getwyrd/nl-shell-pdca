# Brief — issue 295 / gate-verify-launcher-loader-environment

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file.
> `L` below is the full reviewed launcher
> `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`. `OPAQUE` is the reason
> `runs code the gate cannot read`. Every sample is inert text passed to the classifier.

- **Slug:** gate-verify-launcher-loader-environment
- **Defect:** The gate drops the unreadable-code floor for `L -c '<literal>'` and `L <<< '<literal>'` when the launcher's argv matches the reviewed row. `/usr/bin/env` itself starts under the calling shell's environment, and `-i` clears that environment only for Bash. When the same input first changes a dynamic-loader variable, code of the caller's choosing can load into `/usr/bin/env` before the assessed operand runs, yet the verdict carries no unreadable-code reason. `export LD_LIBRARY_PATH=/x; L -c 'true'` gives `session-altering`, not rejected, no `OPAQUE`. The launcher precondition (`src/nl_shell/gate/rules.py:767-773`) checks only the launching command's own prefix assignments, redirects and function context, never the rest of the input. The user sees the difference: `session-altering` is confirmed with `y`, while `destructive` requires typing the operand or `yes` (architecture §8.3, Confirm levels). [Issue #295](https://github.com/getwyrd/nl-shell/issues/295), follow-up from #293.
- **Success criterion:** New cases in `tests/test_gate_bash_command_string.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both `typed` and `proposal` origins and for both the `-c 'true'` and `<<< 'true'` launch forms: every input under "Must keep the floor" below is at least `destructive` with `OPAQUE` in its reasons, still has `rejected=False`, and still carries every reason it has today; every input under "Nested results survive" keeps its current rejection and reasons and has `OPAQUE`; and every input under "Must not change" keeps its current class, rejection and reasons. The launch forms each row needs are stated with the row.
- **Falsifiability:** Red on `931247c` in the ordinary harness `.venv` pytest that `C4-verify` runs; no VM, model or live shell is involved. Confirmed at Plan by calling the classifier on that revision, both origins: every "Must keep the floor" input returns `mutating` or `session-altering`, unrejected, without `OPAQUE`, and the three nested-result rows marked red lack `OPAQUE`. The one row marked preservation already has `OPAQUE` and is not part of the red. The cases use existing public API only, so the red leg imports and runs after the production hunks are reverted.
- **Invariant to restore:** The unreadable-code floor is lowered only when the gate has established what executes from the launch up to the operand, including what the dynamic loader puts into the first reviewed executable. A loader variable that the assessed input writes or exports, in any form listed under "Writer forms" below, leaves the launch unestablished at every nesting level. Failure to establish the launch adds the floor and never removes a nested class raise or rejection. Sources: policy-gate v1 §4.1 ("An executable payload that the gate cannot read raises the result to at least `destructive`"; the floor drops only "with that context established"), §1 (the highest class from any step), §3 (`LD_*` alters the session); `ld.so(8)` for which variables the loader reads; ADR-0013 (the session, not the text alone, decides what a command does); `AGENTS.md` ("A gate, a guard or a session check fails closed").
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** 298, 300, 301, 305
- **Ordering note:** No build-on dependency. Both bundles change what crosses the nested-assessment boundary in `src/nl_shell/gate/__init__.py` and `src/nl_shell/gate/rules.py`, and both edit spec §4.1 and the threat model. The driver builds the lower id first, so this one (P1) lands before #305 (P2). #298, #300 and #301 run in the same flow and also change `gate/__init__.py`, `gate/rules.py`, spec §4.1 and the threat model, so each gets its own wave.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** Within one `classify` call, stop treating the launch as established when the input can change the dynamic-loader environment that `/usr/bin/env` starts under. Loader variables are `LD_*` and `GLIBC_TUNABLES`. Which names count is Ubuntu-specific knowledge and belongs in the target's reviewed policy under `targets/ubuntu-26.04/`, not in shared code (ADR-0023; also the maintainer's direction on #292). Use the words, assignments and roles bashwalker publishes; do not re-lex the source or change the pinned walker (ADR-0029). This is a partial fix of the tracker's "verified launch environment": it covers what the input itself shows and leaves the inherited environment to #192 (see "Known residual"). The PR text must say so. Update policy-gate v1 §4.1 and the matching paragraph of `.oss-scanner/threat_model.md` in the same patch, including the residual gap described under "Known residual". Also update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) with the launch-environment condition: the repository's review rubric requires spec and architecture docs in the same PR as a gate change (`AGENTS.md`, Docs currency). ADRs are not edited. / out of scope: loader variables exported by an EARLIER command line or inherited at session start (needs the live snapshot, #192); tracking variable state in general (values, export status, scope or order); changing `live.py`, `session.py` or the `classify` signature; the class or rejection of the loader assignment itself (#206); non-loader variables such as `PATH`, whose lookup the absolute launcher paths do not use; the `moves_cwd` precision issue (#296); the wider launcher and policy-loader test backlog (#304); the target-file inventory in architecture chapter 05 (#308).
- **Repro instruction:** On `main`, call `nl_shell.gate.classify("export LD_LIBRARY_PATH=/x; /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'true'", target_id="ubuntu-26.04", origin="typed")`. It returns `session-altering`, `rejected=False`, reasons `assignment to LD_LIBRARY_PATH`, `session builtin`, `not allowlisted`. `OPAQUE` is missing.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-work-count`. The latter checks the walker work counter of the already pinned bashwalker 0.2.1; there is nothing further to install.
- **Test file:** tests/test_gate_bash_command_string.py
- **Citations expected:** Do must cite path:line on the target branch for every change. Peer callsite to mirror for "a fact about the outer input reaches the launch decision and the nested text": `ShellLayer.moves_cwd`, computed at `src/nl_shell/gate/parse.py:276-297` and handed inward at `src/nl_shell/gate/__init__.py:193-206`. Launch decision: `src/nl_shell/gate/__init__.py:233` and `src/nl_shell/gate/rules.py:558-569`, `:619-642`, `:767-773`. Target row: `targets/ubuntu-26.04/commands.toml:229-240`. Policy decoding rejects unknown top-level fields (`src/nl_shell/gate/rules.py:216-238`), so a new policy field needs its validation there.
- **Prior-art check (triage cycles):** Searched by path (gate sources, `commands.toml`, both Bash gate test files). Merged: #293 introduced the `-c` launcher and #294 the stdin launcher; neither considers the launcher's own environment. Nothing newer on `main` touches it. Open PRs: none. Closed-unmerged PRs touching these paths: none. Related open issues: #192 (live snapshot, stubbed in `src/nl_shell/gate/live.py`), #206, #296, #304.
- **Disposition hint:** likely-fix
- **Milestone / ADRs:** M1 — 26.04 reference system. ADR-0013, ADR-0023, ADR-0029.
- **Threat-model inputs:** model proposals and typed commands reaching the policy gate. This changes what class a command gets, so it is a human-only sign-off item.

## Acceptance cases

**Must keep the floor.** `P` precedes the launcher as `P; L -c 'true'` and `P; L <<< 'true'`. Every row is red in both forms today and stays `rejected=False` in both origins:

- Assignment and declaration: `export LD_LIBRARY_PATH=/x`, `LD_PRELOAD=/x`, `typeset -x LD_AUDIT=/x`, `export GLIBC_TUNABLES=x`.
- Assignment by other syntax: `for LD_PRELOAD in /x; do :; done`, `: ${LD_PRELOAD:=/x}`.
- Written or exported by operand name. bashwalker reports **no assignment** for these, so a check of `layer.assignments` alone misses them: `export LD_PRELOAD`, `read LD_PRELOAD`, `printf -v LD_PRELOAD x`, `getopts a LD_PRELOAD`.
- One level down, `-c` form only: `L -c '<text>'` where `<text>` is `export LD_PRELOAD=/x; L -c true`. Delivered as `L <<< '<text>'` it already has `OPAQUE`, because that script is not one of the reviewed stream-preserving forms.

**Writer forms.** The change covers two kinds of fact the walker publishes, wherever they appear in the input:

- an assignment record whose name is a loader variable;
- a loader variable as a literal name operand of `export`, `declare`/`typeset`, `read`, `printf -v` (also attached, `-vLD_PRELOAD`) or `getopts`, including behind `builtin` or `command`.

An unresolved destination needs no new rule. `read "$x"`, `export "$x"`, `printf -v "$x" y`, `getopts a "$x"`, a nameref (`declare -n r=LD_PRELOAD; r=/x`), `eval` and `.` are untrusted for the walker today and already keep `OPAQUE` (checked at Plan).

Checked at Plan in real bash 5.3 with a harmless variable name and `printenv` as the child (`AGENTS.md`, Parser versus bash). With the variable already exported, `read`, `printf -v`, `getopts`, `for` and a plain assignment each change the value the child receives. `export NAME` changes no value: it only marks the name, which exposes a value set earlier without export. Without export, a plain assignment, `read` and `${NAME:=…}` do not reach the child. The gate does not know the export status, so all of these keep the floor. Do need not repeat this check unless it adds a form.

**Nested results survive beside the floor.** Simply declining the launcher would lose these and lower a verdict that is right today:

- `export LD_LIBRARY_PATH=/x; L -c 'export SUDO_PROMPT=x'` and the same with `L <<< 'export SUDO_PROMPT=x'`: rejected, with `assignment to SUDO_PROMPT is rejected` and `OPAQUE`, for both origins. Red in both forms: the rejection is there today, `OPAQUE` is not.
- `export LD_PRELOAD=/x; L -c 'true &&'`: keeps the nested parse reason and gains `OPAQUE`. Rejected for a proposal, not for typed input. Red.
- `export LD_PRELOAD=/x; L <<< 'true &&'`: preservation only. It already has the parse reason and `OPAQUE`.

**Must not change** (already green; they pin against over-blocking):

- `L -c 'true'` and `L <<< 'true'` alone equal direct `true`.
- `export FOO=x; L -c 'true'`, `export PATH=/tmp; L -c 'true'` and `cd /tmp; L -c 'true'` carry no `OPAQUE`.
- `sudo -S true; L -c 'true'` carries no `OPAQUE`: an external command cannot change its parent's environment.

**Either verdict is acceptable; do not pin:** a loader change after the launch in source order (`L -c 'true'; export LD_PRELOAD=/x`), in a subshell, by `unset`, by `readonly NAME` (changes no value), by `wait -p`, or by `mapfile`, `read -a` or a subscripted name (which make the name an array, and bash does not export arrays). Rule 4's cwd handling is already order-insensitive for the same reason (a later loop pass), so conservative treatment is fine.

## Known residual

`classify` receives no session state, and §7 live resolution is a stub until #192. A loader variable exported by an earlier command line is therefore invisible here, and this patch must say so in spec §4.1 and the threat model rather than claim a fully verified environment. Today's §7 would not cover it either: §7 applies only to commands still `read-only`, and the stub resolver only raises `read-only` to `mutating` (`src/nl_shell/gate/live.py:15-19`), while a launcher is never `read-only`. The follow-up in #192 must therefore apply to the launch decision itself. The exposure is latent: the shipped CLI has no execution authority (`src/nl_shell/cli.py:119`), so no command runs yet. The §7.5 variable list also omits `LD_AUDIT` and `GLIBC_TUNABLES`, and compares with the session baseline, which can itself hold a loader variable from `~/.bashrc`, so #192 as written would not close the gap alone. ADR-0013 point 5 assigns session state to that live-snapshot step, which is why it is not solved here.

## STOP discipline

Draft only until Check sign-off. The PR MUST NOT be marked ready before sign-off accepts.

Plan-review response: The review asked whether this bundle serves #301. That number is the harness's own feature number, printed in the review prompt; it is not this tracker item. The repository, branch and tracker record (`notes.json`) all match #295. `bashwalker-work-count` is the id of the registered doctor row in `pdca.toml` that probes the work counter of the pinned bashwalker 0.2.1. It is not a separate package. The bare launcher keeps its verdict on purpose: without a session snapshot, raising it would undo #293 and #294 rather than verify anything. The partial-fix wording, the per-row red, the pinned rejection bit, the bounded writer forms and the real-bash check were added in this revision. The publish step writes `Fixes #295`, so the human decides at sign-off whether the inherited-environment part is first recorded on #192 or in a new issue.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Restrict the `read` check to variable destinations. A display-only prompt beginning with `LD_` changed from `mutating` to `destructive` in both forms and origins, requiring stronger confirmation even though real Bash writes only the answer variable (`src/nl_shell/gate/parse.py:289`, `docs/design/architecture/08-crosscutting-concepts.md:89`, `independent-comparison.log:2`, `independent-comparison.log:11`, `independent-bash.log:3`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Count only the effective `printf -v` destination and pin the preservation case — real Bash writes to the final name, while the classifier counts a superseded loader-like name and unnecessarily requires explicit confirmation in both origins and launch forms. `src/nl_shell/gate/parse.py:317`, `docs/design/architecture/08-crosscutting-concepts.md:89`. Deferred, not addressed here: 10 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
