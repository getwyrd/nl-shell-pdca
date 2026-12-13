# Adversarial review — issue 204 / gate-command-table-engine (iteration 9)

Inputs: patch.diff, brief.md, check-gates.json, gate-logs/. All path:line references are to `$PDCA_TARGET` with the patch applied. I re-ran the probes with the instance `.venv` (bashwalker 0.2.0), so the toolchain was available.

## The evidence: the green leg is red, and the code cannot fix two of the causes

- NEEDS-HUMAN [human] — **The brief asks for two typed results that the command layer cannot tell apart, so C4 and T3 cannot go green as specified.** `gate-logs/C4-verify.log` shows 3 failures, all in `test_feed_erased_by_walker` (`tests/test_gate_commands.py:232-237`): typed `echo x | $x tee /x`, `git log | $PAGER` and `cat <<E | $x tee /x` come out `privileged`, `rejected=False`, with no feed reason. The brief requires these to be rejected (`brief.md:259`). The same brief also requires typed `$x -i` and `$EDITOR f` to be *not* rejected (`brief.md:260`, asserted at `tests/test_gate_commands.py:261`). I dumped the bashwalker 0.2.0 `Invocation` for `$x -i` and for the `$x` in `echo x | $x tee /x`. They are field-for-field identical: `stdin=Stdin('unknown')`, `redirects=()`, `assignments=()`, and no pipeline position. The walker reports `unknown` stdin for *every* invocation on a line that has a non-literal command word. Even the literal `echo` in `echo x | $x tee /x` gets `unknown`, while it gets `terminal` in `echo x | sudo tee`. So `rules.classify(invocation)` at `src/nl_shell/gate/rules.py:399` has no fact that separates the two cases. The one-line fix, mapping `unknown` to `possible-feed` in `unreadable()` at `rules.py:202` the way `frame()` does at `rules.py:283`, would turn the three failures green but reject typed `$x -i` and `$EDITOR f`, which breaks `:261`. The other fix needs more than the brief allows. The brief limits `__init__.py` to "only passing `origin` … already on the invocation" (`brief.md:328-329`) and freezes `parse.py`/bashwalker (`brief.md:337-339`). A human has to choose one of these:
  - accept over-rejection of typed `$x …` on unknown stdin;
  - widen scope so `__init__.py` passes pipeline facts;
  - move these three cases to the recorded gaps until getwyrd/bashwalker exposes feed provenance.

  The builder already wrote this gap into the spec (§4.1 diff: "Bashwalker 0.2.0 can report the same unknown stdin fact … decision D cannot distinguish those typed cases"). But the builder kept the brief's assertions in the test, so the gate stays red. This contradiction is in the Plan, so iterating Do will not resolve it.

- NEEDS-HUMAN [human] — **The brief's fixed `TARGET_ID` constant breaks an existing repo invariant test, so T3 stays red.** `gate-logs/T3-suite.log:176`: `tests/test_targets.py::test_no_os_name_in_package_code` fails on `src/nl_shell/gate/command_table.py:10: TARGET_ID = "ubuntu-26.04"`. That test (`tests/test_targets.py:677-689`) bans `ubuntu|26\.04` anywhere in `src/nl_shell/**.py`. The brief explicitly requires "`TARGET_ID = "ubuntu-26.04"` a module-level constant" (`brief.md:271-273`). It also forbids the obvious alternative of discovering the only folder under `targets/`. Splitting the string to dodge the regex would be gaming the test. A human has to decide which wins: move the id into data (for example a pointer file under `targets/`), or carve out an exception in the invariant test. Either way, the brief and the repo disagree.

- In short, C4 and T3 are not red because of an engine logic slip. Both are brief-vs-reality conflicts. A further `[impl]` auto-iterate on these two gates will reproduce the same failures.

## The fix: argv attacks I could not refute

- I tried about 130 proposals against `rules.py` and `commands.toml`. All of these were rejected, so I could not break them:
  - sudo option and long-prefix tricks: `--preserve-env bash`, `-k -- bash`, `-iu root`, `-D`/`-R`/`-C`/`-T`, `--std`/`--a`/`--pr`.
  - wrapper chains: env `-i`/`-u`/`-C`/`-S`, `nice --`, `timeout -k`, `stdbuf`, `setsid -w`, `flock`, `watch`, `exec -c`/`-l`, `command`, `builtin`, `time`.
  - opaque wrappers, caught by decision A: `chrt`, `ionice`, `taskset`, `nsenter`, `strace`, `ltrace`.
  - xargs append (`-0 -o`, `-d`, `-a`).
  - the attempt-8 sign-off cases: systemd-run `-d` and `-p User=root`, machinectl options before the verb.
  - the su, pkexec, doas and run0 variants.

  The attempt-6/7/8 carry-forward fixes hold.

## The fix: a concrete bypass inside class 1

- NEEDS-HUMAN [impl] — **`capsh` runs a shell but has no row, so `sudo capsh --` is not rejected.** `targets/ubuntu-26.04/commands.toml` and `inventory.toml` have no `capsh` row or entry, but `/usr/sbin/capsh` is on this host. `capsh --` execs `/bin/bash`, and `capsh -- -c …` passes the rest to bash. Proposal `sudo capsh --` gives `privileged`, `rejected=False` ("not allowlisted", "elevates privileges"). That is a root shell with no further interaction. It falls under class 1 as the brief words it: "Every binary on the target that … runs a shell … has a row" (`brief.md:107-108`). It also falls under "elevation reaches inner commands" (`brief.md:56-61`), which only fires for words that name a row (`rules.py:217-224`). The harvest criteria in `scripts/harvest_inventory.py` cannot see `capsh`: it is not setuid, not in `/etc/shells`, and not in a shells/interpreters dpkg section. The fix is a `capsh` row (no command / `--` opens `$SHELL` with a `runs-text` bash tail) plus a named entry in the harvest list. Add proposal `sudo capsh --` to the elevation regressions. (`sudo capsh --user=root --` is already rejected, only through the undeclared-option rule.)

- NEEDS-HUMAN [human] — **The class-1 harvest defines "runs a shell" too narrowly for interactive shell escapes.** These proposals are all `privileged`, `rejected=False`, and each one reaches an interactive root shell in one keystroke sequence: `sudo vi` (`:!sh`), `sudo less /etc/shadow` (`!sh`), `sudo man man` (pager `!sh`), `sudo nano` (^R^X), `sudo systemctl edit x` and `sudo visudo` (editor), `sudo journalctl` (pager), `sudo git -p help` (pager), `sudo socat - exec:bash`, `sudo ssh localhost`. Every one of these binaries is present on the host, and none has a row. The brief says "every binary … that runs a shell" has a row (`brief.md:107`), but the harvest list (`brief.md:111-116`) only covers setuid binaries, shells and interpreters. The `sudo` row is `privileged`, so this is not a class lowering. It is a gap in the "a proposal is rejected for a root shell" property, and the spec does not record it among the §4.1 gaps. A human should decide whether pagers and editors (GTFOBins shell-escape) belong in class 1 now or get recorded as a gap with an issue number.

## The verdict: overclaims in the patched docs

- NEEDS-HUMAN [impl] — **The spec's §5 list says decision-D pipe rejection is in force, while §4.1 says it cannot be applied.** The §5 bullet added in `docs/design/specs/policy-gate/v1.md` ("a pipe, here-document or here-string whose consumer is `sudo` … or an unreadable command word (decision D)") states the rejection without qualification. The new §4.1 gap ("Bashwalker 0.2.0 can report the same unknown stdin fact … decision D cannot distinguish those typed cases") says the opposite. The engine behaviour matches §4.1: typed `git log | $PAGER` is not rejected. The §5 bullet should point at the §4.1 gap so the spec does not overclaim. This is the same pattern the brief already called out for `threat_model.md:134-135`. Whichever way the first finding is decided, this wording needs to follow it.

<!-- pdca:leaf-complete -->
