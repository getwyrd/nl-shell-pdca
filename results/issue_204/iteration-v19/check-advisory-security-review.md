# Advisory security review — issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5), plus typed or edited text that carries untrusted content (items 2–3). All of it passes through the new command layer, `src/nl_shell/gate/rules.py` `classify` (via `src/nl_shell/gate/__init__.py:203-206`). The policy file `targets/ubuntu-26.04/commands.toml` is repository data. It is not attacker input.

Threat model rubric: `.oss-scanner/threat_model.md`, read first. I checked `AGENTS.md` and it has no reviewer-protocol deferrals. I ran the probes below against the patched target with the pinned `bashwalker==0.2.0` venv. Each line reads `origin cls rejected source reasons`.

## Findings

- NEEDS-HUMAN [impl] — **High** (a privileged or destructive step is classed lower; breaks "The gate rejects `sudo -S` … (ADR-0015)" and the brief's monotonicity rule, round-17 item 4). Location: `src/nl_shell/gate/rules.py:352-358` in the `_find` loop. The input is a model proposal, or typed text the user copied from untrusted content. In find mode, any argv word that `_whole()` cannot prove literal makes `action` `None`, and the loop then `continue`s. Unquoted expansions, ANSI-C `$'…'` words and mixed words like `-exec$X` all take this path. The rest of the argv never gets the whole-argument `conservative()` raise, and no uncertainty floor applies. Options rows do get that floor at `:461-465`, which is why `rm $'-rf' /` and `chmod $X` are correctly raised. So the known `find` row ends up below the same argv under an unknown command. Reproducers (classify, `target_id="ubuntu-26.04"`):
  - `proposal mutating rej=False "find . $X sudo -S true \;"`, but `proposal privileged rej=True "foo $X sudo -S true \;"`. This breaks monotonicity, and a §5 `sudo -S` is neither rejected nor classed privileged.
  - `proposal mutating rej=False "find . $'-exec' sudo -S true \;"`. Bash decodes `$'-exec'` to `-exec`, so sudo reads the password from stdin. The proposal is not rejected.
  - `proposal mutating rej=False "find . $'-exec' rm -rf / \;"` and `"find . $'-delete'"`. Both are destructive but classed mutating.
  - `proposal mutating rej=False "find . -exec$'' sudo -S true \;"`.
  - `proposal mutating rej=False "find . $X"`. `$X` can split into `-delete` or `-exec … ;`.

  Fix direction:
  1. In `_find`, when an argv word is not proven literal (or is only an ANSI-C-decoded value), raise to at least `destructive` with "indeterminate find action".
  2. Run `engine.conservative()` over the remaining argv, which gives the existing whole-argument elevation/§5 raise without parsing the text.
  3. Optionally, use the walker-published ANSI-C decoded value (`_whole(word, "ansi-c")`, as `_argument_name` already does) to recognise `-exec`/`-delete` conservatively.

  The patch's test (`tests/test_gate_commands.py:405-411` and the find cases at `:90-91` and `:132-135`) covers only literal find argv. It has no unreadable-word or ANSI-C find case, so the regression test should include the reproducers above for both typed and proposal origin.

## Checked, no finding

- **Trusted loading** (`rules.py:154-173`). The target ID must be plain. The policy loads only from `targets.TARGETS_ROOT`, resolved strictly. Escape through folder or file symlinks is rejected, reads are capped at 128 KiB, and the schema is strict, rejecting unknown keys and incomplete argv rows. Any failure raises `GateFailure`, which the gate turns into decision C at `gate/__init__.py:155-160`. Nothing reads cwd, environment or config paths. An omitted `target_id` fails closed: `confirm.py` defaults to `target_id=None`, which gives decision C and then "Command rejected."
- **Selected-target propagation.** `cli.py:103-115` passes the target to both REPL paths. `repl.py:267-269` assesses with the target, and edits made in the confirm loop go back through `_assess` (`repl.py:318-329`), so they are reclassified with the same target. The confirm path never classifies an edited command without the target.
- **§5 sudo grammar.** These are rejected for both typed and proposal origin: `sudo -S true`, `sudo -ES true`, `sudo -E -S true`, `sudo -lh localhost -S`, `sudo -u $X -S true`, `sudo $'-S' true` and `sudo $X true`. Literal and unreadable `find -exec`/`-ok` children (`find . -exec sudo -S true +`, `find . -ok sudo -S true \;`, `find . -exec "$C" -S true \;`) are also rejected. Unknown wrappers with unreadable child words (`env $X`, `nice $X`, `timeout 5 $X`, `xargs $X`) give `privileged`, and are rejected for proposals.
- **Resource use.** Recursion and work are bounded by `_MAX_DEPTH` and `_WORK_BUDGET` (`rules.py:19-20`, `spend()`). Exhaustion becomes decision C, and input over 8 KiB is still decision C before the parse.
- **Gate failures** (C4 and T3 red). The C4 log shows `test_reference_live_usage` failing in the test-side help parser on sudo.ws's wrapped usage line (`tests/test_gate_commands.py:304`). That is test and audit plumbing, not a classifier security defect, so I don't re-raise it here.
- **Threat model.** The stale command-layer stubs claim is replaced (`.oss-scanner/threat_model.md:231-239`). That text says "Every simple command is at least `mutating`" and that missing policy fails closed, which matches the code. It does not mention the find-mode gap above, so the gap must either be fixed or be recorded there.

<!-- pdca:leaf-complete -->
