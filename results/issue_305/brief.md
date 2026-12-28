# Brief — issue 305 / gate-inherit-stdin-feed-in-nested-script

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file.
> `L` below is the full reviewed launcher
> `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`. `OPAQUE` is the reason
> `runs code the gate cannot read`, `FEED` the reason `forbidden stdin feed`. Every sample is
> inert text passed to the classifier; nothing here is executed.

- **Slug:** gate-inherit-stdin-feed-in-nested-script
- **Defect:** When the gate reads a script that a shell gets on its stdin, the commands in that script inherit the same feed, but the nested walk starts afresh and does not know about it. The §5 rejection of a feed into an elevating command therefore never fires: `L <<< 'sudo ls'` is `privileged` but not rejected, while `sudo ls <<< x` is rejected with `FEED`. The same happens for a feed into `bash -c TEXT` when decision B′ reads the text. This is a missed hard rejection, not a regression. [Issue #305](https://github.com/getwyrd/nl-shell/issues/305).
- **Success criterion:** New cases in `tests/test_gate_bash_stdin.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both the `typed` and `proposal` origin. Every input under "Must be refused" gives `privileged`, `rejected=True`, with `FEED` and `requests elevation` among its reasons (for the two end-of-options cases, `FEED` and `OPAQUE`). Every input under "Must not gain the refusal" has no `FEED` reason and keeps the class and rejection it has on the base. Every input under "Already refused" stays so. On all of them, every reason the input has on the base is still present.
- **Falsifiability:** Red on the folded base `4786094` in the ordinary `.venv` pytest that `C4-verify` runs; no VM, sudo or live shell is involved. Confirmed at Plan by running every case below through the classifier on that revision: none under "Must be refused" has the `FEED` reason there, in either origin. The cases use existing public API only, so the red leg imports and runs after the production hunks are reverted. The "Must not gain" cases pass on the base by design; they guard against overreach.
- **Invariant to restore:** In text that a shell with an established feed runs, an elevating command is refused unless the gate proves that its stdin is something other than that feed, at any nesting depth and for either origin. "Elevating command" here means the recipients §5 names: the target rows with `feed = true` (`sudo`, `sudoedit`, `doas`, `pkexec`, `su` and their aliases) and an unreadable command word. `systemd-run` and `run0` are `privileged` but are not recipients; they matter only for the stdin they give their command. Learning about the feed may only raise a verdict: no input gets a lower class or loses a reason or rejection. Sources: the walker's published contract, "Consumers MUST treat `unknown` as the worst case … as a pipe where a pipe is the danger" (`bashwalker/core.py:124-125`, 0.2.1), repeated in `.oss-scanner/threat_model.md:219-220`; policy-gate v1 §5 (feed to an elevating or possibly elevating unreadable command, at the invocation that receives it) and §Versioning (lowering a class needs v2); ADR-0015 point 5 (pipe, here-document or here-string); ADR-0013 point 6 (either origin).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** 298, 300, 301
- **Ordering note:** The cases for split strings (#298), forwarding scripts (#300) and `bash -c TEXT` (#301) need those changes. All three are accepted and folded on `4786094`; their PRs #314, #313 and #315 are still open. #295 is merged. Line numbers below are from `4786094`.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** Apply the invariant to scripts read from a here-string or here-document by `L`, to further `-c` strings and stdin scripts inside them, to the split strings and forwarding scripts read there, and to a feed into `bash -c TEXT` whose complete text decision B′ reads. For the last one, a pipe and an expanding here-string or here-document count as well as a literal one, and the end-of-options cutoff of B′ does not hold the feed refusal back. Update in the same patch: policy-gate v1 §4.1 and §5, the matching paragraphs of `.oss-scanner/threat_model.md`, and architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md:70`), as `AGENTS.md` (Docs currency) requires. / out of scope: what the direct form of a command does today, including `sudo ls &`, `which sudo <<< y` and `L -c 'sudo ls' <<< x` in the root input; which scripts count as stream-preserving (#306); reading any text the gate does not read today; the expanding-text form of B′ (`bash -c "sudo ls $x" <<< y`), where only completed options count; changing or re-implementing the pinned walker; ADR edits; the wider test backlog (#304).
- **Repro instruction:** On the base, call `nl_shell.gate.classify("/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'sudo ls'", target_id="ubuntu-26.04", origin="typed")`. It returns `privileged`, `rejected=False`, reasons `OPAQUE`, `requests elevation`, `not allowlisted`. Compare `sudo ls <<< x`: `privileged`, `rejected=True`, including `FEED`.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-0.2.1`
- **Test file:** tests/test_gate_bash_stdin.py
- **Citations expected:** Do must cite path:line on the base for every change. Peer callsite for carrying an outer fact into nested text: `cwd_unplaced`, `src/nl_shell/gate/__init__.py:197-214`. Peer for a name that is only data to a command: the `query-names` effect that `command -v` uses, `src/nl_shell/gate/rules.py:818-820`. Places that read stdin today: `rules.py:443` (`_stdin`), `:743` (B′ text), `:824` (feed rejection), `:982` and `:996` (opens a shell), `:1315` (launcher).
- **Prior-art check (triage cycles):** Searched by path (`gate/__init__.py`, `gate/rules.py`, `commands.toml`, the test file, policy-gate v1, the threat model). Merged: #282 added the §5 feed rule, #294 the readable stdin script, `faf4a6d` carried the outer cwd inward but not stdin, #312 the loader floor. Open PRs on these paths: #313, #314, #315, all on the base. Closed-unmerged PRs on these paths: none. Related open issues: #304, #306.
- **Disposition hint:** likely-fix
- **Milestone / ADRs:** M1 — 26.04 reference system. ADR-0013, ADR-0015, ADR-0029.
- **Threat-model inputs:** model proposals and typed commands reaching the policy gate, and what may feed sudo's stdin. This changes what is rejected, so it is a human-only sign-off item.

## What changed since the rejected attempt

Iteration 3 refused only where inheritance was proven and let every `unknown` pass. This brief
turns that around: **refuse unless a replacement is proven.** `iteration-v3/` has working code for
carrying the feed inward, keeping "opens a shell" and keeping the inner launcher recognised. Its
default, and the exceptions that followed from it, are what was rejected.

## What proves that the feed does not reach the command

This is the complete list. Anything else counts as the feed.

1. **Its own redirects.** Read in order, they leave descriptor 0 closed or on a literal file path.
   `/dev/stdin` names the feed, also when spelled `/dev//stdin`, `/dev/./stdin` or `//dev/stdin`,
   which the redirect rules accept today. `<&0` keeps what was there before it. Any other copy
   (`<&2`, `0<&0-`) proves nothing.
2. **The target's row for a wrapper** says that it gives its command another stdin: `xargs` unless
   its last `-a` names a file other than `-`; the command of `find -ok` or `-okdir`; `systemd-run`
   without `--pipe`, `--pty`, `--pty-late` or `--scope` (or their short forms). Every word of the
   wrapper before the command must be literal and every option one that the row declares. So
   `systemd-run --pip sudo ls` is refused: systemd accepts that abbreviation, the row does not.
3. **The same rows directly after `setsid`.** `setsid` starts its first operand, so
   `setsid xargs sudo ls` is not refused. This is a reviewed fact of the target, and it holds only
   when the wrapper is the very next word. No other unclassified command has such a fact: there, a
   word that names a wrapper, a shell or another program may be data and proves nothing. So
   `flock xargs sudo ls` (`xargs` is the lock file) and `flock bash sudo ls` are refused, and so
   are `setsid -w xargs sudo ls` and `ionice xargs sudo ls`, as accepted false positives. `setsid`
   gets no row of its own; its class and reasons stay as they are.
4. **A command to which the name is only data**, from a short reviewed list for the target: `echo`,
   `printf`, `test`, `[`, `type`, `which`, `ls`, `grep`, `apt`, `apt-get`, `dpkg`, and `man` when no
   word starts with `-` (`man -P sudo` runs its operand). Nothing else is on the list. It holds only
   in a script that `L` runs, since `L` clears inherited functions and `PATH`, and only when the
   statement has no prefix assignment. It removes the feed refusal and nothing else: class, other
   reasons and the rejection of proposals stay.

Rules 2, 3 and 4 trust a program by its name. In a script they hold only while the script leaves
that name alone: the walk trusts the script (this already covers `source`, `eval`, `hash -p`,
`alias` and `enable`), it defines no function, `may_change_path` (`parse.py:614`) is false, and it
writes no loader variable (`writes_variable`, `parse.py:601`).

Behind a wrapper with a row, such as `env` or `timeout`, rules 1, 2 and 4 apply to the command it
starts. Behind `env`, rule 4 needs an `env` without options and assignments, because they can change
which program the name finds or what is loaded into it. Behind an unclassified command, also
`setsid`, rule 4 does not apply: `setsid which sudo` is refused.

## Acceptance cases

What bash passes on was checked at Plan in bash 5.3.9 on Ubuntu 26.04.1 with
`readlink /proc/self/fd/0` in place of `sudo ls`. The `systemd-run` modes were checked at the last
sign-off with systemd 259. `S` runs as `L <<< '<S>'` unless the case is written out.

**Must be refused:**

- Plain: `sudo ls`, `doas ls`, `pkexec ls`, `true; sudo ls`, `sudo ls | cat`, `(sudo ls)`,
  `if true; then sudo ls; fi`, `echo $(sudo ls)`, `sudo ls <&0`, `exec sudo ls`; and `sudo ls` once
  as a `<<'EOF'` here-document.
- Stdin the walker reports as `unknown`: `exec 2>/dev/null; sudo ls`, `$x ls`, `eval sudo ls`,
  `source f; sudo ls`, `f() { sudo ls; }; f`, `sudo ls | cat &`, `{ sudo ls; } <&0`,
  `sudo ls 0<&0-`, `echo $((x)); sudo ls`.
- The feed by name: `sudo ls </dev/stdin`, `sudo ls </dev//stdin`, `sudo ls <//dev/stdin`.
- Wrappers: `env sudo ls`, `nohup sudo ls`, `setsid sudo ls`, `flock f sudo ls`,
  `flock bash sudo ls`, `flock /bin/sh sudo ls`, `flock xargs sudo ls`, `strace -o sh sudo ls`, `xargs -a f sudo ls`,
  `xargs $o sudo ls`, `find . -exec sudo ls \;`, `find $x -ok sudo ls \;`,
  `systemd-run --pipe sudo ls`, `systemd-run --pty sudo ls`, `systemd-run --scope sudo ls`,
  `systemd-run --pip sudo ls`, `systemd-run $o sudo ls`.
- Text read inside the script: `L <<< "L -c 'sudo ls'"`, `L -c "L <<< 'sudo ls'"`,
  `L <<< "env -S 'sudo ls'"`, `L <<< "sh -c '\$0 ls' sudo"`.
- B′, any feed: `echo y | bash -c 'sudo ls $x'`, `bash -c 'sudo ls $x' <<< y`,
  `bash -c 'sudo ls $x' <<< "$y"`, and `bash -c 'sudo ls $x'` with an unquoted `<<EOF`
  here-document whose body is `$y`.
- B′ past the end-of-options cutoff: `bash -c 'sudo rm -- -f $x' <<< y` and
  `bash -c 'sudo -- -S $x' <<< y`. The stdin of `sudo` is settled before its first argument. Only
  `FEED` and the class it brings are added; without a feed both stay `destructive`, not rejected.
- Data names that do not qualify: `setsid which sudo`, `man -P sudo ls`,
  `echo() { sudo ls; }; echo sudo`, `PATH=/tmp; echo sudo`, `echo sudo; sudo ls`,
  `env PATH=/tmp which sudo`, `env LD_PRELOAD=/x which sudo`, `hash -p /tmp/x which; which sudo`,
  `source f; which sudo`, `export LD_PRELOAD=/x; which sudo`; for rule 2, `PATH=/tmp; xargs sudo ls`; and
  `echo y | bash -c 'which sudo vim $x'`, because that shell can inherit a function `which`.

**Accepted false positives, also refused.** These commands get another stdin, but nothing the
gate has reviewed or the walker publishes tells them apart from the cases above: `sudo ls &`,
`{ sudo ls; } </dev/null`, `{ sudo ls <&0; } </dev/null`, `exec </dev/null; sudo ls`, `sudo ls <&2`,
`sh -c '$0 ls </dev/null' sudo`, `setsid -w xargs sudo ls` and `ionice xargs sudo ls`. The user can put `</dev/null` on the command itself. Say so in
the spec text.

**Must not gain the refusal:**

- Rule 1: `sudo ls </dev/null`, `sudo ls </tmp/f`, `sudo ls <&-`, `sudo ls <&0 </dev/null`,
  `sudo ls </dev/null <&0`, `exec 2>/dev/null; sudo ls </dev/null`, `sudo ls </dev/null &`,
  `$x ls </dev/null`, `eval sudo ls </dev/null`, `L <<< "L -c 'sudo ls </dev/null'"`.
- Rules 2 and 3: `xargs sudo ls`, `xargs -a - sudo ls`, `find . -ok sudo ls \;`,
  `systemd-run sudo ls`, `setsid xargs sudo ls`, `setsid find . -ok sudo ls \;`, and
  `bash -c 'xargs sudo ls $x' <<< y`.
- Not a recipient: `systemd-run ls`, `systemd-run --pipe ls` and `run0 ls` in a script. They keep
  `requests elevation` and stay `privileged`, not rejected.
- Rule 4: `which sudo`, `man sudo`, `man 8 sudo`, `apt install sudo`, `apt-get install -y sudo`,
  `dpkg -l sudo`, `echo sudo`, `printf %s sudo`, `type sudo`, `grep -r sudo /etc`,
  `ls -l /usr/bin/sudo`, `[ -x /usr/bin/sudo ] && true`, `env which sudo`, `timeout 5 which sudo`,
  `exec 2>/dev/null; which sudo`, `cd /tmp; which sudo`.
- No feed: `sudo ls`, `sudo ls &`, `exec 2>/dev/null; sudo ls` and `L -c 'sudo ls'` in the root
  input; `bash -c 'sudo ls $x'`; `bash -c 'sudo ls $x' </tmp/f`.
- Nothing elevating: `L <<< 'true'` still equals direct `true`; `exec 2>/dev/null; true` stays
  `destructive`, not rejected.

**Already refused; must stay so:** `echo x | sudo ls` and `sudo ls <<< y` in a script; `sudo ls <<< y`,
`which sudo <<< y`, `flock bash sudo ls <<< y`, `setsid xargs sudo ls <<< y` and `$x ls <<< y` in the
root input.

**Reasons that must survive.** With stdin `terminal`, a bare shell-opening command contributes
`opens a shell`; with a feed it takes the unreadable-code path instead (`rules.py:982`, `:996`).
`L <<< 'su'`, `L <<< 'sudo su'` and `L <<< 'sudo bash'` must be refused with `FEED` and still carry
`opens a shell`, `requests elevation` and `OPAQUE`.

**Trap: the inner launcher.** `L -c TEXT` is recognised only when stdin is `terminal`
(`rules.py:1315`). If the feed simply replaces that value, the inner `L -c 'sudo ls'` stops being
read and the verdict falls from `privileged` to `destructive`. Inside a nested script it must stay
recognised when the walker reports `terminal` and it has no redirect of its own. In every other
case it is recognised exactly as today: `L -c 'sudo ls' <<< x`, `echo x | L -c 'sudo ls'`, and in a
script `L -c 'sudo ls' </dev/null` and `exec 2>/dev/null; L -c 'sudo ls'` all stay `destructive`,
not rejected, with `OPAQUE`. `L <<< "L -c 'true'"` stays `destructive`, not rejected.

**Do not pin:** a data name behind a forwarding script or a split string.

## What the documents must say

- §4.1: the invariant, the four proofs and the conditions on names, the accepted false positives, the launcher exception and its
  limit, and that pipes and expanding feeds count for B′ text. The sentence "A feed to `SHELL` is
  not carried into `TEXT`" no longer holds. Say that the data list and the
  `setsid` fact are part of the target's reviewed policy, and that the cutoff of B′ does not hold back
  the feed refusal.
- §5: who receives a feed in nested text, with a reference to §4.1.
- Threat model: the same rule from the attacker's side, and what stays open: a bare
  data name (`which`) or wrapper name (`xargs`) that the default `PATH` finds as a replaced program;
  a function that a B′ shell inherits under the name of a wrapper; a literal path that is a symlink to the feed; text the gate does not read (`sh -c 'sudo ls'`,
  `bash -c 'sudo ls' <<< y`), which shows no elevation and keeps the `destructive` floor; and the
  expanding-text form of B′. Do not present examples as a complete list.

## STOP discipline

Draft only until Check sign-off. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review responses

- Plan-review response (B′ scope): stands. The accepted brief of #301 leaves this feed to #305 ("Carrying an established feed into nested text is #305, which builds after this slice"), and the last sign-off asked this brief to state which feeds count. The spec sentence the finding cites comes from #301 and is replaced here. It goes beyond the tracker text; the human confirmed it at Plan (see below).
- Plan-review response (recipients): revised. The invariant names the §5 recipients, and `systemd-run` and `run0` are pinned on their own.
- Plan-review response (B′ tests): revised. An expanding here-document and two end-of-options cases are pinned; the refusal applies past the cutoff.
- Plan-review response (wrapper word behind an unclassified command): revised. Only `setsid` with the wrapper as its next word counts; `flock xargs sudo ls` is now refused and pinned.
- Plan-review response (issue label): stands. This bundle is #305 and #301 is a prerequisite. The base for the acceptance run is the folded `4786094`, not `origin/main`.
- Plan-review response (name as data): revised. Rules 2 to 4 require that the script leaves name lookup and loader variables alone, and rule 4 behind `env` requires no options or assignments. Bare names stay, because the last sign-off objected that `which sudo`, `man sudo`, `apt install sudo` and `echo sudo` could no longer be confirmed, and asked for them in the acceptance cases. The absolute-path sentence in §4.1 is about which scripts preserve their input; here the class stays `privileged`, and the remaining risk goes into the threat model.
- Confirmed by the human at Plan, 2026-12-27: the B′ feed is in scope; `setsid -w xargs sudo ls` and `ionice xargs sudo ls` are accepted false positives inside a script; and a replaced program found under a bare name such as `which` is an accepted, documented risk. This settles the plan only. Check sign-off of the result stays open.

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — T5 Judgment — Assert preservation of the folded-base reasons for the same command and origin. The test for ordinary nested scripts compares a different root input, and several groups check only selected reasons or the absence of the feed reason. The green suite can therefore miss a reason removed from the original verdict (brief.md:11, tests/test_gate_bash_stdin.py:339, tests/test_gate_bash_stdin.py:362, tests/test_gate_bash_stdin.py:509).; `src/nl_shell/gate/rules.py:1325`: **the feed reaches `sudo` after a `find … {} +` action, and the gate does not refuse it.**; `src/nl_shell/gate/rules.py:769`: **a loader variable set through a systemd property is missed.**; `src/nl_shell/gate/parse.py:172`: **rule 1 accepts relative names that can be the feed (minor).**; **High** `src/nl_shell/gate/rules.py:766` and `targets/ubuntu-26.04/commands.toml:203`. Whoever steers a proposal can supply service settings through `systemd-run --property`. The new stdin proof clears trust in the child’s program name for loader settings passed through `--setenv`, while `--property` has no corresponding effect. A service `Environment` property can change what code the child loads. In a mode that forwards stdin, the gate can still use the child’s name to clear the inherited feed, losing the §5 hard refusal. Add a classifier-only parity test beside `tests/test_gate_bash_stdin.py:408` that supplies the same inert loader setting through a service property and expects `forbidden stdin feed` for both origins.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the iteration 5 design and tests; change only the following. 1. `find` (`src/nl_shell/gate/rules.py:1381`, `:681`): where an expansion may turn an option value into an action, an unreadable command word must also get `forbidden stdin feed`, as a written-out `sudo` already does. Today a fed script `x="! -name"; y=sudo; find . $x -name -exec $y ls \;` is only `destructive` and not refused, although bash passes the feed on. Test it for both origins. 2. `dpkg` (`targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:748`; AI-decided, overrides proof rule 4 of the brief): no data-name exemption when a `dpkg` word starts with `--` or is not literal, because `--pre-invoke su` runs `su` with the feed. Refuse `dpkg --configure -a --pre-invoke su` with `FEED`; `dpkg -l sudo` must still not gain it. Update `docs/design/specs/policy-gate/v1.md:250`. 3. Work limit (`src/nl_shell/gate/rules.py:722`, `:1321`): do the second `find` reading only when an action contains a `+`. In a fed script, a `find -exec` with 128 `/usr/bin/env -i` prefixes before `/usr/bin/true` must keep its base verdict and reasons; today it exhausts the command budget, is refused and loses them. 4. Docs: list scripts with a backslash-newline as an accepted false positive (`docs/design/specs/policy-gate/v1.md:267`, `:290`), e.g. a line-wrapped `apt install -y vim \⏎ sudo`.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the iteration 5 design and tests; change only the following.
  1. `find` (`src/nl_shell/gate/rules.py:1381`, `:681`): where an expansion may turn an option value into an action, an unreadable command word must also get `forbidden stdin feed`, as a written-out `sudo` already does. Today a fed script `x="! -name"; y=sudo; find . $x -name -exec $y ls \;` is only `destructive` and not refused, although bash passes the feed on. Test it for both origins.
  2. `dpkg` (`targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:748`; AI-decided, overrides proof rule 4 of the brief): no data-name exemption when a `dpkg` word starts with `--` or is not literal, because `--pre-invoke su` runs `su` with the feed. Refuse `dpkg --configure -a --pre-invoke su` with `FEED`; `dpkg -l sudo` must still not gain it. Update `docs/design/specs/policy-gate/v1.md:250`.
  3. Work limit (`src/nl_shell/gate/rules.py:722`, `:1321`): do the second `find` reading only when an action contains a `+`. In a fed script, a `find -exec` with 128 `/usr/bin/env -i` prefixes before `/usr/bin/true` must keep its base verdict and reasons; today it exhausts the command budget, is refused and loses them.
  4. Docs: list scripts with a backslash-newline as an accepted false positive (`docs/design/specs/policy-gate/v1.md:267`, `:290`), e.g. a line-wrapped `apt install -y vim \⏎ sudo`.
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision: one more build round, to close the brace gap (point 1) "and others that make sense". The choice of points 2 to 5 is AI-decided under that instruction. Keep the iteration 6 design and tests; change only the following. All scripts below run as `L <<< '<S>'`, line numbers are from the iteration 6 patch. 1. Braces, main fix (`src/nl_shell/gate/rules.py:1358-1361`, `:1401-1411`): a brace list whose source shows the action or the command must not hide the feed. The gate compares the whole word (`{x,-exec}`) with the exec actions, so it judges none of the words after it. Add `forbidden stdin feed`, `privileged` and the rejection for both origins, and keep every base reason, for: - `find . -name {x,-exec} sudo ls \;` - `y=sudo; find . -name {x,-exec} $y ls \;` - `y=sudo; find . -maxdepth 0 {-exec,env} $y ls \;` - `find . {-exec,sudo} ls \;` and `find . -name {x,-exec,sudo} ls \;` (the list also holds the command) The same applies to `-execdir`, and to a list that only builds the action, such as `-exe{c,c}` as an option value. 2. Braces behind a wrapper: `timeout {5,sudo} ls` has `requests elevation` but no `forbidden stdin feed`, so typed input can still be confirmed. In real bash the command gets the feed. Refuse it for both origins. `env {-i,sudo} ls` and `nohup {sudo,ls}` are refused already; pin them. 3. Do not overreach. These keep their exact base verdict and reasons in both origins; pin them: `find . -name {a,b} -name sudo`, `find . -name {x,-name} sudo`, `find /usr/{bin,sbin} -name x`, `find /usr/{bin,sbin} -exec true \;`. A variable that holds the whole action (`find . -name $x sudo ls \;`) stays the documented gap. 4. Docs, no code: name these open gaps in the residual list of `.oss-scanner/threat_model.md` and in policy-gate v1 §4.1. (a) An unreadable command word behind a forwarding script: `y=sudo; sh -c '"$@"' _ "$y" ls` and `sh -c '$0 ls' "$y"`. The gate needs a literal command word there. (b) `y=sudo; xargs -a {f,-E} x $y ls`, beside the listed `xargs -a $x -I $y ls`. Also make the §4.1 sentence on an expansion that becomes an action ("The word after it then counts as a command") match what the code does after points 1 and 2. 5. Work limit, docs only: do not change the allowance or the readings for it. State in policy-gate v1, where the command allowance is described, that the extra reading for the feed spends the same allowance. So a harmless fed command with about 126 or more chained `/usr/bin/env -i` prefixes can be refused with only the budget error, in `(find . -exec … {} +)`, `setsid find . -exec … \;` and `bash -c '… $x' <<< y`. It fails closed. This is an explicit exception to "no input loses a reason" in the brief. `test_long_find_action_keeps_its_verdict` must stay green, and point 1 must not lower these limits. Leave the refusal of relative files named `stdin` or `0` as it is.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision: one more build round, to close the brace gap (point 1) "and others that make sense". The choice of points 2 to 5 is AI-decided under that instruction. Keep the iteration 6 design and tests; change only the following. All scripts below run as `L <<< '<S>'`, line numbers are from the iteration 6 patch.
  1. Braces, main fix (`src/nl_shell/gate/rules.py:1358-1361`, `:1401-1411`): a brace list whose source shows the action or the command must not hide the feed. The gate compares the whole word (`{x,-exec}`) with the exec actions, so it judges none of the words after it. Add `forbidden stdin feed`, `privileged` and the rejection for both origins, and keep every base reason, for:
     - `find . -name {x,-exec} sudo ls \;`
     - `y=sudo; find . -name {x,-exec} $y ls \;`
     - `y=sudo; find . -maxdepth 0 {-exec,env} $y ls \;`
     - `find . {-exec,sudo} ls \;` and `find . -name {x,-exec,sudo} ls \;` (the list also holds the command)
     The same applies to `-execdir`, and to a list that only builds the action, such as `-exe{c,c}` as an option value.
  2. Braces behind a wrapper: `timeout {5,sudo} ls` has `requests elevation` but no `forbidden stdin feed`, so typed input can still be confirmed. In real bash the command gets the feed. Refuse it for both origins. `env {-i,sudo} ls` and `nohup {sudo,ls}` are refused already; pin them.
  3. Do not overreach. These keep their exact base verdict and reasons in both origins; pin them: `find . -name {a,b} -name sudo`, `find . -name {x,-name} sudo`, `find /usr/{bin,sbin} -name x`, `find /usr/{bin,sbin} -exec true \;`. A variable that holds the whole action (`find . -name $x sudo ls \;`) stays the documented gap.
  4. Docs, no code: name these open gaps in the residual list of `.oss-scanner/threat_model.md` and in policy-gate v1 §4.1. (a) An unreadable command word behind a forwarding script: `y=sudo; sh -c '"$@"' _ "$y" ls` and `sh -c '$0 ls' "$y"`. The gate needs a literal command word there. (b) `y=sudo; xargs -a {f,-E} x $y ls`, beside the listed `xargs -a $x -I $y ls`. Also make the §4.1 sentence on an expansion that becomes an action ("The word after it then counts as a command") match what the code does after points 1 and 2.
  5. Work limit, docs only: do not change the allowance or the readings for it. State in policy-gate v1, where the command allowance is described, that the extra reading for the feed spends the same allowance. So a harmless fed command with about 126 or more chained `/usr/bin/env -i` prefixes can be refused with only the budget error, in `(find . -exec … {} +)`, `setsid find . -exec … \;` and `bash -c '… $x' <<< y`. It fails closed. This is an explicit exception to "no input loses a reason" in the brief. `test_long_find_action_keeps_its_verdict` must stay green, and point 1 must not lower these limits.
  Leave the refusal of relative files named `stdin` or `0` as it is.
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 7 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision: one more narrow build round, limited to the brace handling added in iteration 7. Keep the iteration 7 design, tests and docs; change only the following. All scripts below run as `L <<< '<S>'`, line numbers are from the iteration 7 patch. 1. Stall (`src/nl_shell/gate/rules.py:396`, called from `:781` and `:1127`; `src/nl_shell/gate/braces.py:16`): brace scanning is not charged to the command allowance, and a list that makes more than 1,024 words is scanned again by every wrapper, because `lru_cache` does not cache the exception. `"env " * 200 + "true" + (" " + "{a,b}" * 11) * 60` (about 4 KB, nothing elevating) takes 20 s on the patch and 0.02 s on the base, for a proposal too. Charge the scan steps to the shared allowance, remember lists that were not followed, and do not expand lists after a wrapper's own words until one of its own lists shows a command. Add a test that bounds the work for this input without depending on wall-clock time. `test_long_find_action_keeps_its_verdict` and the documented prefix limits must not get worse. Make the *Work limits* text in policy-gate v1 match. 2. Letter ranges (`src/nl_shell/gate/braces.py:146`): the gate escapes the backslash that a range between `Z` and `a` makes, but bash leaves it unquoted, so it quotes the next character and disappears. In bash 5.3.9 `left{Y..a..3}right` gives `leftright` as its middle word, and `{a..Z..5}sudo` gives `asudo sudo`. So `flock {a..Z..5}sudo ls` and `find . -name {a..Z..5}-exec sudo ls \;` hide a real command or action and are only `destructive`, not refused. Refuse both with `forbidden stdin feed` for both origins, keep every base reason, and add such ranges, with text after the list, to the comparison with real bash. 3. `find` (`src/nl_shell/gate/rules.py:1411`): `find x -name {x,-exec$z} sudo ls \;` is not refused, although bash passes the feed on when `z` is empty. A word made by a brace list that is not literal and may be an exec action must count as one, for `-exec`, `-execdir` and the `-ok` forms as their rules say. Refuse it for both origins. The point 3 cases of the iteration 7 instruction (`find . -name {a,b} -name sudo` and the others) must keep their exact base verdict, and `find . -name $x sudo ls \;` stays the documented gap. Do not change the `apt`/`apt-get` exemption: apt 3.2.2 rejects a hook given as a separate word (`-o DPkg::Pre-Invoke::= su` fails with "Invalid operation su"), and a hook in a configuration file or inside a longer word is text the gate does not read, which is a documented gap. Leave the refusal of relative files named `stdin` or `0` as it is. Prior art is checked for `gate/parse.py`, `gate/braces.py` and architecture §8.3: no pull request on these paths was closed unmerged.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision: one more narrow build round, limited to the brace handling added in iteration 7. Keep the iteration 7 design, tests and docs; change only the following. All scripts below run as `L <<< '<S>'`, line numbers are from the iteration 7 patch.
  1. Stall (`src/nl_shell/gate/rules.py:396`, called from `:781` and `:1127`; `src/nl_shell/gate/braces.py:16`): brace scanning is not charged to the command allowance, and a list that makes more than 1,024 words is scanned again by every wrapper, because `lru_cache` does not cache the exception. `"env " * 200 + "true" + (" " + "{a,b}" * 11) * 60` (about 4 KB, nothing elevating) takes 20 s on the patch and 0.02 s on the base, for a proposal too. Charge the scan steps to the shared allowance, remember lists that were not followed, and do not expand lists after a wrapper's own words until one of its own lists shows a command. Add a test that bounds the work for this input without depending on wall-clock time. `test_long_find_action_keeps_its_verdict` and the documented prefix limits must not get worse. Make the *Work limits* text in policy-gate v1 match.
  2. Letter ranges (`src/nl_shell/gate/braces.py:146`): the gate escapes the backslash that a range between `Z` and `a` makes, but bash leaves it unquoted, so it quotes the next character and disappears. In bash 5.3.9 `left{Y..a..3}right` gives `leftright` as its middle word, and `{a..Z..5}sudo` gives `asudo sudo`. So `flock {a..Z..5}sudo ls` and `find . -name {a..Z..5}-exec sudo ls \;` hide a real command or action and are only `destructive`, not refused. Refuse both with `forbidden stdin feed` for both origins, keep every base reason, and add such ranges, with text after the list, to the comparison with real bash.
  3. `find` (`src/nl_shell/gate/rules.py:1411`): `find x -name {x,-exec$z} sudo ls \;` is not refused, although bash passes the feed on when `z` is empty. A word made by a brace list that is not literal and may be an exec action must count as one, for `-exec`, `-execdir` and the `-ok` forms as their rules say. Refuse it for both origins. The point 3 cases of the iteration 7 instruction (`find . -name {a,b} -name sudo` and the others) must keep their exact base verdict, and `find . -name $x sudo ls \;` stays the documented gap.
  Do not change the `apt`/`apt-get` exemption: apt 3.2.2 rejects a hook given as a separate word (`-o DPkg::Pre-Invoke::= su` fails with "Invalid operation su"), and a hook in a configuration file or inside a longer word is text the gate does not read, which is a documented gap. Leave the refusal of relative files named `stdin` or `0` as it is.
  Prior art is checked for `gate/parse.py`, `gate/braces.py` and architecture §8.3: no pull request on these paths was closed unmerged.
- Full previous attempt preserved in `iteration-v7/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 8 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision: one more narrow build round. Keep the iteration 8 design, tests and docs; change only the following. Line numbers are from the iteration 8 patch. Scripts run as `L <<< '<S>'`. 1. Plus-sign ranges (`src/nl_shell/gate/braces.py:161`): bash does not count a zero after a `+` as padding, so `{+01..+05}` gives `1` to `5`, but the gate makes `001` to `005`. Refuse `flock run{+00..+00} $y ls` with `forbidden stdin feed` for both origins, as `flock run0 $y ls` is, and keep every base reason. `{+01..05}` stays padded, because `05` is. In the comparison with real bash (`tests/test_gate_bash_stdin.py:964`), cover every pair of range ends that combines no sign, `+` or `-` with zero, one or two leading zeros. 2. Word splitting (`src/nl_shell/gate/rules.py:402`, `:1437`): an unquoted expansion can split a word of a brace list. When the source shows the action beside the expansion, count it as an action. Refuse `z=" "; y=sudo; find . -maxdepth 0 -name {.,-true$z-exec} $y ls \;` with `forbidden stdin feed` for both origins and keep every base reason. Do the same for `-execdir` and the `-ok` forms, as their rules say. The "do not overreach" cases of the iteration 6 carry-forward (`find . -name {a,b} -name sudo` and the others) keep their exact base verdict. 3. Docs only: an action that is wholly inside a variable (`{.,-true$z}` with `z=" -exec"`) stays a documented gap. Say in policy-gate v1 §4.1 and `.oss-scanner/threat_model.md` that this also holds inside a brace list. At `docs/design/specs/policy-gate/v1.md:635`, say that a short command can also use up the allowance, for example eight nested `find $x -exec`. Do not change the allowance. AI-decided: the line between points 2 and 3. A visible action is refused; one wholly inside a variable is not.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision: one more narrow build round. Keep the iteration 8 design, tests and docs; change only the following. Line numbers are from the iteration 8 patch. Scripts run as `L <<< '<S>'`.
  1. Plus-sign ranges (`src/nl_shell/gate/braces.py:161`): bash does not count a zero after a `+` as padding, so `{+01..+05}` gives `1` to `5`, but the gate makes `001` to `005`. Refuse `flock run{+00..+00} $y ls` with `forbidden stdin feed` for both origins, as `flock run0 $y ls` is, and keep every base reason. `{+01..05}` stays padded, because `05` is. In the comparison with real bash (`tests/test_gate_bash_stdin.py:964`), cover every pair of range ends that combines no sign, `+` or `-` with zero, one or two leading zeros.
  2. Word splitting (`src/nl_shell/gate/rules.py:402`, `:1437`): an unquoted expansion can split a word of a brace list. When the source shows the action beside the expansion, count it as an action. Refuse `z=" "; y=sudo; find . -maxdepth 0 -name {.,-true$z-exec} $y ls \;` with `forbidden stdin feed` for both origins and keep every base reason. Do the same for `-execdir` and the `-ok` forms, as their rules say. The "do not overreach" cases of the iteration 6 carry-forward (`find . -name {a,b} -name sudo` and the others) keep their exact base verdict.
  3. Docs only: an action that is wholly inside a variable (`{.,-true$z}` with `z=" -exec"`) stays a documented gap. Say in policy-gate v1 §4.1 and `.oss-scanner/threat_model.md` that this also holds inside a brace list. At `docs/design/specs/policy-gate/v1.md:635`, say that a short command can also use up the allowance, for example eight nested `find $x -exec`. Do not change the allowance.
  AI-decided: the line between points 2 and 3. A visible action is refused; one wholly inside a variable is not.
- Full previous attempt preserved in `iteration-v8/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 9 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision: one final narrow build round. Keep the iteration 9 design, tests and docs; change only the following. Line numbers are from the iteration 9 patch. Scripts run as `L <<< '<S>'`. 1. Long range numbers (`src/nl_shell/gate/braces.py:20-21`, `:168-169`): the patterns read at most 18 digits, and for a longer number `_range` returns None, which means "text". Bash 5.3.9 ignores leading zeros and expands the list, so the gate fails open. A body that has the shape of a number or letter range but holds an end or step with more digits than the scan reads must raise `Unfollowed`, so that the command is refused; reading the number without its leading zeros is fine too, if the padding width stays right. Refuse with `forbidden stdin feed`, for both origins and with every base reason kept: `flock {a..Z..0000000000000000005}sudo ls`, `setsid {a..Z..0000000000000000005}sudo ls`, `find . -name {a..Z..0000000000000000005}-exec sudo ls \;` and `y=sudo; flock run{+0000000000000000000..+0} $y ls`. 2. Test (`tests/test_gate_bash_stdin.py:1048-1066`): in the comparison with real bash, add ends and steps with 18, 19 and more digits, with and without a sign, for number and letter ranges. A list the gate does not follow counts as a pass there; a list it takes for text while bash expands it is a failure. At sign-off about 6,950 range forms were compared with bash 5.3.9: all 1,036 mismatches held a number of 19 or more digits, so no other change to the range reader is expected. 3. Docs only: the gate reads the first four and last four numbers of a range with more than eight, so an inner number can hide a name such as `run0` before an unreadable command word (`y=sudo; flock run{-10..10} $y ls`). Do not change the sampling. Correct the sentence "A brace list cannot hide an action or a command that it holds" in `.oss-scanner/threat_model.md:300`, and name this gap there and under *Open gaps* in policy-gate v1 §4.1. Check: the security-review leaf crashed on iterations 8 and 9 and last completed on iteration 7. The next sign-off needs a completed security review of the result. Stopping rule: this is meant to be the last round for brace handling. A later brace finding whose verdict is no worse than on the base goes to a follow-up issue, not to another build round.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision: one final narrow build round. Keep the iteration 9 design, tests and docs; change only the following. Line numbers are from the iteration 9 patch. Scripts run as `L <<< '<S>'`.
  1. Long range numbers (`src/nl_shell/gate/braces.py:20-21`, `:168-169`): the patterns read at most 18 digits, and for a longer number `_range` returns None, which means "text". Bash 5.3.9 ignores leading zeros and expands the list, so the gate fails open. A body that has the shape of a number or letter range but holds an end or step with more digits than the scan reads must raise `Unfollowed`, so that the command is refused; reading the number without its leading zeros is fine too, if the padding width stays right. Refuse with `forbidden stdin feed`, for both origins and with every base reason kept: `flock {a..Z..0000000000000000005}sudo ls`, `setsid {a..Z..0000000000000000005}sudo ls`, `find . -name {a..Z..0000000000000000005}-exec sudo ls \;` and `y=sudo; flock run{+0000000000000000000..+0} $y ls`.
  2. Test (`tests/test_gate_bash_stdin.py:1048-1066`): in the comparison with real bash, add ends and steps with 18, 19 and more digits, with and without a sign, for number and letter ranges. A list the gate does not follow counts as a pass there; a list it takes for text while bash expands it is a failure. At sign-off about 6,950 range forms were compared with bash 5.3.9: all 1,036 mismatches held a number of 19 or more digits, so no other change to the range reader is expected.
  3. Docs only: the gate reads the first four and last four numbers of a range with more than eight, so an inner number can hide a name such as `run0` before an unreadable command word (`y=sudo; flock run{-10..10} $y ls`). Do not change the sampling. Correct the sentence "A brace list cannot hide an action or a command that it holds" in `.oss-scanner/threat_model.md:300`, and name this gap there and under *Open gaps* in policy-gate v1 §4.1.
  Check: the security-review leaf crashed on iterations 8 and 9 and last completed on iteration 7. The next sign-off needs a completed security review of the result.
  Stopping rule: this is meant to be the last round for brace handling. A later brace finding whose verdict is no worse than on the base goes to a follow-up issue, not to another build round.
- Full previous attempt preserved in `iteration-v9/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
