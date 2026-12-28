# Build notes: issue 305

## OPEN: the patch holds no documentation changes

NEEDS-HUMAN external dependency: permission to edit the docs — the required updates to policy-gate v1 §4.1/§5, architecture §8.3 and `.oss-scanner/threat_model.md` are NOT in `patch.diff`

The brief's scope and the target's Docs currency rule require them in the same PR, so **this
patch is not complete**. The one command that made these edits (plus a small rewording in
`rules.py`) was denied by the session's permission check, with no reason given. I did not
retry it with another tool. The text I had prepared is under "Proposed documentation text". Until
it is applied, spec §4.1 (`docs/design/specs/policy-gate/v1.md:302`) contradicts the code: "A feed
to `SHELL` is not carried into `TEXT`". No `[[doctor.checks]]` row fits: this is a permission,
not a tool.

## Change (lines are those of the wave base 4786094)

- `src/nl_shell/gate/rules.py:443` `_stdin`: takes `fed`, "the shell started with an established
  feed". Fact 1 (walker stdin `terminal`) gives a new value `inherited`. Fact 2 (`unknown`, and all
  own fd 0 redirects are literal copies of 0 onto itself) starts the existing descriptor replay
  with a feed on fd 0.
- `rules.py:824`: `feed` and `inherited` both trigger the §5 rejection. It now uses `settle`, so it
  also counts before an end-of-options marker: `bash -c 'sudo rm -- -f $x' <<< y` is rejected.
  That goes slightly beyond the listed cases. sudo provably gets the feed there.
- `rules.py:982`, `:996`, `:1315`: `inherited` is read like `terminal`. That keeps "opens a shell",
  and keeps the inner `-c` launcher recognised, only without a redirect of its own.
- `rules.py:1143`, `:524`, `src/nl_shell/gate/__init__.py:167-213`, `:254`: carry the fact into the
  nested assessment, next to `cwd_unplaced`.
- `rules.py:742-743` `complete_text` (#301): a feed to `bash -c TEXT` is the stdin of its single
  command if the walk of TEXT reports `terminal`. It covers a pipe too: §5 names pipes, and the
  text is read there anyway.

Ruled out: replacing `terminal` by `feed` in nested text. It drops "opens a shell" and stops the
inner launcher being recognised (the brief's trap).

## Integration cases

The probes show #298, #300 and #301 on the base, so all three cases are included. #295 is there too.

## Evidence

- `engine/scripts/run-verify.sh`: PASS. Red leg 56 of 217 failed on the wave base with the
  production hunks reverted; green leg all pass.
- `engine/scripts/run-suite.sh`: **FAIL in this sandbox**: 7012 passed, 5 failed, all in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. The same 5 fail on an untouched export
  of the base, with `PermissionError: Operation not permitted` (Unix sockets are blocked here).
  Check must confirm the suite outside this sandbox.
- Before/after comparison with the base classifier, both origins: 76,304 + 4,992 verdicts.
  None got a lower class or lost a reason or rejection. In the larger set, the only reason added
  is `forbidden stdin feed`.
- Real bash 5.3.9 under the launcher, `readlink /proc/self/fd/0` in place of sudo: plain, `<&0`,
  `0>&0`, nested `-c` and `sh -c '$0 …'` read the feed; `</dev/null`, a redirected group and `&`
  read `/dev/null`.
- The target has no formatter. Its pre-commit hooks (gitleaks, machine-local files) were not run.

## Refuting the test

- (a) Genuine red? Yes: 56 failures with the production hunks reverted.
- (b) Production path? Yes: every case calls the public `nl_shell.gate.classify`.
- (c) Fixture includes the fault? Yes: the real `ubuntu-26.04` policy and the feeds from the issue.

## Known limits

- `{ sudo ls <&0; } </dev/null` and `exec </dev/null; sudo ls <&0` in a script are rejected
  although bash reads `/dev/null` (accepted by the brief). `sudo ls <&0` in a function body is
  rejected too. None of these is pinned by a test.
- `{ sudo ls; } <&0`, and a function body without its own copy, stay `privileged` and unrejected:
  the walker reports `unknown`.

## Proposed documentation text (not applied)

`docs/design/specs/policy-gate/v1.md` §4.1, after "must match the reviewed argv.":

> Ordinary stdin means that the walker reports `terminal` for the launcher and that the launcher
> has no redirect of its own. In the root input any feed to it therefore leaves the
> unreadable-code floor: `… -c 'sudo ls' <<< x` is not followed. Inside a nested script `terminal`
> is the stdin that script's shell started with. A launcher there stays recognised when that stdin
> is an established feed, and the feed goes on into its operand (*Inherited feeds* below). With a
> redirect of its own it is not recognised there either.

§4.1, after "An established feed to an elevating command still rejects.":

> **Inherited feeds.** The feed that holds the script is also the stdin of the statements in it. So
> is any established feed of a shell whose nested text the gate reads, through further nested `-c`
> strings and stdin scripts. §5 applies to a nested invocation that is proven to inherit it. The
> walk of the nested text must report one of these two facts:
>
> 1. Its stdin is `terminal`, which there means the stdin the shell started with.
> 2. Its stdin is `unknown`, and its own redirects on descriptor 0, at least one, are all literal
>    copies of descriptor 0 onto itself (`<&0`).
>
> Every other `unknown` is not proven and gains nothing, such as a redirected group or a background
> command. A redirect or pipe of its own replaces the feed. An argv wrapper passes the feed on as it
> does its own stdin, so `env sudo ls` is rejected and `xargs sudo ls` is not. An inherited feed only
> adds the §5 rejection. Every finding that the statement has without it stays, such as “opens a
> shell” for `sudo bash`.
>
> The second fact has a limit: the walker publishes the same record for `sudo ls <&0`, for
> `{ sudo ls <&0; } </dev/null` and for `exec </dev/null; sudo ls <&0`. The last two read
> `/dev/null` in bash, and the gate rejects them too. This false positive is conservative.

§4.1, complete text, after "`bash -c 'sudo rm -- -f $x'` keep only the floor.":

> A feed that reaches an elevating command before that marker still rejects.

§4.1, replacing "A feed to `SHELL` is not carried into `TEXT`.":

> An established feed to `SHELL` is the stdin of the command in complete text, so
> `bash -c 'sudo /usr/bin/true "$x"' <<< y` is rejected (§5) and keeps the floor. In expanding text
> only the completed options count, so a feed adds nothing there.

§5, after "including through an argv wrapper that passes stdin on.":

> A shell passes its feed on too: in nested text the gate reads, every statement proven to inherit
> descriptor 0 receives the feed of its shell, at any depth (§4.1, *Inherited feeds*).

`docs/design/architecture/08-crosscutting-concepts.md:70-71`, replacing "pipes into sudo":

> a pipe, here-document or here-string into sudo

and after that sentence:

> A feed counts at any depth: a script that a shell reads from a here-string or here-document is
> also the stdin of the commands in it, so a `sudo` there is rejected unless its stdin is replaced.

`.oss-scanner/threat_model.md`, after "resolve a bare name outside the reviewed directories.":

> That feed is also the stdin of the statements in the script, so it could reach `sudo` in place of
> the user. The gate rejects an elevating command that is proven to inherit it, for either origin
> and at any nesting depth, also through the launcher's `-c` operand, `env` and a followed
> forwarding script. It does the same for a pipe or here-feed to `bash -c TEXT` whose complete text
> decision B′ reads. Proof is the walker's: the nested stdin is the one the shell started with, or
> the command only copies descriptor 0 onto itself (`<&0`). That copy is also rejected inside a
> group or after an `exec` that reads `/dev/null`, a conservative false positive. Residual gap:
> where the walker cannot establish the nested stdin, there is no rejection for the feed, as in a
> redirected group (`{ sudo ls; } <&0`) or a function body. The command stays `privileged`.
