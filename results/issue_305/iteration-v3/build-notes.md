# Build notes: issue 305, iteration 3

Base: `4786094`. Line numbers are those of the base. I started from the iteration 2 patch, which
passed the gates, and read its notes, review and adversary report in `iteration-v2/`.

## What the carry-forward asked for

**1. `find -ok` / `-okdir` gained a rejection for a feed the child never gets.** Fixed. The cause was
wider than those two actions: the gate assumed that every wrapper passes its stdin on. A script feed
no longer counts for these commands:

| Form | What the command gets | How I know |
|---|---|---|
| `find -ok`, `-okdir` | `/dev/null` | run in real bash, `find(1)` |
| `xargs -a -` (the adversary's P3) | `/dev/null` | run in real bash |
| `systemd-run` without `--pipe`, `--pty`, `--pty-late`, `--scope` | `/dev/null` | `systemd-run(1)` and `systemd.exec(5)` only, **not run** |
| `setsid xargs sudo ls`, `setsid sh -c '"$@" </dev/null' _ sudo ls` | `/dev/null` | run in real bash |
| `find $x -ok sudo ls \;` | depends on `$x` | not provable |

`-exec`, `-execdir`, `xargs -a FILE` and `systemd-run --pipe` still gain the rejection. With a feed
of their own (`find . -ok sudo ls \; <<< y`) all forms stay rejected, as on the base.

**2. The threat model's gap list read as complete.** It now says it is a list of examples and
includes the adversary's four cases. I ran every example through the gate.

## Change

- `rules.py:443` `_stdin`: two values for the feed a shell started with. `inherited` is fact 1 of the
  brief, `copied` is fact 2 (`<&0`). Both count for §5 (`:824`) and otherwise read like the walker's
  value. That keeps "opens a shell" and keeps the inner `-c` launcher recognised (`:982`, `:996`,
  `:1315`).
- `_unproven` (new, beside `_stdin`) drops the inherited feed where it is not proven: beside unread
  code (`:698`, `:850`, `:1037`), for `xargs` options (`:867`, `:938`), for `find` (`:1154`, `:1176`),
  for `systemd-run` (`:862`) and after a wrapper's name among an unclassified command's words (`:616`).
- `commands.toml:192`, `:269`: which options keep stdin and which `find` actions replace it, as two new
  option effects, `stdin-keep` and `stdin-null` (`rules.py:57`). No new policy field.
- `rules.py:742`: `bash -c TEXT` (#301) hands its feed to the one command in complete text.
- `__init__.py:177-212`, `:261`, `rules.py:523`, `:1143`: carry the fact inward beside `cwd_unplaced`.
- Docs: `v1.md:160`, `:207`, `:277`, `:302`, `:491`; `threat_model.md:282`;
  `08-crosscutting-concepts.md:70`.

Ruled out:

- Replacing `terminal` by `feed` in nested text: it drops "opens a shell" and stops the inner launcher
  being recognised (the brief's trap).
- Only documenting `find -ok` as a false positive: round 2 did that and it was sent back.
- Leaving `systemd-run` as a documented false positive: it is the same mistake, and the fix is two code
  lines and one policy line.

## For sign-off

- **Pipes and expanding feeds into `bash -c TEXT` are rejected too** (`echo y | bash -c 'sudo ls $x'`).
  The brief's scope says "here-feed". §5 and ADR-0015 also name pipes. This newly rejects typed input.
- **An unclassified command counts as passing stdin on**, so a script with `echo sudo` or
  `grep sudo f` is now rejected when typed. The direct form (`echo sudo <<< y`) already is.
- **Accepted false positives:** `{ sudo ls <&0; } </dev/null` and `exec </dev/null; sudo ls <&0`.
- **Remaining gap:** ordinary forms such as `exec 2>/dev/null; sudo ls` stay `privileged` without the
  rejection, because the walker does not establish their stdin. See the threat model.

## Integration cases

The probes show #298, #300 and #301 on the base, so all three cases are included.

## Evidence

- `engine/scripts/run-verify.sh`: PASS. 86 of 317 fail with the production hunks reverted, all pass
  with them.
- `engine/scripts/run-suite.sh`: **red in this sandbox**, 7112 passed, 5 failed, all in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. The sandbox refuses Unix sockets
  (`PermissionError`). The unpatched base fails the same 5 here. Check must confirm the suite outside
  the sandbox.
- Base against patched classifier, 114,380 generated inputs, both origins: no lower class, no lost
  reason or rejection, and `forbidden stdin feed` is the only reason added.
- Real bash 5.3.9 under the launcher, 159 scripts with `readlink /proc/self/fd/0` for `sudo ls`: the
  only new rejections where bash had replaced the feed are the accepted `<&0` forms. Two rows show
  nothing: `select` waits for input, and `stdbuf` cannot write to `/tmp` in this sandbox.
- I undid 33 parts of the change one at a time. The tests catch 31. The other two have no visible
  effect today: the walker check at `rules.py:742` (only `eval`, `source` and `trap` reach it, and they
  add nothing there) and `:982` (every row has the same value for both cases).
- Docs link, ADR index and immutability checks: clean. gitleaks on each touched file and the patch:
  clean. The target has no formatter. The full pre-commit hook was not run, since it needs staging.

## Refuting the test

- (a) Genuine red? Yes: 86 failures with the production hunks reverted.
- (b) Production path? Yes: every case calls the public `nl_shell.gate.classify`.
- (c) Fixture includes the fault? Yes: the real `ubuntu-26.04` policy and the feeds from the issue.

The "must not gain" cases pass on the base by design. They fail when the matching guard is removed.

## Leftovers

`.scratch305/` in the worktree holds my comparison scripts and two copies of the base. It is untracked
and not in the patch. The docs check left one unreferenced commit object in the target's object store,
as the `host-docs` gate does.
