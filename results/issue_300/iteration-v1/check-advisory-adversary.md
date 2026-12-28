# Adversarial review: issue 300

The red→green evidence holds. The fix has two holes. In both, a shell the input itself redirects to another file, or another library, loses the unreadable-code floor. On the pre-fix base every command below is `destructive` with `runs code the gate cannot read`. With the patch it is `mutating`, `not allowlisted`, unrejected, in both origins. I ran the shell behaviour with bash 5.3.9 and GNU xargs 4.10.0, using a harmless marker script named `sh`.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:731`: `xargs --process-slot-var=NAME` sets an environment variable in the child, and the new `reviewed` test accepts any literal option value. Two failing cases:
  - `xargs --process-slot-var=PATH sh -c '$0' true` starts the child with `PATH=0`. With an executable `./0/sh` present, xargs ran that file and not dash.
  - `xargs --process-slot-var=LD_LIBRARY_PATH sh -c '$0' true` makes the loader search `./0`. With a junk `./0/libc.so.6`, `sh` failed with `error while loading shared libraries: 0/libc.so.6: file too short`, so a crafted library there would be loaded. The clean launcher behind the same option fails the same way in `/usr/bin/env`.

  This breaks the brief's rule that forwarding obeys #295's launch-environment rule, and the claim in `docs/design/specs/policy-gate/v1.md:255` that a literal option value is enough. No test covers the option. Suggested fix: withhold `reviewed` when this option is present, and add both cases to the opaque controls.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:363`: `changes_path` misses builtins that write or unset `PATH`. It relies on `_NAME_WRITERS` (`src/nl_shell/gate/parse.py:280`), which omits `mapfile`, `readarray` and `wait -p`, and it does not match a subscripted name. These inputs lose the floor:
  - `wait -p PATH; sh -c '$0' true` (`wait -p` unsets its variable when no job is reported)
  - `mapfile -t PATH <<< x; sh -c '$0' true`, and `readarray` likewise
  - `read 'PATH[0]' <<< /x; sh -c '$0' true` and `printf -v 'PATH[0]' /x; sh -c '$0' true`

  In every one of these cases bash ran `./sh` from the working directory. The spec promises the opposite for a bare name: the input must neither write `PATH` nor use `unset` (`docs/design/specs/policy-gate/v1.md:243`). `test_unproven_shell_stays_opaque` covers only `export`, `read PATH` and `unset`. Suggested fix: recognise these writers and compare the name before `[`, with the cases as opaque controls.

## Attempted and not refuted

- **Evidence.** I re-ran the bundle test: 1102 pass with the fix; 502 fail and 600 pass on the pre-fix base. This matches the C4 log. The tests call the public `gate.classify`. The 600 that pass on both sides are preservation guards, as the brief says. I did not re-run the whole suite; T3's log shows it green.
- **#285 guards.** The bundle's cases for unquoted, glob and array discarded slots, and for the `{} +` terminator, pass.
- **Forwarded code in builtins.** Subscript substitutions (`let`, `test -v`, `printf -v`, `read`, `declare`, `unset`, `wait -p`), `enable -f`, `mapfile -C`, `complete -C`, `bind -x`, `trap`, `eval` and `.` all keep the opaque reason through `sh` and the launcher.
- **Other `PATH` and lookup changes.** Namerefs, `BASH_CMDS`, `for`/`select` variables, `${PATH:=…}`, `getopts`, `let`, `set -k`, a prefix `PATH=` and a subshell `PATH=` keep the floor.
- **xargs replacement.** `-I%` combined with `-l` or `-L1` stays opaque. `-i` alone, or after `-I`, is classed correctly.

<!-- pdca:leaf-complete -->
