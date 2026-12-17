# Advisory security review: issue 284 (classifying literal Bash text)

**Attacker-reachable inputs this diff touches:** the model's proposal and typed text (threat model "Where untrusted input enters" item 5, which covers code given in a literal argument or on shell stdin), session state reached through `eval` (item 4), and the child Bash's inherited environment (item 3). All three now reach `_assess_program` (`src/nl_shell/gate/__init__.py:192`) and `_Assessment.literal_program` (`src/nl_shell/gate/rules.py:390`). The new nested walks are charged to `parse.WalkBudget` (`src/nl_shell/gate/parse.py`). Stdin replay changed in `rules._stdin` (`src/nl_shell/gate/rules.py:281`).

## Findings

- NEEDS-HUMAN [human] — **No current severity (latent; would be High once #192 or #190 land as they stand). `src/nl_shell/gate/__init__.py:242` and `:244`.** Invocations from a nested program, whose text the proposer controls, now go through `live.resolve(invocation, verdict)` and `sensitive.check(invocation)`. Nothing passed with them marks that they run in the child Bash, not the session. Today both stages are stubs (`live.py:15`, `sensitive.py:12`), so nothing is exploitable now. But the child's command lookup differs from the session snapshot:
  - `env -i` drops `PATH`. On the 26.04 host, `env -i /usr/bin/bash --noprofile --norc -c 'echo "$PATH"'` prints `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`.
  - `HOME` is unset.
  - The session's functions and aliases are absent.

  Suppose #192 resolves `ls` inside `/usr/bin/env -i /usr/bin/bash --noprofile --norc -c 'ls'` against the session snapshot. It would vouch for the binary the *session* resolves, not the one the child runs. That means "what is checked differs from what runs", and possibly "privileged step classed lower". The threat model already lists §7/§8 as outstanding (`threat_model.md:253`), but that entry does not mention this nested-context gap. A human should decide whether to record now that nested invocations need a child-context marker (for example, carrying `_Program` or `TextContext` into the live and sensitive stages), so that #192 and #190 can't resolve them against the session by default. This is a cross-slice boundary decision, not something the builder can fix here.

## What I checked with no finding

I ran the real pinned walker on the patched tree, using the harness venv with `-I` and `target/src` on the import path. For top-level stdin, I also compared against `HEAD` (the pre-fix base).

- **Startup proof.** Body inspection only happens when all of these hold:
  - the command word is literally `/usr/bin/env`;
  - `-i` or `--ignore-environment` is its only option;
  - the next word is literally `/usr/bin/bash`;
  - the only flags before `-c` or `-s` are `--noprofile` and `--norc`.

  Every other form keeps the opaque floor (decision B): `nice env …`, `/tmp/env`, extra bash flags, `-c --`, `-s -`, `$'…'` bodies, and non-literal positionals.

  I confirmed the remote-shell rc risk with strace: `/usr/bin/env -i /usr/bin/bash -c true` with a socket as stdin opens `/etc/bash.bashrc` and `~/.bashrc`. The guard at `rules.py:413` keeps that form opaque (tried with `</dev/tcp/127.0.0.1/22` and `exec 0</dev/tcp/…`). The existing test case `/usr/bin/env -i /usr/bin/bash -c true <input` (`tests/test_gate_text.py:105`) would fail if the guard were removed.
- **Which text gets classified is the text that runs.** For `-s` with several stdin redirects (`<<<'sudo id' <<<'true'`, a heredoc followed by a here-string, a pipe overridden by a here-string), the gate classifies the *last* redirect. Real bash does the same (it prints `B`/`B`/`H` for the matching echo probes). A here-string followed by `0<&2` or `0</dev/stdin` stays opaque.
- **Elevation and proposal rejections still hold.**
  - `sudo /usr/bin/env -i … -c 'true'` as a proposal is rejected with "proposal runs executable text under elevation".
  - `eval eval 'sudo true'` as a proposal is rejected.
  - Inner `sudo` is `privileged`.
  - `enable -n`/`-f`, `hash -p`, `BASH_CMDS`, `alias` together with `expand_aliases`, `set -o posix`, `PS4`/`BASH_ENV` assignments, `trap '<action>' EXIT` and `trap -- …` all keep decision B or reject the proposal. None of them lets the body be classed lower.
- **§5 feeds.**
  - A pipe or here-string into a clean-start `-c` or `-s` program keeps "forbidden stdin feed" at an inner `sudo`, including through `eval`, `{ }`, `( )`, `&`, functions, loops, `$( )`, `0<&1`, `0</dev/stdin`, `2<&0 0<&2`, and `exec </dev/null` (the last is a conservative false positive).
  - `</dev/null` and `<&-` correctly break the feed.
  - Over a matrix of 204 top-level feed, recipient and redirect combinations, verdicts are identical to the base, so the `_stdin` rewrite does not weaken top-level §5.
- **Rule 4 working directory.** `cd "$d"; <clean> -c 'true >sda'` and the same through a nested `eval` still reject the relative redirect for both origins. A `cd` inside the body before a non-leading `eval` keeps the opaque floor.
- **Resource bounds.** Every nested body is a strict substring of its parent (or a join of literal words from it), so nesting always ends and never grows the input beyond 8 KiB. Walks share one `WalkBudget`. When the remaining budget is 0, bashwalker refuses at the first node (`core.py:1560`, `work > max_work`). The 682×2 pair and the leading-`eval` overflow return `privileged`, rejected, with reasons exactly `("could not class", "work budget exceeded")` for both origins. A single 682 invocation still fits on a fresh classification.
- **Characters in reasons.** Non-literal (`$'…'`) bodies are never decoded into nested text. Heredoc and here-string bodies come from source that has already passed the §1.1 hidden-character check. So no new path lets raw control characters into reasons.
- **Not filed (known gap, out of scope).** Runtime command-word binding inside proven text drops from the opaque `destructive` floor to the top-level verdict. For example, `<clean> -c 'cd /tmp; PATH=.:/usr/bin ls'` is now `mutating`. That matches the identical top-level text and falls under #285, which the updated threat model names (`threat_model.md:249`). The patch applies the same policy as top level, as the brief requires, and widens nothing beyond it.
- **Test coverage of attacker-reachable cases.** `tests/test_gate_text.py` uses both origins throughout and covers:
  - feed laundering and its replacements (`</dev/null`, `0<&-`);
  - inner-redirect rejection of fd 3 (the control channel);
  - the elevated-wrapper and positional rejections;
  - inner syntax errors;
  - `trap … EXIT`;
  - the Rule 4 working-directory carry-forward;
  - both budget-exhaustion shapes.

  The test suite (T3) passes: 2254 passed. The bundle test (C4) fails on the pre-fix base (68 failures) and passes with the fix (`gate-logs/C4-verify.log`, `gate-logs/T3-suite.log`).

Overall: no implementation defect found. The only item is the latent nested-context boundary for the future live and sensitive stages, which needs a human decision above.

<!-- pdca:leaf-complete -->
