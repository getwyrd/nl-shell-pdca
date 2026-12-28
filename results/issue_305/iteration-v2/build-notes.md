# Build notes: issue 305, iteration 2

Base: `4786094`. Lines are those of the base unless marked "new".

## What the carry-forward asked for

- **Docs missing.** Now in the patch: policy-gate v1 §4.1 (`v1.md:157-160`, `:207`, `:275-278`,
  `:302`) and §5 (`:488-492`), `.oss-scanner/threat_model.md:282`, architecture §8.3
  (`08-crosscutting-concepts.md:70-72`). Last time these edits were denied; this time they went
  through. I ran the documented examples through the gate, and they match.
- **A redirect inside a forwarding text was ignored.** Honoured, not just documented. The cause was
  not `run_forwarded`: a text with a redirect is not followed at all. The gate then looks for whole
  words such as `sudo` beside the code it did not read (`code` -> `conservative`), and those words
  got the inherited feed. That code can redirect what it runs, so inheritance is not proven there.
  The same mistake affected `env -S 'xargs -r' sudo ls` and `xargs $o sudo ls`. All are fixed.

To do this I read the previous patch, notes and two review files in `iteration-v1/`.

## Change

- `rules.py:443` `_stdin(inv, fed)`: two new values for the feed a shell started with. `inherited` is
  fact 1 (walker says `terminal`), `copied` is fact 2 (walker says `unknown`, own fd 0 redirects are
  all `0` onto `0`). Both count as a feed for §5 (`:824`) and otherwise read like the walker's value.
  That keeps "opens a shell" and keeps the inner `-c` launcher recognised (`:982`, `:996`, `:1315`).
- `_unproven` (new line `rules.py:453`) turns them back into the walker's value beside unread code
  (`:698`, `:850`), for an `xargs` with an unreadable option (`:867`) and for the unsplit words of a
  split string (`:1038`). A feed the command itself gets is unaffected, so nothing rejected today is
  lost.
- `rules.py:742`: `bash -c TEXT` (#301) hands its feed to the one command in complete text.
- `rules.py:824` uses `settle`, so a feed also counts before an end-of-options marker
  (`bash -c 'sudo rm -- -f $x' <<< y`).
- `__init__.py:178-212`, `:261`, `rules.py:523`, `:1143`: carry the fact inward beside `cwd_unplaced`.

Ruled out: replacing `terminal` by `feed` in nested text. It drops "opens a shell" and stops the
inner launcher being recognised (the brief's trap).

## For sign-off

- **Pipes and expanding feeds into `bash -c TEXT` are rejected too** (`echo y | bash -c 'sudo ls $x'`).
  The brief's scope says "here-feed", §5 and ADR-0015 also name pipes, and the text is read either
  way. Newly rejects typed input.
- **Less is rejected than in iteration 1.** In a script, `bash -c '"$@"' _ sudo ls`,
  `env sh -c '$0 ls' sudo`, `A=1 env -S 'nice' sudo ls` and `eval sudo ls` do read the feed in bash,
  but the gate cannot prove it. They stay `privileged` and unrejected, as on the base.
- **Conservative rejections:** `{ sudo ls <&0; } </dev/null` and `exec </dev/null; sudo ls <&0`
  (accepted by the brief), and `find -ok sudo ls`, where GNU find gives the command `/dev/null`. The
  direct form of the last is rejected today too. Exempting it needs a new policy field.
- Other gaps, in the threat model: function bodies, `$x ls`, `{ sudo ls; } <&0`, `0<&0-`.

## Integration cases

The probes show #298, #300 and #301 on the base, so all three cases are included.

## Evidence

- `engine/scripts/run-verify.sh`: PASS. Production hunks reverted: 64 of 243 fail. With them: all pass.
- `engine/scripts/run-suite.sh`: **red in this sandbox**, 7034 passed, 5 failed, in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. The log shows `PermissionError` from their
  sockets, which the sandbox blocks. I did not run the base here; the previous notes report the
  same 5 there. Check must confirm the suite outside the sandbox. After this run I only added four
  test cases and edited docs.
- Base against patched classifier: 25,289 generated inputs, both origins. No lower class, no lost
  reason or rejection. The only reason added is `forbidden stdin feed`.
- Real bash 5.3.9 under the launcher, 259 scripts with `readlink /proc/self/fd/0` for `sudo ls`. The
  gate differs from bash only in the conservative rejections and gaps above, in
  `0>&0` on a background command (rejected, reads `/dev/null`), and in `0<&1` where stdout was a pipe.
- I undid 11 parts of the change one at a time. The tests catch 10. The other (`rules.py:982`) has no
  effect with the shipped policy: every argv row has the same value for `terminal` and `no_command`.
- The target has no formatter. gitleaks on the patch, link and ADR checks: clean. The full
  pre-commit hook was not run.

## Refuting the test

- (a) Genuine red? Yes: 64 failures with the production hunks reverted.
- (b) Production path? Yes: every case calls the public `nl_shell.gate.classify`.
- (c) Fixture includes the fault? Yes: the real `ubuntu-26.04` policy and the feeds from the issue.

The "must not gain" cases pass on the base by design. They fail when the matching guard is removed.

## Leftovers

`.scratch305/` in the worktree holds my comparison scripts. It is untracked and not in the patch.
