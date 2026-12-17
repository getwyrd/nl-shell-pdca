# Advisory security review — issue 284 (gate-classify-literal-bash-text)

**Attacker-reachable inputs touched:** the command string classified by `nl_shell.gate.classify`, which is the model's proposal (threat model "Where untrusted input enters" item 5) and typed input. The patch adds three new paths that read this string: (a) the literal `-c` operand of the reviewed clean launcher, (b) its literal here-string or here-document script on stdin, and (c) a single literal `eval` operand. All three can now lower a result that used to sit on the `destructive` "runs code the gate cannot read" floor (`src/nl_shell/gate/rules.py:420-454`, `src/nl_shell/gate/__init__.py:240-299`). The patch also changes the per-classification work budgets (`src/nl_shell/gate/parse.py:213-225`, `rules.py:344-347`).

Rubric: `.oss-scanner/threat_model.md` (§"What must hold": "The gate assumes nothing is safe until it has proof"; severity scale "How we rate severity"). AGENTS.md has no reviewer protocol or tracked deferrals that bear on this patch.

## Findings

**No finding.** I found no input that the patched gate rates lower than what bash would actually run, and no input that lets a rejection or the opaque floor drop when it should not. Gate-log evidence: C4 is red before the fix (38 of 302 failed) and green after. T3 (the whole suite) is green. T2 confirms that the threat model and spec §4.1 were updated alongside the change.

## What I checked

I ran each probe through the patched `gate.classify` from `$PDCA_TARGET/src`, using the harness venv, for both origins. Where a comparison mattered, I also ran it against the unpatched base.

- **Privileged or destructive text inside the launcher keeps its class.**
  - `-c 'sudo rm -rf /'` gives `privileged` with "requests elevation" and "recursive removal".
  - `-c 'rm -rf ~'` gives `destructive`.
  - `-c 'eval sudo\ rm\ -rf\ /'` gives `privileged`.
  - `-c 'f() { sudo rm -rf /; }; f'` gives `privileged`.
  - `<<< 'echo "$(sudo rm -rf /)"'` gives `privileged` and rejected.
  - `sudo` inside a stdin script is always rejected with "forbidden stdin feed", because the script stream counts as an unknown feed (`rules.py:363`, `_UNKNOWN_FEED`).
- **Session-altering and parse-altering constructs inside the text.**
  - `alias`, `shopt -s expand_aliases`, `trap`, `set -o posix` and `enable -f` all keep their walker "unparseable" verdicts. Proposals are still rejected.
  - Inner `BASH_ENV=… /usr/bin/bash -c` keeps both the opaque floor and the rejection.
- **Descriptor rule (property 4) holds through nesting.** These all stay rejected: inner `echo ok 3>x`, `>&3` and `> /proc/self/fd/3`, plus an outer `3>x`.
- **Launcher matching cannot be stretched.** Each of the following falls back to `destructive` with the opaque reason:
  - `-ec`, `-- -c`, `-c true --` and `-c a -c b`
  - `--norc --norc`, `$'…'` and `"$(…)"` operands
  - an extra `X=1` after the env prefix, a duplicated `LC_MESSAGES=C`, and `/outside/env`
  - `rbash`, plus the wrappers `time`, `command`, `exec` and `builtin`
  - `sudo -u root <launcher>`: the forwarding at `rules.py:453` needs sudo to have no options at all (`args == words`).
- **`env -i LC_MESSAGES=C -- …` checked, not a finding.** The gate rates `/usr/bin/env -i LC_MESSAGES=C -- /usr/bin/bash --noprofile --norc -c 'sudo rm -rf /'` (and the `BASH_FUNC_true%%=…` variant) as `mutating`. It does not see the payload, because it treats `--` as the child's command word. The unpatched base gives the same result. It also matches the target's real binary: on this Ubuntu 26.04 host, uutils `env` 0.10.0 tries to run `--` and exits 127 ("env: '--': No such file or directory"). The same happens for `-C` and `-u` after an assignment. Nothing runs, so the label is not wrong.
- **Stdin-script stream integrity, the iteration-8 sign-off concern.** All of these keep the opaque reason:
  - `read -r`, `exec 0<input`, bare `cat`, `$(cat)` and `` `cat` `` inside the script
  - `eval 'read x'` and `eval /usr/bin/bash`
  - `select`, and a nested launcher with no feed of its own
  - an outer `0<input` or `0<&-` after the feed
  - the child-bash forms `-c 'exec 0<input; <launcher>'` and `-c 'eval "exec 0<x; <launcher>"'`
- **Cases that correctly stay ordinary.**
  - Writes like `echo hi >&0` do not trigger the floor. Bash opens a here-doc or here-string fd read-only, so the write fails and cannot change the script.
  - Of several stdin redirects, only the last is used. `<<< 'rm -rf ~' <<< true` gives `mutating`, which matches bash: the later `true` wins.
- **Elevation through nesting.** `sudo <launcher> -c 'rm -rf /'` as a proposal is now `privileged` and confirmable rather than rejected. That is the same verdict as direct `sudo rm -rf /`, which is what the brief's invariant asks for ("participates in the full policy under its original … elevation"). A privileged tainted proposal still goes through clean-room re-derivation downstream, so I'm not reporting this as a finding.
- **Resource exhaustion and crashes (property 5).**
  - Nested texts are never longer than their parent. Each one is size-checked and walked under the remaining shared `max_work`, which is set before the walk starts (`parse.py:221-222`). The `pending` queue only grows through `evaluate`, and every call there is charged by `spend`.
  - Running out of either budget raises `GateFailure`, which gives decision C.
  - `tests/test_gate_text.py` `test_walk_budget` checks the limits actually passed to the walker (`[4096, 4075, 2037]`), not just the final verdict. `test_command_budget` covers the command budget. Both also show the budget resets between calls.
- **Test coverage of the attacker-reachable case.** The new tests cover hostile cases, not just the friendly path:
  - unproven startup state and option fallbacks (`test_unproven_context_or_operand`, 28 forms)
  - stream consumers (`test_script_parser_may_lose_input`, `test_nested_stdin`)
  - rejections that must survive nesting (`test_outer_redirect`, `test_elevation`, `test_inherited_sudo_feed`)
  - passing the selected target's policy through to the nested text (`test_nested_policy_uses_selected_target`)

<!-- pdca:leaf-complete -->
