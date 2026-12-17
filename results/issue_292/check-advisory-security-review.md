# Security review (advisory): gate-classify-literal-bash-stdin (#292)

**Attacker-reachable inputs this diff touches:** the command text given to `nl_shell.gate.classify`. With `proposal` origin this is model output (threat model, "Where untrusted input enters", item 5). The relevant parts are the outer redirect list of the clean Bash launcher and the bytes of its literal here-string or here-document. The patch now assesses those bytes as the nested script. The new `literal_stdin` row in `targets/ubuntu-26.04/commands.toml:407` is reviewed target data, which is trusted, so it is not an attacker input.

The property at risk is "a privileged or destructive step is classed lower" (High): this patch is the first to lower a verdict from `destructive` with `runs code the gate cannot read` to an ordinary class, for stdin scripts. I tried to find a stdin script, or a redirect arrangement, that gets a verdict below what direct execution of the same script would get. I ran about 40 crafted strings through the patched public classifier (the harness venv, `bashwalker==0.2.1`, typed and proposal origins). I found nothing to report.

## What I checked

- **Feed selection, `src/nl_shell/gate/rules.py:308` (`_literal_stdin`).**
  - Partly quoted and expanding delimiters stay opaque or are rejected as unparseable proposals: `<<'EO'F`, `<<"$x"`, `<<EOF`, `<<-'EOF'` and a space after `<<`.
  - Any redirect that is not on fd 0 returns `None`, so the script stays opaque: `2>&1`, `> /tmp/x` and `3<<<`.
  - Redirect order follows bash. `<<< 'true' <<'EOF'⏎export SUDO_PROMPT=x⏎EOF` rejects. `<<'EOF' <<< 'true'` with the same body is `mutating` and not rejected, which is correct because bash never reads the overridden body.
  - The launcher conditions hold: a prefix assignment, `time`, `timeout`, `nice`, `exec`, `command`, an extra `LC_ALL=C` in the `env` prefix, and `sudo -u nobody` all keep the opaque floor, and `sudo` also rejects.
- **Whole-script proof, `rules.py:324-348` (`preserves_script_stdin`).**
  - Comparing the source to the argv rejects any statement containing quoting, expansion or control syntax: `export PATH=$(…)`, `` `id` ``, `~`, `a*`, `${x:=y}`, `a{b,c}`, `"a"`, `$HOME`, `export PATH` with no `=`, `export BASH_ENV=x` (which also rejects a proposal) and `true && …`.
  - Splitting on `;` or newline only ever produces a count mismatch, which is opaque. It never certifies a statement.
  - `export PATH=a#b` is certified, which is correct: in bash a `#` inside a word does not start a comment.
  - The `/usr/bin/env -i … /usr/bin/true` chain is certified only as the whole script, and only with absolute paths (`rules.py:346`). This closes the bare-name PATH-lookup gap from iteration 5. The `__init__.py:198` hook only calls `raise_to`, so it can never lower a verdict.
- **Launcher gating, `rules.py:623` and `:770`.** The old `-c` path still requires terminal stdin and no redirects. The stdin path requires the argv to match `--norc` exactly, so `-c 'true' <<< 'true'` and `-s arg <<< 'true'` stay opaque. Elevation is still excluded (`not elevated`), and the `sudo` feed rejection still applies.
- **Shared bounds.** The nested assessment uses the same `walk_budget` and `command_budget`. The mixed `-c` and stdin pairs reach decision C, as the tests show.
- **Patch tests.** `tests/test_gate_bash_stdin.py` covers the attacker-relevant cases, not only the friendly path:
  - uncertain feeds and contexts;
  - input readers, locale exports, control constructs, comments, bare-name and non-absolute `env` chains, and chains that are not standalone;
  - independent rejections inside an uncertain script;
  - descriptor rejection;
  - elevated feeds;
  - origin-specific parse verdicts for untrusted delimiters;
  - shared budgets.

  C4 shows the new test red without the production change (27 of 165 fail) and green with it. T3 passes.

## Findings

No finding. The inputs above reach `rules.classify` → `literal_command` → the nested `_assess` with `stdin_policy`. I checked feed selection, redirect order, launcher context, elevation, statement certification, executable resolution and shared budgets. No crafted input got a lower class or lost a rejection compared with direct execution of the same script. Nothing in this diff worsens the known gaps listed in the threat model.

<!-- pdca:leaf-complete -->
