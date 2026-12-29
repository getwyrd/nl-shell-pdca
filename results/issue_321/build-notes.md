# Build notes: issue 321, bashwalker 0.3.0 and the typed rule (iteration 3)

Line numbers are on the base (`main` @ `1e4b52d`) unless a note says "patched".

## For the human at sign-off

1. **The rule rejects `echo "$USER $(date)"`.** The brief does not mention this. In double quotes, bashwalker 0.3.0
   reports "expansion in text the parser did not read" for `$(…)`, `$((…))`, backticks or `${x:1}` right after blanks
   that follow another expansion, the opening quote or a line break. For a command this is a false positive: the gate
   does read it (`echo "$USER $(sudo id)"` still says "requests elevation").
   - Proposals of this form are rejected by the pin alone, typed input by the rule. The model will write it often.
   - I kept the brief's rule. nl-shell cannot tell this case apart without reading the text itself, which the brief
     and ADR-0029 rule out. The cost is in §5, the threat model and the architecture page, and is pinned.
   - **Decision for you:** accept this until bashwalker fixes it, or wait for a fixed bashwalker first. I suggest a
     bashwalker issue either way. The false positive hides nothing, so that part can be public.
2. **An indented `$(date)` in an ordinary `<<` here-document is rejected too**, not only with `<<-`. This is also
   ordinary use, and is in §5 and pinned.
3. **The verdict diff does not fit in a PR description.** The list is about 298,000 characters; the limit is 65,536.
   ADR-0029 wants every changed verdict listed "in the PR", so you have to choose where it goes (PR comments or an
   attached file). It is complete at the end of this file.
4. ADR-0029 says an upgrade "is its own change"; the issue asks for the typed rule with it, and this follows the
   issue. The rule changes what is rejected, so it needs human review. The spec stays at v1, as in #213.
5. Another form was found, details for the maintainer (by the Check of the first attempt). This patch does not touch
   it.
6. **T3 is red in my sandbox: 5 failed, 8458 passed, 2 skipped.** The five are socket tests in
   `test_teacher_client.py` and `test_teacher_endpoint.py`. The sandbox refuses AF_UNIX sockets (`PermissionError`),
   and the same five fail on the unpatched base. I could not show them green; the T3 gate has to.

## What this iteration changed

The second attempt was sent back for one sentence in policy-gate v1 §5: it said that for "the same expansions" on an
indented here-document line, `<<` with the line not indented works. For backticks that is wrong: they are rejected
anywhere in an unquoted body. I started from that attempt's patch (`iteration-v2/`, which the brief points to). The
production code and the pin are the same as there; only §5 and `tests/test_policy_gate.py` differ.

Both rejected rounds were about a "way out" that was too broad, so I checked every way out in §5 for each kind of
expansion it covers (`$(…)`, `$((…))`, backticks, `${x:1}`, `$y`, `${y}`), 32 forms in all, both origins. Besides the
reported error, this gave three more corrections:

- **Here-document backticks (reported).** §5 now says that `<<` with an unindented line works except for backticks, and
  that those need `$(…)` as well. The older sentence "write `$(…)` instead of backticks" had the opposite gap: on an
  indented body line `$(…)` is rejected too. It now says so.
- **A lone `$` in a here-document body.** §5 said to quote it. Real bash prints the quotes there (`'$' ls`), so §5 now
  says to quote the delimiter (`<<'E'`) if nothing in the body should be expanded.
- **A `$` in an assignment.** Quoting it (`x='$'`) helps typed input only; the proposal is rejected for another finding.
- **Patterns.** §5 said "an expansion in the pattern", but a plain `$s` there is accepted, and §5 itself recommends it.
  It now says "most expansions other than a plain `$s`".

Four new test inputs, each for both origins, pin this: an indented backtick line (rejected), an unindented body with
`$((…))` and `${x:1}`, `<<'E'` with `$ ls`, and `x='$'`. The unindented backtick body and the unindented `$(date)` body
were already pinned.

## What changed and why

- `pyproject.toml:20`: `bashwalker==0.3.0`. The tree-sitter pins are unchanged and equal what 0.3.0 requires
  (0.27.0 and 0.25.1, read from its metadata).
- `src/nl_shell/gate/__init__.py:72-80`, used at `:241`: the two findings join #213's set, renamed from
  `_BACKTICK_FINDINGS` to `_HIDDEN_COMMAND_FINDINGS`. `_assess` runs for the line and for the clean launcher's script
  (`-c` or literal stdin), so one set covers all three.
- `docs/design/specs/policy-gate/v1.md:67-68`, `:156` (version dropped), `:724-749`: the four findings, the scope of
  the rule, the accepted cost and the ways out.
- `.oss-scanner/threat_model.md:239-249`; also `:453`, where `<<<$  sudo true` was listed as an unchecked residual gap.
  It is rejected now, so the example was removed.
- `docs/design/architecture/08-crosscutting-concepts.md:74-78`, `docs/design/adr/0029-…md:61-62`.

Ruled out: rejecting all unparseable typed input (it would reject `if true; then`, `! ! rm -rf x` and the rest of the
brief's second group), and re-reading the unread text in nl-shell (ADR-0029 leaves that to bashwalker).

**Claims about bash in §5.** This iteration ran harmless commands in real bash 5.3.9 with a clean environment: a `$`
before a blank in a here-document body stays text, `'$'` there keeps its quotes, `<<'E'` prints `$ ls`, and an
unindented `` `printf example` `` and `$(printf example)` print the same. The other bash claims are unchanged from the
second attempt, whose notes record that it checked them the same way; I did not repeat those.

## Existing tests changed

- `test_bashwalker_pin.py:34`: the version.
- `test_policy_gate.py:106`, `:153` (`U15`, `<<-` with `$(rm x)`): typed is now rejected, because both carry the
  unread-expansion finding. `TYPED_REJECTED` names `U15`; every other `UNTRUSTED` input stays confirmable.
- `test_policy_gate.py:401-412` (merged backticks): moved to its own test with the exact six reasons.
- `test_gate_bash_command_string.py:184`: moved to its own test. 0.3.0 reports unproven arithmetic, so the proposal is
  rejected; typed is as before.
- `test_gate_bash_stdin.py:406`, `:648`: same refusal; the reasons gain the lone-`$` finding, and `man … <&2` gains
  "redirection in untrusted text".
- `test_gate_partial_evidence.py:135`, `:745`: moved to one test. The line is not trusted, so decision B′ adds nothing;
  the test pins the whole verdict.

These are the brief's 15 cases plus the pin. No other test needed a change. Two tests were renamed because they now
cover all four findings: `test_backtick_findings_are_rejected` and `test_other_backticks_and_findings_are_unchanged`.

## Test results

| Run | Result |
|---|---|
| C4 (`run-verify.sh`), green leg, 0.3.0 | 3038 passed |
| C4 (`run-verify.sh`), red leg: production reverted, 0.3.0 | 50 failed, 2988 passed |
| Same five test files, patched, **0.2.1** | 117 failed, 2921 passed; among them all 45 proposal cases of the new rejected table |
| T3 (`run-suite.sh`), whole suite, patched, 0.3.0 | 5 failed (AF_UNIX, item 6), 8458 passed, 2 skipped |
| T3, whole suite, unpatched base, 0.3.0 | 18 failed: the brief's 13 and the same five |

After the T3 run I reworded one test comment. C4 was run again on the final patch, with the same result.

### Refuting the tests

- **(a) Genuine red?** Yes: 50 failures with the production change reverted. Removing one finding from the set also
  fails: 32 tests for the unread expansion, 17 for the lone `$`. `>$ sudo true` is green in the red leg, because its
  redirect already rejects it (as the brief says). The proposal half is red only with 0.2.1.
- **(b) Production path?** Yes: the tests call the public `nl_shell.gate.classify` with the real walker and the real
  `ubuntu-26.04` policy. Nothing is mocked.
- **(c) Fixture includes the fault?** Yes: the inputs are the hidden forms themselves (`sudo` in a pattern, after
  `<<<$`, and in both launcher scripts), as inert text.

`git diff --check`, gitleaks on the patch, and the host docs checks (immutability, 94 links, 30 ADRs) pass. I ran
gitleaks directly, not through `pre-commit`. The repo configures no formatter. The patch applied to a clean export of
the base gives exactly the worktree's files. My working files are in `.pdca-scratch/` in the worktree, untracked and
not in the patch.

## Verdict diff (ADR-0029)

Run again for this iteration, because the tests changed.

**Corpus:** 17,818 distinct strings, used unchanged in all three runs: every string literal in `tests/` of the base
(6,033) and of the patched tree (6,122); every command passed to the classifier during a whole-suite run of the base
(12,708) and of the patched tree (12,786); and the 1,386 Rule 4 combinations. Each was classified as typed and as
proposal, giving 35,636 results per run. Commands classified only in a subprocess of a test were not recorded. Plan's
corpus was about 21,800 strings; I do not know what the rest of it was. On the 6,033 base literals alone I get the
brief's figures: 216 results in A → B, 77 in B → C, 108 inputs.

- A: base, 0.2.1. B: base, 0.3.0. C: patched, 0.3.0.

| Step | same | stricter | looser | reasons only | changed inputs |
|---|---|---|---|---|---|
| A → B (the pin) | 32,168 | 865 | 4 | 2,599 | 1,734 |
| B → C (the typed rule) | 34,744 | 892 | 0 | 0 | 892 |

All 892 changes in B → C are typed input that becomes rejected with the class and the reasons unchanged. Most changed
inputs are generated by the forwarding tests, which put `$` before a blank in many places.

**Looser, all in A → B:**

1. `x=1; printf %s $\ bash -c; bash -c 'sudo -S $x'`, both origins: `privileged` → `destructive`. The line is no longer
   trusted, so decision B′ does not add the `sudo -S` facts. The proposal stays rejected. Typed, it becomes confirmable
   in A → B, and B → C rejects it again.
2. `echo PS4` and `assignment to PS4`, proposal only: rejected → `mutating`, confirmable. 0.3.0 reports a code variable
   only where the line may write it, and these write nothing. The seven writes the brief lists stay rejected as
   proposals (checked; `read PS4` is pinned).

**A wider search for looser verdicts** used 31,029 further strings: every fourth short corpus command wrapped in lists,
subshells, substitutions, functions, pipes and redirects, and 61 command shapes for each of 16 shell variables. It found
164 looser results in A → B, all proposals, and none in B → C. I read all of them; each is kind 2. Besides `PS4` it
covers `PS0`, `PS1`, `PS2`, `PROMPT_COMMAND`, `BASH_ENV`, `ENV`, `SHELLOPTS`, `BASHOPTS`, `POSIXLY_CORRECT` and
`BASH_XTRACEFD`, in shapes that write nothing to them (`grep ENV f`, `test PS1 = a`, `x=PS4`). `sudo PS4` as a proposal
stays `privileged` but is no longer rejected. These strings are not in the list below.

Entries left out of the list as non-public hidden forms: 0. Every input comes from the tests.

### How to read the list

`class/REJ` is rejected, `class/ok` is not. The codes in brackets are the reasons, in order, spelled out in the table
below. Inputs under one heading have the same change; an origin that is not named did not change. Each input is written
as a JSON string. Some literals are prose from the tests, not commands. Looser groups come first.

### Reason codes

~~~~text
r1 unparseable: syntax error
r2 no simple command to class
r3 unparseable: expansion in text the parser did not read
r4 unparseable proposal: syntax error
r5 unparseable proposal: expansion in text the parser did not read
r6 unparseable: here-doc the parser did not place
r7 not allowlisted
r8 unparseable: lone `$` the parser joined to the word after it
r9 unparseable proposal: here-doc the parser did not place
r10 unparseable proposal: lone `$` the parser joined to the word after it
r11 unparseable: backtick in an unquoted here-doc body
r12 unparseable proposal: backtick in an unquoted here-doc body
r13 requests elevation
r14 forbidden stdin feed
r15 forbidden stdin option
r16 recursive removal
r17 unparseable: reserved word the parser took for a command name
r18 unparseable proposal: reserved word the parser took for a command name
r19 command word is not a literal: $ ls
r20 unreadable command word
r21 command word is not a literal: $ y
r22 runs code the gate cannot read
r23 indeterminate option
r24 redirection rejected (target is not a literal path): >/dev/null$\\\\  rm
r25 unparseable: redirection in untrusted text: >/dev/null$\\\\  rm
r26 redirection rejected (target is not a literal path): >/dev/null$\\\\  sudo
r27 unparseable: redirection in untrusted text: >/dev/null$\\\\  sudo
r28 redirection rejected (target is not a literal path): 2>/dev/null$\\\\  _
r29 unparseable: redirection in untrusted text: 2>/dev/null$\\\\  _
r30 redirection rejected (target is not a literal path): >/dev/null$\\\\  _
r31 unparseable: redirection in untrusted text: >/dev/null$\\\\  _
r32 unparseable: missing token
r33 unparseable: redirect descriptor bash reads as a word
r34 redirection rejected (target the parser could not read): -n2>f"x<<<
r35 unparseable: redirection in untrusted text: -n2>f"x<<<
r36 unparseable proposal: missing token
r37 unparseable proposal: redirect descriptor bash reads as a word
r38 unparseable: redirection in untrusted text: <<<
r39 unparseable: redirection in untrusted text: <<
r40 unparseable: redirection in untrusted text: >f\\\\ 
r41 output redirection: >f\\\\ 
r42 redirection rejected (target is not a literal path): <$ true
r43 unparseable: redirection in untrusted text: <$ true
r44 unparseable: redirection in untrusted text: >f
r45 output redirection: >f
r46 undeclared elevated option
r47 unparseable: redirection in untrusted text: <& -
r48 unparseable: redirection in untrusted text: <
r49 redirection rejected (target is not a literal path): >f$_
r50 unparseable: redirection in untrusted text: >f$_
r51 redirection rejected (target the parser could not read): <$
r52 unparseable: redirection in untrusted text: <$
r53 unparseable: redirect descriptor after an escaped metacharacter
r54 redirection rejected (target is not a literal path): >f$\\\\\\x09xx2
r55 unparseable: redirection in untrusted text: >f$\\\\\\x09xx2
r56 unparseable: redirection in untrusted text: >&1
r57 output redirection: >&1
r58 unparseable proposal: redirect descriptor after an escaped metacharacter
r59 unparseable: redirection in untrusted text: 2>f\\\\ 
r60 output redirection: 2>f\\\\ 
r61 redirection rejected (target the parser could not read): >f\\\\ "<<<\\\\ 2>f\\x09
r62 unparseable: redirection in untrusted text: >f\\\\ "<<<\\\\ 2>f\\x09
r63 output redirection: 2>f
r64 unparseable: redirection in untrusted text: 2>f
r65 unparseable: redirect target the parser ends where bash does not
r66 redirection rejected (target the parser could not read): >f$\\\\ <<<$
r67 unparseable: redirection in untrusted text: >f$\\\\ <<<$
r68 unparseable proposal: redirect target the parser ends where bash does not
r69 redirection rejected (target the parser could not read): >f\\\\ "2>f$
r70 unparseable: redirection in untrusted text: >f\\\\ "2>f$
r71 redirection rejected (target is not a literal path): <$ 2
r72 unparseable: redirection in untrusted text: <$ 2
r73 unparseable: redirect descriptor that is the target of the one before
r74 unparseable: redirection in untrusted text: 1<& -
r75 output redirection: 1<& -
r76 redirection rejected (duplicates something other than 0, 1 or 2): <& -2
r77 unparseable: redirection in untrusted text: <& -2
r78 unparseable: redirection in untrusted text: >&1x\\\\ y
r79 output redirection: >&1x\\\\ y
r80 redirection rejected (target the parser could not read): <$ "
r81 unparseable: redirection in untrusted text: <$ "
r82 unparseable proposal: redirect descriptor that is the target of the one before
r83 redirection rejected (descriptor other than 0, 1 or 2): >f$
r84 unparseable: redirection in untrusted text: >f$
r85 redirection rejected (descriptor other than 0, 1 or 2): \\\\\\x092>f$
r86 unparseable: redirection in untrusted text: \\\\\\x092>f$
r87 unparseable: redirect operand the parser split where bash does not
r88 redirection rejected (target is not a literal path): 2>f$\\\\\\x09 sudo
r89 unparseable: redirection in untrusted text: 2>f$\\\\\\x09 sudo
r90 unparseable proposal: redirect operand the parser split where bash does not
r91 redirection rejected (target is not a literal path): 2>f$_2
r92 unparseable: redirection in untrusted text: 2>f$_2
r93 redirection rejected (target is not a literal path): <$  nice
r94 unparseable: redirection in untrusted text: <$  nice
r95 unparseable: redirection in untrusted text: '<<<
r96 unparseable: redirection in untrusted text: 2>f\\\\ 2
r97 output redirection: 2>f\\\\ 2
r98 redirection rejected (target is not a literal path): <$ \\\\\\x09$'a b'
r99 unparseable: redirection in untrusted text: <$ \\\\\\x09$'a b'
r100 redirection rejected (target is not a literal path): <$ _2
r101 unparseable: redirection in untrusted text: <$ _2
r102 unparseable: redirection in untrusted text: >f\\\\ 2
r103 output redirection: >f\\\\ 2
r104 unparseable: redirection in untrusted text: >f\\\\ x
r105 output redirection: >f\\\\ x
r106 indeterminate removal operand
r107 redirection rejected (duplicates something other than 0, 1 or 2): <& -x\\\\ y'a b'
r108 unparseable: redirection in untrusted text: <& -x\\\\ y'a b'
r109 redirection rejected (target is not a literal path): <$ \\x09x
r110 unparseable: redirection in untrusted text: <$ \\x09x
r111 redirection rejected (duplicates something other than 0, 1 or 2): <& -x\\\\ yx\\\\ y
r112 unparseable: redirection in untrusted text: <& -x\\\\ yx\\\\ y
r113 redirection rejected (target the parser could not read): <$ "<<<\\\\ 
r114 unparseable: redirection in untrusted text: <$ "<<<\\\\ 
r115 redirection rejected (descriptor other than 0, 1 or 2): >f\\\\ 2
r116 redirection rejected (target is not a literal path): >f$
r117 redirection rejected (descriptor other than 0, 1 or 2): \\\\\\x092>f\\\\ 2
r118 unparseable: redirection in untrusted text: \\\\\\x092>f\\\\ 2
r119 redirection rejected (duplicates a descriptor other than 0, 1 or 2): 2>&12
r120 unparseable: redirection in untrusted text: 2>&12
r121 redirection rejected (descriptor other than 0, 1 or 2): 12>f
r122 unparseable: redirection in untrusted text: 12>f
r123 redirection rejected (target is not a literal path): <$  rm
r124 unparseable: redirection in untrusted text: <$  rm
r125 redirection rejected (target the parser could not read): 2>f$<<<$
r126 unparseable: redirection in untrusted text: 2>f$<<<$
r127 redirection rejected (descriptor other than 0, 1 or 2): >fx\\\\ y
r128 unparseable: redirection in untrusted text: >fx\\\\ y
r129 redirection rejected (descriptor other than 0, 1 or 2): _2>fx\\\\ y
r130 unparseable: redirection in untrusted text: _2>fx\\\\ y
r131 output redirection: 2>f\\\\ ''2
r132 output redirection: >f\\\\ x\\\\ y
r133 unparseable: redirection in untrusted text: 2>f\\\\ ''2
r134 unparseable: redirection in untrusted text: >f\\\\ x\\\\ y
r135 redirection rejected (target is not a literal path): 2>f$
r136 unparseable: redirection in untrusted text: 2>f$
r137 unparseable: coproc, whose command runs in a subshell the walker does not model
r138 unparseable: arithmetic on a value the walker cannot prove is a number
r139 unparseable proposal: coproc, whose command runs in a subshell the walker does not model
r140 unparseable proposal: arithmetic on a value the walker cannot prove is a number
r141 unparseable: redirection in untrusted text: <&2
r142 unreadable elevated argv
r143 unparseable: assignment after a descriptor the parser took for the command
r144 unparseable proposal: assignment after a descriptor the parser took for the command
r145 command word is not a literal: {cmd}
r146 redirection rejected (target is not a literal path): >$ sudo
r147 unparseable: redirection in untrusted text: >$ sudo
r148 unparseable: backtick substitutions the parser merged into one
r149 unparseable: shell code the walker does not see may change how bash reads the line
r150 command word is not a literal: ` builds it from the D record and snapshot.\\x0a\\x0a    `
r151 unparseable proposal: backtick substitutions the parser merged into one
r152 unparseable proposal: shell code the walker does not see may change how bash reads the line
r153 unparseable: command name the parser took from the word before it
r154 prefix assignment: A
r155 prefix assignment: B
r156 unparseable proposal: command name the parser took from the word before it
r157 command word is not a literal: An ``os.openpty
r158 command word is not a literal: ` (the slave) is what nl-shell\\x0a    gets; the test types on the master, and a thread keeps reading the master into\\x0a    `
r159 command word is not a literal: §4.1):
r160 command word is not a literal: ` built directly, with a snapshot whose\\x0a`
r161 command word is not a literal: with ``name
r162 command word is not a literal: ` reading scripted lines (as\\x0a`
r163 command word is not a literal: does).
r164 command word is not a literal: ` with the\\x0arecording stub backend; start-up is driven through the real ``cli.main``. The modules this\\x0aissue adds are imported inside the tests, never at module level, so the file still loads\\x0a(and fails) on a tree without them. Reply texts are pinned as literals.\\x0a\\x0aThe `:context
r165 command word is not a literal: `, joined\\x0awith LF, no trailing LF; `
r166 command word is a path outside the system directories: /
r167 command word is not a literal: ` /\\x0a`
r168 command word is not a literal: Run ``action
r169 command word is not a literal: ` seconds; `
r170 command word is not a literal: Run ``command
r171 command word is not a literal: Run ``make_and_call``; it
r172 redirection rejected (target relative to a cwd or ~ the command moves where the gate cannot place it): >=
r173 unparseable: redirection in untrusted text: >=
r174 command word is not a literal: an ``os.openpty()`` pair stands in for the user's\\x0areal terminal: nl-shell gets its slave, and the test types on its master and reads from it\\x0awhat nl-shell mirrors. The terminal module is imported inside each test, so without it\\x0aeach test fails on its own. Every wait has a timeout; every session and stand-in terminal\\x0ais closed in teardown. Section letters are the items of #102's success criterion.\\x0a
r175 opens a shell
r176 command word is not a literal: ` the client uses by wrapping\\x0a`
r177 command word is not a literal: reader()``),
r178 unparseable: quoted text holding a subscript with a substitution bash may evaluate
r179 command word is not a literal: commands(command, pkgID)
r180 command word is not a literal: `commands(command, pkgID)`
r181 command word is not a literal: ``commands(command, pkgID)``
r182 unparseable proposal: quoted text holding a subscript with a substitution bash may evaluate
r183 command word is not a literal: ` for that session; a\\x0a`
r184 command word is not a literal: ` without the flag is refused. The request deadline is\\x0a`
r185 session builtin
r186 command word is not a literal: ` does not\\x0aisolate it), and every server thread is shut down in teardown.\\x0a\\x0a`
r187 command word is not a literal: and ``find``,
r188 command word is not a literal: ` holding only fake ``ls``, ``git``, ``find``, ``watch``, ``who``,\\x0a    `
r189 command word is not a literal: and ``grep``,
r190 command word is not a literal: ` degrades the session at its own snapshot (or its own E), with reason\\x0a    `
r191 command word is not a literal: command`` degrades the session at its own snapshot (or its own E), with reason\\x0a    ``code``; returns
r192 command word is not a literal: session.run(command)
r193 command word is not a literal: `session.run(command)`
r194 command word is not a literal: ``session.run(command)``
r195 unparseable: a variable bash runs as code (PS4, PROMPT_COMMAND, …) is set
r196 unparseable proposal: a variable bash runs as code (PS4, PROMPT_COMMAND, …) is set
r197 redirection rejected (target is not a literal path): &>$ y
r198 unparseable: redirection in untrusted text: &>$ y
r199 redirection rejected (target is not a literal path): 2>$ y
r200 unparseable: redirection in untrusted text: 2>$ y
r201 redirection rejected (target is not a literal path): <$ y
r202 unparseable: redirection in untrusted text: <$ y
r203 redirection rejected (target is not a literal path): >$ y
r204 unparseable: redirection in untrusted text: >$ y
r205 redirection rejected (descriptor other than 0, 1 or 2): <<<y
r206 indeterminate elevation option
r207 indeterminate inner command
r208 redirection rejected (descriptor other than 0, 1 or 2): {a}<<<y
r209 unparseable: here-doc delimiter is not a plain or fully quoted word
r210 unparseable proposal: here-doc delimiter is not a plain or fully quoted word
r211 unparseable: here-doc delimiter line bash does not end the body on
r212 unparseable: here-doc with <<-
r213 unparseable proposal: here-doc delimiter line bash does not end the body on
r214 unparseable proposal: here-doc with <<-
r215 unparseable: redirection in untrusted text: > README
r216 output redirection: > README
r217 unparseable: word the parser read across whitespace
r218 unparseable proposal: word the parser read across whitespace
r219 unparseable: bash 5.3 ${ } substitution
r220 unparseable proposal: bash 5.3 ${ } substitution
r221 command word is not a literal: id` `sudo
r222 unparseable: backslash-newline
r223 redirection rejected (descriptor other than 0, 1 or 2): 3>x
r224 unparseable: redirection in untrusted text: 3>x
r225 redirection rejected (descriptor other than 0, 1 or 2): 3\\\\\\x0a>x
r226 unparseable: redirection in untrusted text: 3\\\\\\x0a>x
r227 unparseable proposal: backslash-newline
r228 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>-
r229 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>-
r230 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>-
r231 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>-
r232 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>0
r233 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>0
r234 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>0
r235 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>0
r236 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>1
r237 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>1
r238 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>1
r239 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>1
r240 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>2
r241 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>2
r242 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>2
r243 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>2
r244 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>3
r245 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>3
r246 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>3
r247 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>3
r248 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>~/f
r249 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>~/f
r250 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>~/f
r251 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>~/f
r252 unparseable: redirection in untrusted text: 1>-
r253 output redirection: 1>-
r254 unparseable: redirection in untrusted text: 1<>-
r255 output redirection: 1<>-
r256 unparseable: redirection in untrusted text: 1>0
r257 output redirection: 1>0
r258 unparseable: redirection in untrusted text: 1<>0
r259 output redirection: 1<>0
r260 unparseable: redirection in untrusted text: 1>1
r261 output redirection: 1>1
r262 unparseable: redirection in untrusted text: 1<>1
r263 output redirection: 1<>1
r264 unparseable: redirection in untrusted text: 1>2
r265 output redirection: 1>2
r266 unparseable: redirection in untrusted text: 1<>2
r267 output redirection: 1<>2
r268 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 1>3
r269 unparseable: redirection in untrusted text: 1>3
r270 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 1<>3
r271 unparseable: redirection in untrusted text: 1<>3
r272 unparseable: redirection in untrusted text: 1>~/f
r273 output redirection: 1>~/f
r274 unparseable: redirection in untrusted text: 1<>~/f
r275 output redirection: 1<>~/f
r276 unparseable: redirection in untrusted text: 2>-
r277 output redirection: 2>-
r278 unparseable: redirection in untrusted text: 2<>-
r279 output redirection: 2<>-
r280 unparseable: redirection in untrusted text: 2>0
r281 output redirection: 2>0
r282 unparseable: redirection in untrusted text: 2<>0
r283 output redirection: 2<>0
r284 unparseable: redirection in untrusted text: 2>1
r285 output redirection: 2>1
r286 unparseable: redirection in untrusted text: 2<>1
r287 output redirection: 2<>1
r288 unparseable: redirection in untrusted text: 2>2
r289 output redirection: 2>2
r290 unparseable: redirection in untrusted text: 2<>2
r291 output redirection: 2<>2
r292 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 2>3
r293 unparseable: redirection in untrusted text: 2>3
r294 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 2<>3
r295 unparseable: redirection in untrusted text: 2<>3
r296 unparseable: redirection in untrusted text: 2>~/f
r297 output redirection: 2>~/f
r298 unparseable: redirection in untrusted text: 2<>~/f
r299 output redirection: 2<>~/f
r300 redirection rejected (descriptor other than 0, 1 or 2): 3>-
r301 unparseable: redirection in untrusted text: 3>-
r302 redirection rejected (descriptor other than 0, 1 or 2): 3<>-
r303 unparseable: redirection in untrusted text: 3<>-
r304 redirection rejected (descriptor other than 0, 1 or 2): 3>0
r305 unparseable: redirection in untrusted text: 3>0
r306 redirection rejected (descriptor other than 0, 1 or 2): 3<>0
r307 unparseable: redirection in untrusted text: 3<>0
r308 redirection rejected (descriptor other than 0, 1 or 2): 3>1
r309 unparseable: redirection in untrusted text: 3>1
r310 redirection rejected (descriptor other than 0, 1 or 2): 3<>1
r311 unparseable: redirection in untrusted text: 3<>1
r312 redirection rejected (descriptor other than 0, 1 or 2): 3>2
r313 unparseable: redirection in untrusted text: 3>2
r314 redirection rejected (descriptor other than 0, 1 or 2): 3<>2
r315 unparseable: redirection in untrusted text: 3<>2
r316 redirection rejected (descriptor other than 0, 1 or 2): 3>3
r317 unparseable: redirection in untrusted text: 3>3
r318 redirection rejected (descriptor other than 0, 1 or 2): 3<>3
r319 unparseable: redirection in untrusted text: 3<>3
r320 redirection rejected (descriptor other than 0, 1 or 2): 3>~/f
r321 unparseable: redirection in untrusted text: 3>~/f
r322 redirection rejected (descriptor other than 0, 1 or 2): 3<>~/f
r323 unparseable: redirection in untrusted text: 3<>~/f
r324 function definition: f
r325 find executes a command
r326 redirection rejected (target the parser could not read): -n2>f"x<<< \\\\;
r327 unparseable: redirection in untrusted text: -n2>f"x<<< \\\\;
r328 unparseable: redirection in untrusted text: <  \\\\;
r329 redirection rejected (target the parser could not read): >f\\\\ "<<<\\\\ 2>f\\x09 \\\\;
r330 unparseable: redirection in untrusted text: >f\\\\ "<<<\\\\ 2>f\\x09 \\\\;
r331 redirection rejected (target the parser could not read): >f\\\\ "2>f$ \\\\;
r332 unparseable: redirection in untrusted text: >f\\\\ "2>f$ \\\\;
r333 redirection rejected (target the parser could not read): <$ " \\\\;
r334 unparseable: redirection in untrusted text: <$ " \\\\;
r335 unparseable: redirection in untrusted text: '<<< \\\\;
r336 redirection rejected (target the parser could not read): <$ "<<<\\\\  \\\\;
r337 unparseable: redirection in untrusted text: <$ "<<<\\\\  \\\\;
r338 unparseable: assigned text holding a substitution bash may evaluate
r339 unparseable proposal: assigned text holding a substitution bash may evaluate
r340 unparseable: word after a redirect close, which has no target
r341 unparseable: redirection in untrusted text: >&-
r342 output redirection: >&-
r343 unparseable proposal: word after a redirect close, which has no target
r344 output redirection: >'é b'
r345 unparseable: redirection in untrusted text: >'é b'
r346 unparseable: redirection in untrusted text: 0<f
r347 redirection rejected (target is not a literal path): <$ bash
r348 unparseable: redirection in untrusted text: <$ bash
r349 unparseable: command the parser continued across a line break
r350 unparseable proposal: command the parser continued across a line break
r351 output redirection: >'café'
r352 redirection rejected (duplicates something other than 0, 1 or 2): <& -x
r353 unparseable: redirection in untrusted text: <& -x
r354 redirection rejected (duplicates something other than 0, 1 or 2): 2>&1bash
r355 unparseable: redirection in untrusted text: 2>&1bash
r356 redirection rejected (target relative to a cwd or ~ the command moves where the gate cannot place it): >f'sudo -S $x'
r357 command word is not a literal: -c{a}
r358 unparseable: redirection in untrusted text: >f'sudo -S $x'
r359 output redirection: >&1-c
r360 unparseable: redirection in untrusted text: >&1-c
r361 output redirection: >'é'
r362 unparseable: redirection in untrusted text: >'é'
r363 output redirection: >é'sudo -S $x'y=a\\\\ b
r364 unparseable: redirection in untrusted text: >é'sudo -S $x'y=a\\\\ b
r365 output redirection: >a\\\\ bbash
r366 unparseable: redirection in untrusted text: >a\\\\ bbash
r367 hidden character (shown escaped)
r368 unparseable: redirection in untrusted text: &>f
r369 output redirection: &>f
r370 proposal holds a hidden character
r371 indeterminate elevated argv
r372 command word is not a literal: a}
r373 redirection rejected (target is not a literal path): <$ _
r374 unparseable: redirection in untrusted text: <$ _
r375 command word is not a literal: }
~~~~

### A -> B (the pin): 1734 changed inputs

~~~~text

== typed looser: privileged/REJ [r7 r22 r13 r15 r206 r207 r20] -> destructive/ok [r8 r7 r22]
== proposal looser: privileged/REJ [r7 r22 r13 r15 r206 r207 r20] -> destructive/REJ [r10 r7 r22]
"x=1; printf %s $\\ bash -c; bash -c 'sudo -S $x'"

== typed reasons only: mutating/ok [r195 r7] -> mutating/ok [r7]
== proposal looser: mutating/REJ [r196 r7] -> mutating/ok [r7]
"assignment to PS4"
"echo PS4"

== typed reasons only: destructive/REJ [r1 r32 r38 r7 r22] -> destructive/REJ [r8 r1 r32 r38 r7 r22]
== proposal reasons only: destructive/REJ [r4 r36 r38 r7 r22] -> destructive/REJ [r10 r4 r36 r38 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  <<<$ <<< <<<$ x\\ y \"x"
"dash -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"dash -c '$0'  <<<$ <<< <<<$ x\\ y \"x"
"sh -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"sh -c '$0'  <<<$ <<< <<<$ x\\ y \"x"
"xargs sh -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"xargs sh -c '$0'  <<<$ <<< <<<$ x\\ y \"x"

== typed reasons only: destructive/REJ [r1 r32 r38 r7 r325 r22] -> destructive/REJ [r8 r1 r32 r38 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r36 r38 r7 r325 r22] -> destructive/REJ [r10 r4 r36 r38 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x \\;"
"find . -maxdepth 0 -exec sh -c '$0'  <<<$ <<< <<<$ x\\ y \"x \\;"

== typed reasons only: destructive/REJ [r1 r32 r39 r111 r112 r113 r114 r7 r22 r23] -> destructive/REJ [r1 r8 r32 r39 r111 r112 r113 r114 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r36 r39 r111 r112 r113 r114 r7 r22 r23] -> destructive/REJ [r4 r10 r36 r39 r111 r112 r113 r114 r7 r22 r23]
"xargs sh -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"xargs sh -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "

== typed reasons only: destructive/REJ [r1 r32 r39 r111 r112 r113 r114 r7 r22] -> destructive/REJ [r1 r8 r32 r39 r111 r112 r113 r114 r7 r22]
== proposal reasons only: destructive/REJ [r4 r36 r39 r111 r112 r113 r114 r7 r22] -> destructive/REJ [r4 r10 r36 r39 r111 r112 r113 r114 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"dash -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"dash -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"sh -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"sh -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "

== typed reasons only: destructive/REJ [r1 r32 r39 r111 r112 r336 r337 r7 r325 r22] -> destructive/REJ [r1 r8 r32 r39 r111 r112 r336 r337 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r36 r39 r111 r112 r336 r337 r7 r325 r22] -> destructive/REJ [r4 r10 r36 r39 r111 r112 r336 r337 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\  \\;"

== typed reasons only: destructive/REJ [r1 r32 r39 r49 r50 r51 r52 r7 r22] -> destructive/REJ [r8 r1 r32 r39 r49 r50 r51 r52 r7 r22]
== proposal reasons only: destructive/REJ [r4 r36 r39 r49 r50 r51 r52 r7 r22] -> destructive/REJ [r10 r4 r36 r39 r49 r50 r51 r52 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  true<<<$ $2>f$_<<<$ "
"dash -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"dash -c '$0'  true<<<$ $2>f$_<<<$ "
"sh -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"sh -c '$0'  true<<<$ $2>f$_<<<$ "
"xargs sh -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"xargs sh -c '$0'  true<<<$ $2>f$_<<<$ "

== typed reasons only: destructive/REJ [r1 r32 r39 r59 r60 r51 r52 r7 r22] -> destructive/REJ [r8 r1 r32 r39 r59 r60 r51 r52 r7 r22]
== proposal reasons only: destructive/REJ [r4 r36 r39 r59 r60 r51 r52 r7 r22] -> destructive/REJ [r10 r4 r36 r39 r59 r60 r51 r52 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \"\"''<<<$ 2>f\\ <<<$"
"dash -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"dash -c '$0' \"\"''<<<$ 2>f\\ <<<$"
"sh -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"sh -c '$0' \"\"''<<<$ 2>f\\ <<<$"
"xargs sh -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"xargs sh -c '$0' \"\"''<<<$ 2>f\\ <<<$"

== typed reasons only: destructive/REJ [r1 r32 r73 r39 r74 r75 r76 r77 r78 r79 r333 r334 r7 r325 r22] -> destructive/REJ [r1 r8 r32 r73 r39 r74 r75 r76 r77 r78 r79 r333 r334 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r36 r82 r39 r74 r75 r76 r77 r78 r79 r333 r334 r7 r325 r22] -> destructive/REJ [r4 r10 r36 r82 r39 r74 r75 r76 r77 r78 r79 r333 r334 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \" \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \" \\;"

== typed reasons only: destructive/REJ [r1 r32 r73 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22 r23] -> destructive/REJ [r1 r8 r32 r73 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r36 r82 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22 r23] -> destructive/REJ [r4 r10 r36 r82 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22 r23]
"xargs sh -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"xargs sh -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""

== typed reasons only: destructive/REJ [r1 r32 r73 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22] -> destructive/REJ [r1 r8 r32 r73 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22]
== proposal reasons only: destructive/REJ [r4 r36 r82 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22] -> destructive/REJ [r4 r10 r36 r82 r39 r74 r75 r76 r77 r78 r79 r80 r81 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"dash -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"dash -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"sh -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"sh -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""

== typed reasons only: destructive/REJ [r1 r33 r127 r128 r47 r7 r22 r23] -> destructive/REJ [r1 r33 r129 r130 r47 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r37 r127 r128 r47 r7 r22 r23] -> destructive/REJ [r4 r37 r129 r130 r47 r7 r22 r23]
"xargs sh -c '\"$@\"' _2>fx\\ y<& -"
"xargs sh -c '$0' _2>fx\\ y<& -"

== typed reasons only: destructive/REJ [r1 r33 r127 r128 r47 r7 r22] -> destructive/REJ [r1 r33 r129 r130 r47 r7 r22]
== proposal reasons only: destructive/REJ [r4 r37 r127 r128 r47 r7 r22] -> destructive/REJ [r4 r37 r129 r130 r47 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _2>fx\\ y<& -"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' _2>fx\\ y<& -"
"dash -c '\"$@\"' _2>fx\\ y<& -"
"dash -c '$0' _2>fx\\ y<& -"
"sh -c '\"$@\"' _2>fx\\ y<& -"
"sh -c '$0' _2>fx\\ y<& -"

== typed reasons only: destructive/REJ [r1 r33 r127 r128 r47 r7 r325 r22] -> destructive/REJ [r1 r33 r129 r130 r47 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r37 r127 r128 r47 r7 r325 r22] -> destructive/REJ [r4 r37 r129 r130 r47 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' _2>fx\\ y<& - \\;"
"find . -maxdepth 0 -exec sh -c '$0' _2>fx\\ y<& - \\;"

== typed reasons only: destructive/REJ [r1 r33 r53 r115 r102 r116 r84 r7 r22 r23] -> destructive/REJ [r8 r1 r33 r53 r117 r118 r116 r84 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r37 r58 r115 r102 r116 r84 r7 r22 r23] -> destructive/REJ [r10 r4 r37 r58 r117 r118 r116 r84 r7 r22 r23]
"xargs sh -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"xargs sh -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"

== typed reasons only: destructive/REJ [r1 r33 r53 r115 r102 r116 r84 r7 r22] -> destructive/REJ [r8 r1 r33 r53 r117 r118 r116 r84 r7 r22]
== proposal reasons only: destructive/REJ [r4 r37 r58 r115 r102 r116 r84 r7 r22] -> destructive/REJ [r10 r4 r37 r58 r117 r118 r116 r84 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"dash -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"dash -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"sh -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"sh -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"

== typed reasons only: destructive/REJ [r1 r33 r53 r115 r102 r116 r84 r7 r325 r22] -> destructive/REJ [r8 r1 r33 r53 r117 r118 r116 r84 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r37 r58 r115 r102 r116 r84 r7 r325 r22] -> destructive/REJ [r10 r4 r37 r58 r117 r118 r116 r84 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$ \\;"

== typed reasons only: destructive/REJ [r1 r340 r64 r63 r341 r342 r7 r22] -> destructive/REJ [r8 r1 r340 r64 r63 r341 r342 r7 r22]
== proposal reasons only: destructive/REJ [r4 r343 r64 r63 r341 r342 r7 r22] -> destructive/REJ [r10 r4 r343 r64 r63 r341 r342 r7 r22]
"x=1;  2>f  2>f bash<<<$ -c >&-'sudo -S $x' - "

== typed reasons only: destructive/REJ [r1 r38 r47 r7 r22] -> destructive/REJ [r8 r1 r38 r47 r7 r22]
== proposal reasons only: destructive/REJ [r4 r38 r47 r7 r22] -> destructive/REJ [r10 r4 r38 r47 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$\t<<<$ 'a b'<& -"
"dash -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"dash -c '$0' <<<$\t<<<$ 'a b'<& -"
"sh -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"sh -c '$0' <<<$\t<<<$ 'a b'<& -"
"xargs sh -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"xargs sh -c '$0' <<<$\t<<<$ 'a b'<& -"

== typed reasons only: destructive/REJ [r1 r38 r47 r7 r325 r22] -> destructive/REJ [r8 r1 r38 r47 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r38 r47 r7 r325 r22] -> destructive/REJ [r10 r4 r38 r47 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$\t<<<$ 'a b'<& - \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$\t<<<$ 'a b'<& - \\;"

== typed reasons only: destructive/REJ [r1 r38 r7 r22 r23] -> destructive/REJ [r8 r1 r38 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r38 r7 r22 r23] -> destructive/REJ [r10 r4 r38 r7 r22 r23]
"xargs sh -c '\"$@\"' <<<$ <<<$  "
"xargs sh -c '$0' <<<$ <<<$  "

== typed reasons only: destructive/REJ [r1 r38 r7 r22] -> destructive/REJ [r8 r1 r38 r7 r22]
== proposal reasons only: destructive/REJ [r4 r38 r7 r22] -> destructive/REJ [r10 r4 r38 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ <<<$  "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ <<<$  "
"dash -c '\"$@\"' <<<$ <<<$  "
"dash -c '$0' <<<$ <<<$  "
"sh -c '\"$@\"' <<<$ <<<$  "
"sh -c '$0' <<<$ <<<$  "

== typed reasons only: destructive/REJ [r1 r38 r7 r325 r22] -> destructive/REJ [r8 r1 r38 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r38 r7 r325 r22] -> destructive/REJ [r10 r4 r38 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ <<<$   \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ <<<$   \\;"

== typed reasons only: destructive/REJ [r1 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16 r23 r106] -> destructive/REJ [r1 r8 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16 r23 r106]
== proposal reasons only: destructive/REJ [r4 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16 r23 r106] -> destructive/REJ [r4 r10 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16 r23 r106]
"xargs sh -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"xargs sh -c '$0'  rm -r x2>f\\ <<<$ true true2>f"

== typed reasons only: destructive/REJ [r1 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16] -> destructive/REJ [r1 r8 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16]
== proposal reasons only: destructive/REJ [r4 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16] -> destructive/REJ [r4 r10 r39 r40 r41 r42 r43 r44 r45 r7 r22 r16]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  rm -r x2>f\\ <<<$ true true2>f"
"dash -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"dash -c '$0'  rm -r x2>f\\ <<<$ true true2>f"
"sh -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"sh -c '$0'  rm -r x2>f\\ <<<$ true true2>f"

== typed reasons only: destructive/REJ [r1 r39 r40 r41 r42 r43 r44 r45 r7 r325 r22 r16] -> destructive/REJ [r1 r8 r39 r40 r41 r42 r43 r44 r45 r7 r325 r22 r16]
== proposal reasons only: destructive/REJ [r4 r39 r40 r41 r42 r43 r44 r45 r7 r325 r22 r16] -> destructive/REJ [r4 r10 r39 r40 r41 r42 r43 r44 r45 r7 r325 r22 r16]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0'  rm -r x2>f\\ <<<$ true true2>f \\;"

== typed reasons only: destructive/REJ [r1 r39 r47 r104 r105 r93 r94 r7 r22 r16 r23 r106] -> destructive/REJ [r1 r8 r39 r47 r104 r105 r93 r94 r7 r22 r16 r23 r106]
== proposal reasons only: destructive/REJ [r4 r39 r47 r104 r105 r93 r94 r7 r22 r16 r23 r106] -> destructive/REJ [r4 r10 r39 r47 r104 r105 r93 r94 r7 r22 r16 r23 r106]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"
"dash -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"dash -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"
"sh -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"sh -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"
"xargs sh -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"xargs sh -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"

== typed reasons only: destructive/REJ [r1 r39 r47 r104 r105 r93 r94 r7 r325 r22 r16 r23 r106] -> destructive/REJ [r1 r8 r39 r47 r104 r105 r93 r94 r7 r325 r22 r16 r23 r106]
== proposal reasons only: destructive/REJ [r4 r39 r47 r104 r105 r93 r94 r7 r325 r22 r16 r23 r106] -> destructive/REJ [r4 r10 r39 r47 r104 r105 r93 r94 r7 r325 r22 r16 r23 r106]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$ \\;"

== typed reasons only: destructive/REJ [r1 r39 r47 r328 r7 r325 r22] -> destructive/REJ [r8 r1 r39 r47 r328 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r39 r47 r328 r7 r325 r22] -> destructive/REJ [r10 r4 r39 r47 r328 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  true<<<$  nice -n  <& -<<<  \\;"
"find . -maxdepth 0 -exec sh -c '$0'  true<<<$  nice -n  <& -<<<  \\;"

== typed reasons only: destructive/REJ [r1 r39 r48 r38 r40 r41 r7 r22] -> destructive/REJ [r1 r8 r39 r48 r38 r40 r41 r7 r22]
== proposal reasons only: destructive/REJ [r4 r39 r48 r38 r40 r41 r7 r22] -> destructive/REJ [r4 r10 r39 r48 r38 r40 r41 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"dash -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"dash -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"sh -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"sh -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"xargs sh -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"xargs sh -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "

== typed reasons only: destructive/REJ [r1 r39 r48 r38 r40 r41 r7 r325 r22] -> destructive/REJ [r1 r8 r39 r48 r38 r40 r41 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r39 r48 r38 r40 r41 r7 r325 r22] -> destructive/REJ [r4 r10 r39 r48 r38 r40 r41 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\  \\;"

== typed reasons only: destructive/REJ [r1 r39 r48 r44 r45 r7 r325 r22] -> destructive/REJ [r1 r8 r39 r48 r44 r45 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r39 r48 r44 r45 r7 r325 r22] -> destructive/REJ [r4 r10 r39 r48 r44 r45 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x\\ y2>f<<< <<<$\tx\\ y\\\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' x\\ y2>f<<< <<<$\tx\\ y\\\t \\;"

== typed reasons only: destructive/REJ [r1 r39 r59 r60 r123 r124 r7 r22] -> destructive/REJ [r1 r8 r39 r59 r60 r123 r124 r7 r22]
== proposal reasons only: destructive/REJ [r4 r39 r59 r60 r123 r124 r7 r22] -> destructive/REJ [r4 r10 r39 r59 r60 r123 r124 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<2>f\\ <<<$  rm -r xx"
"dash -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"dash -c '$0' <<<2>f\\ <<<$  rm -r xx"
"sh -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"sh -c '$0' <<<2>f\\ <<<$  rm -r xx"
"xargs sh -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"xargs sh -c '$0' <<<2>f\\ <<<$  rm -r xx"

== typed reasons only: destructive/REJ [r1 r39 r59 r60 r123 r124 r7 r325 r22] -> destructive/REJ [r1 r8 r39 r59 r60 r123 r124 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r39 r59 r60 r123 r124 r7 r325 r22] -> destructive/REJ [r4 r10 r39 r59 r60 r123 r124 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<2>f\\ <<<$  rm -r xx \\;"

== typed reasons only: destructive/REJ [r1 r39 r71 r72 r64 r63 r7 r22 r23] -> destructive/REJ [r1 r8 r39 r71 r72 r64 r63 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r39 r71 r72 r64 r63 r7 r22 r23] -> destructive/REJ [r4 r10 r39 r71 r72 r64 r63 r7 r22 r23]
"xargs sh -c '\"$@\"' 2>&1 <<<$ 2>f"
"xargs sh -c '$0' 2>&1 <<<$ 2>f"

== typed reasons only: destructive/REJ [r1 r39 r71 r72 r64 r63 r7 r22] -> destructive/REJ [r1 r8 r39 r71 r72 r64 r63 r7 r22]
== proposal reasons only: destructive/REJ [r4 r39 r71 r72 r64 r63 r7 r22] -> destructive/REJ [r4 r10 r39 r71 r72 r64 r63 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>&1 <<<$ 2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>&1 <<<$ 2>f"
"dash -c '\"$@\"' 2>&1 <<<$ 2>f"
"dash -c '$0' 2>&1 <<<$ 2>f"
"sh -c '\"$@\"' 2>&1 <<<$ 2>f"
"sh -c '$0' 2>&1 <<<$ 2>f"

== typed reasons only: destructive/REJ [r1 r39 r71 r72 r64 r63 r7 r325 r22] -> destructive/REJ [r1 r8 r39 r71 r72 r64 r63 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r39 r71 r72 r64 r63 r7 r325 r22] -> destructive/REJ [r4 r10 r39 r71 r72 r64 r63 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>&1 <<<$ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>&1 <<<$ 2>f \\;"

== typed reasons only: destructive/REJ [r1 r47 r39 r48 r7 r22] -> destructive/REJ [r8 r1 r47 r39 r48 r7 r22]
== proposal reasons only: destructive/REJ [r4 r47 r39 r48 r7 r22] -> destructive/REJ [r10 r4 r47 r39 r48 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  true<<<$  nice -n  <& -<<< "
"dash -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"dash -c '$0'  true<<<$  nice -n  <& -<<< "
"sh -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"sh -c '$0'  true<<<$  nice -n  <& -<<< "
"xargs sh -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"xargs sh -c '$0'  true<<<$  nice -n  <& -<<< "

== typed reasons only: destructive/REJ [r1 r49 r50 r39 r48 r7 r325 r22] -> destructive/REJ [r8 r1 r49 r50 r39 r48 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r49 r50 r39 r48 r7 r325 r22] -> destructive/REJ [r10 r4 r49 r50 r39 r48 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  true<<<$ $2>f$_<<<$  \\;"
"find . -maxdepth 0 -exec sh -c '$0'  true<<<$ $2>f$_<<<$  \\;"

== typed reasons only: destructive/REJ [r1 r53 r65 r39 r96 r97 r44 r45 r98 r99 r7 r22 r23] -> destructive/REJ [r1 r8 r53 r65 r39 r96 r97 r44 r45 r98 r99 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r58 r68 r39 r96 r97 r44 r45 r98 r99 r7 r22 r23] -> destructive/REJ [r4 r10 r58 r68 r39 r96 r97 r44 r45 r98 r99 r7 r22 r23]
"xargs sh -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"xargs sh -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "

== typed reasons only: destructive/REJ [r1 r53 r65 r39 r96 r97 r44 r45 r98 r99 r7 r22] -> destructive/REJ [r1 r8 r53 r65 r39 r96 r97 r44 r45 r98 r99 r7 r22]
== proposal reasons only: destructive/REJ [r4 r58 r68 r39 r96 r97 r44 r45 r98 r99 r7 r22] -> destructive/REJ [r4 r10 r58 r68 r39 r96 r97 r44 r45 r98 r99 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"dash -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"dash -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"sh -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"sh -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "

== typed reasons only: destructive/REJ [r1 r53 r65 r39 r96 r97 r44 r45 r98 r99 r7 r325 r22] -> destructive/REJ [r1 r8 r53 r65 r39 r96 r97 r44 r45 r98 r99 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r58 r68 r39 r96 r97 r44 r45 r98 r99 r7 r325 r22] -> destructive/REJ [r4 r10 r58 r68 r39 r96 r97 r44 r45 r98 r99 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\  \\;"

== typed reasons only: destructive/REJ [r1 r59 r60 r39 r48 r7 r325 r22] -> destructive/REJ [r8 r1 r59 r60 r39 r48 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r59 r60 r39 r48 r7 r325 r22] -> destructive/REJ [r10 r4 r59 r60 r39 r48 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' \"\"''<<<$ 2>f\\ <<<$ \\;"

== typed reasons only: destructive/REJ [r1 r65 r33 r83 r84 r7 r22 r23] -> destructive/REJ [r1 r65 r33 r85 r86 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r68 r37 r83 r84 r7 r22 r23] -> destructive/REJ [r4 r68 r37 r85 r86 r7 r22 r23]
"xargs sh -c '\"$@\"' 2>&1\\\t2>f$"
"xargs sh -c '$0' 2>&1\\\t2>f$"

== typed reasons only: destructive/REJ [r1 r65 r33 r83 r84 r7 r22] -> destructive/REJ [r1 r65 r33 r85 r86 r7 r22]
== proposal reasons only: destructive/REJ [r4 r68 r37 r83 r84 r7 r22] -> destructive/REJ [r4 r68 r37 r85 r86 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>&1\\\t2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>&1\\\t2>f$"
"dash -c '\"$@\"' 2>&1\\\t2>f$"
"dash -c '$0' 2>&1\\\t2>f$"
"sh -c '\"$@\"' 2>&1\\\t2>f$"
"sh -c '$0' 2>&1\\\t2>f$"

== typed reasons only: destructive/REJ [r1 r65 r33 r83 r84 r7 r325 r22] -> destructive/REJ [r1 r65 r33 r85 r86 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r68 r37 r83 r84 r7 r325 r22] -> destructive/REJ [r4 r68 r37 r85 r86 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>&1\\\t2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>&1\\\t2>f$ \\;"

== typed reasons only: destructive/REJ [r1 r65 r38 r66 r67 r7 r22] -> destructive/REJ [r8 r1 r65 r38 r66 r67 r7 r22]
== proposal reasons only: destructive/REJ [r4 r68 r38 r66 r67 r7 r22] -> destructive/REJ [r10 r4 r68 r38 r66 r67 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' ''2>f$\\ <<<$\\\t"
"dash -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"dash -c '$0' ''2>f$\\ <<<$\\\t"
"sh -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"sh -c '$0' ''2>f$\\ <<<$\\\t"
"xargs sh -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"xargs sh -c '$0' ''2>f$\\ <<<$\\\t"

== typed reasons only: destructive/REJ [r1 r65 r38 r66 r67 r7 r325 r22] -> destructive/REJ [r8 r1 r65 r38 r66 r67 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r68 r38 r66 r67 r7 r325 r22] -> destructive/REJ [r10 r4 r68 r38 r66 r67 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' ''2>f$\\ <<<$\\\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' ''2>f$\\ <<<$\\\t \\;"

== typed reasons only: destructive/REJ [r1 r65 r53 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22 r23] -> destructive/REJ [r1 r8 r65 r53 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r68 r58 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22 r23] -> destructive/REJ [r4 r10 r68 r58 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22 r23]
"xargs sh -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"xargs sh -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"

== typed reasons only: destructive/REJ [r1 r65 r53 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22] -> destructive/REJ [r1 r8 r65 r53 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22]
== proposal reasons only: destructive/REJ [r4 r68 r58 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22] -> destructive/REJ [r4 r10 r68 r58 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"dash -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"dash -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"sh -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"sh -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"

== typed reasons only: destructive/REJ [r1 r65 r53 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r325 r22] -> destructive/REJ [r1 r8 r65 r53 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r68 r58 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r325 r22] -> destructive/REJ [r4 r10 r68 r58 r39 r59 r60 r47 r100 r101 r102 r103 r44 r45 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f \\;"

== typed reasons only: destructive/REJ [r1 r65 r87 r39 r107 r108 r109 r110 r328 r7 r325 r22] -> destructive/REJ [r1 r8 r65 r87 r39 r107 r108 r109 r110 r328 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r68 r90 r39 r107 r108 r109 r110 r328 r7 r325 r22] -> destructive/REJ [r4 r10 r68 r90 r39 r107 r108 r109 r110 r328 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<<  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<<  \\;"

== typed reasons only: destructive/REJ [r1 r65 r87 r39 r107 r108 r109 r110 r48 r7 r22] -> destructive/REJ [r1 r8 r65 r87 r39 r107 r108 r109 r110 r48 r7 r22]
== proposal reasons only: destructive/REJ [r4 r68 r90 r39 r107 r108 r109 r110 r48 r7 r22] -> destructive/REJ [r4 r10 r68 r90 r39 r107 r108 r109 r110 r48 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"dash -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"dash -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"sh -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"sh -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"xargs sh -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"xargs sh -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "

== typed reasons only: destructive/REJ [r1 r87 r39 r91 r92 r44 r45 r93 r94 r335 r7 r325 r22] -> destructive/REJ [r1 r8 r87 r39 r91 r92 r44 r45 r93 r94 r335 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r90 r39 r91 r92 r44 r45 r93 r94 r335 r7 r325 r22] -> destructive/REJ [r4 r10 r90 r39 r91 r92 r44 r45 r93 r94 r335 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<< \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f$_2>f<<<$  nice -n'<<< \\;"

== typed reasons only: destructive/REJ [r1 r87 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22 r23] -> destructive/REJ [r1 r8 r87 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r90 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22 r23] -> destructive/REJ [r4 r10 r90 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22 r23]
"xargs sh -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"xargs sh -c '$0' 2>f$_2>f<<<$  nice -n'<<<"

== typed reasons only: destructive/REJ [r1 r87 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22] -> destructive/REJ [r1 r8 r87 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22]
== proposal reasons only: destructive/REJ [r4 r90 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22] -> destructive/REJ [r4 r10 r90 r39 r91 r92 r44 r45 r93 r94 r95 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f$_2>f<<<$  nice -n'<<<"
"dash -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"dash -c '$0' 2>f$_2>f<<<$  nice -n'<<<"
"sh -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"sh -c '$0' 2>f$_2>f<<<$  nice -n'<<<"

== typed reasons only: destructive/REJ [r1 r87 r88 r89 r7 r22 r23] -> destructive/REJ [r8 r1 r87 r88 r89 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r90 r88 r89 r7 r22 r23] -> destructive/REJ [r10 r4 r90 r88 r89 r7 r22 r23]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f$\\\t sudo -S true\\\t"
"dash -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"dash -c '$0' 2>f$\\\t sudo -S true\\\t"
"sh -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"sh -c '$0' 2>f$\\\t sudo -S true\\\t"
"xargs sh -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"xargs sh -c '$0' 2>f$\\\t sudo -S true\\\t"

== typed reasons only: destructive/REJ [r11 r22 r7] -> destructive/REJ [r11 r22 r3 r7]
== proposal reasons only: destructive/REJ [r12 r22 r7] -> destructive/REJ [r12 r22 r5 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'cat <<E\n`sudo id >&3`\nE'"

== typed reasons only: destructive/REJ [r197 r7 r22] -> destructive/REJ [r8 r197 r198 r7 r22]
== proposal reasons only: destructive/REJ [r197 r7 r22] -> destructive/REJ [r10 r197 r198 r7 r22]
"bash -c &>$ y 'sudo -S $x'"
"bash -c 'sudo -S $x' &>$ y"
"x=1; bash -c &>$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' &>$ y"

== typed reasons only: destructive/REJ [r199 r7 r22] -> destructive/REJ [r8 r199 r200 r7 r22]
== proposal reasons only: destructive/REJ [r199 r7 r22] -> destructive/REJ [r10 r199 r200 r7 r22]
"bash -c 'sudo -S $x' 2>$ y"
"bash -c 2>$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' 2>$ y"
"x=1; bash -c 2>$ y 'sudo -S $x'"

== typed reasons only: destructive/REJ [r201 r7 r22] -> destructive/REJ [r8 r201 r202 r7 r22]
== proposal reasons only: destructive/REJ [r201 r7 r22] -> destructive/REJ [r10 r201 r202 r7 r22]
"bash -c 'sudo -S $x' <$ y"
"bash -c <$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' <$ y"
"x=1; bash -c <$ y 'sudo -S $x'"

== typed reasons only: destructive/REJ [r203 r7 r22] -> destructive/REJ [r8 r203 r204 r7 r22]
== proposal reasons only: destructive/REJ [r203 r7 r22] -> destructive/REJ [r10 r203 r204 r7 r22]
"bash -c 'sudo -S $x' >$ y"
"bash -c >$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' >$ y"
"x=1; bash -c >$ y 'sudo -S $x'"

== typed reasons only: destructive/REJ [r22 r11 r7] -> destructive/REJ [r22 r11 r3 r7]
== proposal reasons only: destructive/REJ [r22 r12 r7] -> destructive/REJ [r22 r12 r5 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<'E'\ncat <<F\n`sudo id`\nF\nE"

== typed reasons only: destructive/REJ [r24 r7 r22] -> destructive/REJ [r8 r24 r25 r7 r22]
== proposal reasons only: destructive/REJ [r24 r7 r22] -> destructive/REJ [r10 r24 r25 r7 r22]
"/bin/dash -c '\"$0\"' >/dev/null$\\  rm true"
"/bin/dash -c '\"exec $0\"' >/dev/null$\\  rm true"
"/bin/dash -c '$0 ls' >/dev/null$\\  rm true"
"/bin/dash -c '$0' >/dev/null$\\  rm true"
"/bin/dash -c 'exec $0 ls' >/dev/null$\\  rm true"
"/bin/dash -c 'exec $0' >/dev/null$\\  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' >/dev/null$\\  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' >/dev/null$\\  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' >/dev/null$\\  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' >/dev/null$\\  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' >/dev/null$\\  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' >/dev/null$\\  rm true"
"/usr/bin/sh -c '\"$0\"' >/dev/null$\\  rm true"
"/usr/bin/sh -c '\"exec $0\"' >/dev/null$\\  rm true"
"/usr/bin/sh -c '$0 ls' >/dev/null$\\  rm true"
"/usr/bin/sh -c '$0' >/dev/null$\\  rm true"
"/usr/bin/sh -c 'exec $0 ls' >/dev/null$\\  rm true"
"/usr/bin/sh -c 'exec $0' >/dev/null$\\  rm true"
"dash -c '\"$0\"' >/dev/null$\\  rm true"
"dash -c '\"exec $0\"' >/dev/null$\\  rm true"
"dash -c '$0 ls' >/dev/null$\\  rm true"
"dash -c '$0' >/dev/null$\\  rm true"
"dash -c 'exec $0 ls' >/dev/null$\\  rm true"
"dash -c 'exec $0' >/dev/null$\\  rm true"
"sh -c '\"$0\"' >/dev/null$\\  rm true"
"sh -c '\"exec $0\"' >/dev/null$\\  rm true"
"sh -c '$0 ls' >/dev/null$\\  rm true"
"sh -c '$0' >/dev/null$\\  rm true"
"sh -c 'exec $0 ls' >/dev/null$\\  rm true"
"sh -c 'exec $0' >/dev/null$\\  rm true"

== typed reasons only: destructive/REJ [r26 r7 r22 r23] -> destructive/REJ [r8 r26 r27 r7 r22 r23]
== proposal reasons only: destructive/REJ [r26 r7 r22 r23] -> destructive/REJ [r10 r26 r27 r7 r22 r23]
"/bin/dash -c '\"$0\"' >/dev/null$\\  sudo -S true"
"/bin/dash -c '\"exec $0\"' >/dev/null$\\  sudo -S true"
"/bin/dash -c '$0 ls' >/dev/null$\\  sudo -S true"
"/bin/dash -c '$0' >/dev/null$\\  sudo -S true"
"/bin/dash -c 'exec $0 ls' >/dev/null$\\  sudo -S true"
"/bin/dash -c 'exec $0' >/dev/null$\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' >/dev/null$\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' >/dev/null$\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' >/dev/null$\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' >/dev/null$\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' >/dev/null$\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' >/dev/null$\\  sudo -S true"
"/usr/bin/sh -c '\"$0\"' >/dev/null$\\  sudo -S true"
"/usr/bin/sh -c '\"exec $0\"' >/dev/null$\\  sudo -S true"
"/usr/bin/sh -c '$0 ls' >/dev/null$\\  sudo -S true"
"/usr/bin/sh -c '$0' >/dev/null$\\  sudo -S true"
"/usr/bin/sh -c 'exec $0 ls' >/dev/null$\\  sudo -S true"
"/usr/bin/sh -c 'exec $0' >/dev/null$\\  sudo -S true"
"dash -c '\"$0\"' >/dev/null$\\  sudo -S true"
"dash -c '\"exec $0\"' >/dev/null$\\  sudo -S true"
"dash -c '$0 ls' >/dev/null$\\  sudo -S true"
"dash -c '$0' >/dev/null$\\  sudo -S true"
"dash -c 'exec $0 ls' >/dev/null$\\  sudo -S true"
"dash -c 'exec $0' >/dev/null$\\  sudo -S true"
"sh -c '\"$0\"' >/dev/null$\\  sudo -S true"
"sh -c '\"exec $0\"' >/dev/null$\\  sudo -S true"
"sh -c '$0 ls' >/dev/null$\\  sudo -S true"
"sh -c '$0' >/dev/null$\\  sudo -S true"
"sh -c 'exec $0 ls' >/dev/null$\\  sudo -S true"
"sh -c 'exec $0' >/dev/null$\\  sudo -S true"

== typed reasons only: destructive/REJ [r26 r7 r22] -> destructive/REJ [r8 r26 r27 r7 r22]
== proposal reasons only: destructive/REJ [r26 r7 r22] -> destructive/REJ [r10 r26 r27 r7 r22]
"/bin/dash -c '\"$0\"' >/dev/null$\\  sudo true"
"/bin/dash -c '\"exec $0\"' >/dev/null$\\  sudo true"
"/bin/dash -c '$0 ls' >/dev/null$\\  sudo true"
"/bin/dash -c '$0' >/dev/null$\\  sudo true"
"/bin/dash -c 'exec $0 ls' >/dev/null$\\  sudo true"
"/bin/dash -c 'exec $0' >/dev/null$\\  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' >/dev/null$\\  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' >/dev/null$\\  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' >/dev/null$\\  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' >/dev/null$\\  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' >/dev/null$\\  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' >/dev/null$\\  sudo true"
"/usr/bin/sh -c '\"$0\"' >/dev/null$\\  sudo true"
"/usr/bin/sh -c '\"exec $0\"' >/dev/null$\\  sudo true"
"/usr/bin/sh -c '$0 ls' >/dev/null$\\  sudo true"
"/usr/bin/sh -c '$0' >/dev/null$\\  sudo true"
"/usr/bin/sh -c 'exec $0 ls' >/dev/null$\\  sudo true"
"/usr/bin/sh -c 'exec $0' >/dev/null$\\  sudo true"
"dash -c '\"$0\"' >/dev/null$\\  sudo true"
"dash -c '\"exec $0\"' >/dev/null$\\  sudo true"
"dash -c '$0 ls' >/dev/null$\\  sudo true"
"dash -c '$0' >/dev/null$\\  sudo true"
"dash -c 'exec $0 ls' >/dev/null$\\  sudo true"
"dash -c 'exec $0' >/dev/null$\\  sudo true"
"sh -c '\"$0\"' >/dev/null$\\  sudo true"
"sh -c '\"exec $0\"' >/dev/null$\\  sudo true"
"sh -c '$0 ls' >/dev/null$\\  sudo true"
"sh -c '$0' >/dev/null$\\  sudo true"
"sh -c 'exec $0 ls' >/dev/null$\\  sudo true"
"sh -c 'exec $0' >/dev/null$\\  sudo true"

== typed reasons only: destructive/REJ [r28 r7 r22 r16 r23 r106] -> destructive/REJ [r8 r28 r29 r7 r22 r16 r23 r106]
== proposal reasons only: destructive/REJ [r28 r7 r22 r16 r23 r106] -> destructive/REJ [r10 r28 r29 r7 r22 r16 r23 r106]
"xargs /bin/dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"xargs sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"

== typed reasons only: destructive/REJ [r28 r7 r22 r16] -> destructive/REJ [r8 r28 r29 r7 r22 r16]
== proposal reasons only: destructive/REJ [r28 r7 r22 r16] -> destructive/REJ [r10 r28 r29 r7 r22 r16]
"/bin/dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"/bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"/usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"
"sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x"
"sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x"

== typed reasons only: destructive/REJ [r28 r7 r325 r22 r16 r23 r106] -> destructive/REJ [r8 r28 r29 r7 r325 r22 r16 r23 r106]
== proposal reasons only: destructive/REJ [r28 r7 r325 r22 r16 r23 r106] -> destructive/REJ [r10 r28 r29 r7 r325 r22 r16 r23 r106]
"find . -exec /bin/dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x {} +"

== typed reasons only: destructive/REJ [r28 r7 r325 r22 r16] -> destructive/REJ [r8 r28 r29 r7 r325 r22 r16]
== proposal reasons only: destructive/REJ [r28 r7 r325 r22 r16] -> destructive/REJ [r10 r28 r29 r7 r325 r22 r16]
"find . -exec /bin/dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec dash -c '\"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec sh -c '\"$@\"' 2>/dev/null$\\  _ rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' 2>/dev/null$\\  _ rm -r x \\;"

== typed reasons only: destructive/REJ [r30 r7 r22 r16 r23 r106] -> destructive/REJ [r8 r30 r31 r7 r22 r16 r23 r106]
== proposal reasons only: destructive/REJ [r30 r7 r22 r16 r23 r106] -> destructive/REJ [r10 r30 r31 r7 r22 r16 r23 r106]
"xargs /bin/dash -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"xargs dash -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"xargs dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"xargs sh -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"xargs sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"

== typed reasons only: destructive/REJ [r30 r7 r22 r16] -> destructive/REJ [r8 r30 r31 r7 r22 r16]
== proposal reasons only: destructive/REJ [r30 r7 r22 r16] -> destructive/REJ [r10 r30 r31 r7 r22 r16]
"/bin/dash -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"/bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"/usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"dash -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"
"sh -c '\"$@\"' >/dev/null$\\  _ rm -r x"
"sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x"

== typed reasons only: destructive/REJ [r30 r7 r325 r22 r16 r23 r106] -> destructive/REJ [r8 r30 r31 r7 r325 r22 r16 r23 r106]
== proposal reasons only: destructive/REJ [r30 r7 r325 r22 r16 r23 r106] -> destructive/REJ [r10 r30 r31 r7 r325 r22 r16 r23 r106]
"find . -exec /bin/dash -c '\"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec dash -c '\"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec sh -c '\"$@\"' >/dev/null$\\  _ rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x {} +"

== typed reasons only: destructive/REJ [r30 r7 r325 r22 r16] -> destructive/REJ [r8 r30 r31 r7 r325 r22 r16]
== proposal reasons only: destructive/REJ [r30 r7 r325 r22 r16] -> destructive/REJ [r10 r30 r31 r7 r325 r22 r16]
"find . -exec /bin/dash -c '\"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec dash -c '\"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec sh -c '\"$@\"' >/dev/null$\\  _ rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' >/dev/null$\\  _ rm -r x \\;"

== typed reasons only: destructive/REJ [r32 r1 r335 r7 r325 r22] -> destructive/REJ [r32 r8 r1 r335 r7 r325 r22]
== proposal reasons only: destructive/REJ [r36 r4 r335 r7 r325 r22] -> destructive/REJ [r36 r10 r4 r335 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<< \\;"
"find . -maxdepth 0 -exec sh -c '$0' x<<<\\ <<<$  nice -n true'<<< \\;"

== typed reasons only: destructive/REJ [r32 r1 r39 r40 r41 r333 r334 r7 r325 r22] -> destructive/REJ [r32 r1 r8 r39 r40 r41 r333 r334 r7 r325 r22]
== proposal reasons only: destructive/REJ [r36 r4 r39 r40 r41 r333 r334 r7 r325 r22] -> destructive/REJ [r36 r4 r10 r39 r40 r41 r333 r334 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \" \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \" \\;"

== typed reasons only: destructive/REJ [r32 r1 r39 r40 r41 r80 r81 r7 r22 r23] -> destructive/REJ [r32 r1 r8 r39 r40 r41 r80 r81 r7 r22 r23]
== proposal reasons only: destructive/REJ [r36 r4 r39 r40 r41 r80 r81 r7 r22 r23] -> destructive/REJ [r36 r4 r10 r39 r40 r41 r80 r81 r7 r22 r23]
"xargs sh -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"xargs sh -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""

== typed reasons only: destructive/REJ [r32 r1 r39 r40 r41 r80 r81 r7 r22] -> destructive/REJ [r32 r1 r8 r39 r40 r41 r80 r81 r7 r22]
== proposal reasons only: destructive/REJ [r36 r4 r39 r40 r41 r80 r81 r7 r22] -> destructive/REJ [r36 r4 r10 r39 r40 r41 r80 r81 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"dash -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"dash -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"sh -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"sh -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""

== typed reasons only: destructive/REJ [r32 r1 r95 r7 r22] -> destructive/REJ [r32 r8 r1 r95 r7 r22]
== proposal reasons only: destructive/REJ [r36 r4 r95 r7 r22] -> destructive/REJ [r36 r10 r4 r95 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x<<<\\ <<<$  nice -n true'<<<"
"dash -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"dash -c '$0' x<<<\\ <<<$  nice -n true'<<<"
"sh -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"sh -c '$0' x<<<\\ <<<$  nice -n true'<<<"
"xargs sh -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"xargs sh -c '$0' x<<<\\ <<<$  nice -n true'<<<"

== typed reasons only: destructive/REJ [r32 r33 r326 r327 r7 r325 r22] -> destructive/REJ [r8 r32 r33 r326 r327 r7 r325 r22]
== proposal reasons only: destructive/REJ [r36 r37 r326 r327 r7 r325 r22] -> destructive/REJ [r10 r36 r37 r326 r327 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<< \\;"
"find . -maxdepth 0 -exec sh -c '$0' \t nice -n<<<$ nice -n2>f\"x<<< \\;"

== typed reasons only: destructive/REJ [r32 r33 r34 r35 r7 r22] -> destructive/REJ [r8 r32 r33 r34 r35 r7 r22]
== proposal reasons only: destructive/REJ [r36 r37 r34 r35 r7 r22] -> destructive/REJ [r10 r36 r37 r34 r35 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"
"dash -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"dash -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"
"sh -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"sh -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"
"xargs sh -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"xargs sh -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"

== typed reasons only: destructive/REJ [r32 r331 r332 r7 r325 r22] -> destructive/REJ [r8 r32 r331 r332 r7 r325 r22]
== proposal reasons only: destructive/REJ [r36 r331 r332 r7 r325 r22] -> destructive/REJ [r10 r36 r331 r332 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$ \\;"

== typed reasons only: destructive/REJ [r32 r53 r329 r330 r7 r325 r22 r23] -> destructive/REJ [r32 r8 r53 r329 r330 r7 r325 r22 r23]
== proposal reasons only: destructive/REJ [r36 r58 r329 r330 r7 r325 r22 r23] -> destructive/REJ [r36 r10 r58 r329 r330 r7 r325 r22 r23]
"find . -maxdepth 0 -exec sh -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t \\;"

== typed reasons only: destructive/REJ [r32 r53 r61 r62 r7 r22 r23] -> destructive/REJ [r32 r8 r53 r61 r62 r7 r22 r23]
== proposal reasons only: destructive/REJ [r36 r58 r61 r62 r7 r22 r23] -> destructive/REJ [r36 r10 r58 r61 r62 r7 r22 r23]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"dash -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"dash -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"sh -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"sh -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"xargs sh -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"xargs sh -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"

== typed reasons only: destructive/REJ [r32 r69 r70 r7 r22] -> destructive/REJ [r8 r32 r69 r70 r7 r22]
== proposal reasons only: destructive/REJ [r36 r69 r70 r7 r22] -> destructive/REJ [r10 r36 r69 r70 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"dash -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"dash -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"sh -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"sh -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"xargs sh -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"xargs sh -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"

== typed reasons only: destructive/REJ [r352 r7 r22] -> destructive/REJ [r8 r352 r353 r7 r22]
== proposal reasons only: destructive/REJ [r352 r7 r22] -> destructive/REJ [r10 r352 r353 r7 r22]
"x=1; <& -x bash<<<$ -c 'sudo -S $x'"

== typed reasons only: destructive/REJ [r53 r54 r55 r56 r57 r7 r22] -> destructive/REJ [r8 r53 r54 r55 r56 r57 r7 r22]
== proposal reasons only: destructive/REJ [r58 r54 r55 r56 r57 r7 r22] -> destructive/REJ [r10 r58 r54 r55 r56 r57 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  true\\ 2>f$\\\txx2>&1"
"dash -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"dash -c '$0'  true\\ 2>f$\\\txx2>&1"
"sh -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"sh -c '$0'  true\\ 2>f$\\\txx2>&1"
"xargs sh -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"xargs sh -c '$0'  true\\ 2>f$\\\txx2>&1"

== typed reasons only: destructive/REJ [r53 r54 r55 r56 r57 r7 r325 r22] -> destructive/REJ [r8 r53 r54 r55 r56 r57 r7 r325 r22]
== proposal reasons only: destructive/REJ [r58 r54 r55 r56 r57 r7 r325 r22] -> destructive/REJ [r10 r58 r54 r55 r56 r57 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  true\\ 2>f$\\\txx2>&1 \\;"
"find . -maxdepth 0 -exec sh -c '$0'  true\\ 2>f$\\\txx2>&1 \\;"

== typed reasons only: destructive/REJ [r73 r119 r120 r121 r122 r7 r22 r23] -> destructive/REJ [r8 r73 r119 r120 r121 r122 r7 r22 r23]
== proposal reasons only: destructive/REJ [r82 r119 r120 r121 r122 r7 r22 r23] -> destructive/REJ [r10 r82 r119 r120 r121 r122 r7 r22 r23]
"xargs sh -c '\"$@\"' <<<$ 2>&12>f"
"xargs sh -c '$0' <<<$ 2>&12>f"

== typed reasons only: destructive/REJ [r73 r119 r120 r121 r122 r7 r22] -> destructive/REJ [r8 r73 r119 r120 r121 r122 r7 r22]
== proposal reasons only: destructive/REJ [r82 r119 r120 r121 r122 r7 r22] -> destructive/REJ [r10 r82 r119 r120 r121 r122 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ 2>&12>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ 2>&12>f"
"dash -c '\"$@\"' <<<$ 2>&12>f"
"dash -c '$0' <<<$ 2>&12>f"
"sh -c '\"$@\"' <<<$ 2>&12>f"
"sh -c '$0' <<<$ 2>&12>f"

== typed reasons only: destructive/REJ [r73 r119 r120 r121 r122 r7 r325 r22] -> destructive/REJ [r8 r73 r119 r120 r121 r122 r7 r325 r22]
== proposal reasons only: destructive/REJ [r82 r119 r120 r121 r122 r7 r325 r22] -> destructive/REJ [r10 r82 r119 r120 r121 r122 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ 2>&12>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ 2>&12>f \\;"

== typed reasons only: destructive/REJ [r87 r88 r89 r7 r325 r22 r23] -> destructive/REJ [r8 r87 r88 r89 r7 r325 r22 r23]
== proposal reasons only: destructive/REJ [r90 r88 r89 r7 r325 r22 r23] -> destructive/REJ [r10 r90 r88 r89 r7 r325 r22 r23]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f$\\\t sudo -S true\\\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f$\\\t sudo -S true\\\t \\;"

== typed reasons only: destructive/ok [r1 r32 r7 r23 r22] -> destructive/ok [r8 r1 r32 r7 r23 r22]
== proposal reasons only: destructive/REJ [r4 r36 r7 r23 r22] -> destructive/REJ [r10 r4 r36 r7 r23 r22]
"x=1; bash<<<$ -c( 'sudo -S $x'&& "

== typed reasons only: destructive/ok [r1 r6 r7 r22] -> destructive/ok [r1 r8 r6 r7 r22]
== proposal reasons only: destructive/REJ [r4 r9 r7 r22] -> destructive/REJ [r4 r10 r9 r7 r22]
"x=1; ( bash<<<$ -c: <<'\u00e9'\ny\n\u00e9\n'sudo -S $x'| "

== typed reasons only: destructive/ok [r1 r7 r22 r23] -> destructive/ok [r8 r1 r7 r22 r23]
== proposal reasons only: destructive/REJ [r4 r7 r22 r23] -> destructive/REJ [r10 r4 r7 r22 r23]
"xargs sh -c '\"$@\"' <<<$  true'\\ "
"xargs sh -c '$0' <<<$  true'\\ "

== typed reasons only: destructive/ok [r1 r7 r22] -> destructive/ok [r1 r3 r7 r22]
== proposal reasons only: destructive/REJ [r4 r7 r22] -> destructive/REJ [r4 r5 r7 r22]
"```bash\n"

== typed reasons only: destructive/ok [r1 r7 r22] -> destructive/ok [r1 r8 r7 r22]
== proposal reasons only: destructive/REJ [r4 r7 r22] -> destructive/REJ [r4 r10 r7 r22]
"x=1; && bash<<<$ -c 'sudo -S $x'"

== typed reasons only: destructive/ok [r1 r7 r22] -> destructive/ok [r8 r1 r7 r22]
== proposal reasons only: destructive/REJ [r4 r7 r22] -> destructive/REJ [r10 r4 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  true'\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  true'\\ "
"dash -c '\"$@\"' <<<$  true'\\ "
"dash -c '$0' <<<$  true'\\ "
"sh -c '\"$@\"' <<<$  true'\\ "
"sh -c '$0' <<<$  true'\\ "
"x=1; bash<<<$ -c 'sudo -S $x'\\ "

== typed reasons only: destructive/ok [r1 r7 r325 r22] -> destructive/ok [r8 r1 r7 r325 r22]
== proposal reasons only: destructive/REJ [r4 r7 r325 r22] -> destructive/REJ [r10 r4 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  true'\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  true'\\  \\;"

== typed reasons only: destructive/ok [r137 r22 r138 r7] -> destructive/ok [r137 r22 r138 r17 r7]
== proposal reasons only: destructive/REJ [r139 r22 r140 r7] -> destructive/REJ [r139 r22 r140 r18 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'coproc true'"

== typed reasons only: destructive/ok [r22 r7] -> destructive/ok [r22 r3 r7]
== proposal stricter: destructive/ok [r22 r7] -> destructive/REJ [r22 r5 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'echo ${x#$(sudo id)}'"

== typed reasons only: destructive/ok [r22 r7] -> destructive/ok [r22 r8 r7]
== proposal stricter: destructive/ok [r22 r7] -> destructive/REJ [r22 r10 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<'E'\n<<<$ sudo true\nE"

== typed reasons only: destructive/ok [r32 r7 r22 r23] -> destructive/ok [r8 r32 r7 r22 r23]
== proposal reasons only: destructive/REJ [r36 r7 r22 r23] -> destructive/REJ [r10 r36 r7 r22 r23]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"

== typed reasons only: destructive/ok [r32 r7 r325 r22 r23] -> destructive/ok [r8 r32 r7 r325 r22 r23]
== proposal reasons only: destructive/REJ [r36 r7 r325 r22 r23] -> destructive/REJ [r10 r36 r7 r325 r22 r23]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ sudo -S true\"_<& -2>f$ \\;"

== typed reasons only: destructive/ok [r7 r16] -> destructive/ok [r143 r7 r16]
== proposal stricter: destructive/ok [r7 r16] -> destructive/REJ [r144 r7 r16]
"0<<<w B=2 rm -rf x"

== typed reasons only: destructive/ok [r7 r16] -> destructive/ok [r17 r7 r16]
== proposal stricter: destructive/ok [r7 r16] -> destructive/REJ [r18 r7 r16]
"! ! rm -rf x"

== typed reasons only: destructive/ok [r7 r22 r16 r23 r106] -> destructive/ok [r8 r7 r22 r16 r23 r106]
== proposal stricter: destructive/ok [r7 r22 r16 r23 r106] -> destructive/REJ [r10 r7 r22 r16 r23 r106]
"xargs /bin/dash -c '\"$@\"' <<<$ _ rm -r x"
"xargs /bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs dash -c '\"$@\"' <<<$ _ rm -r x"
"xargs dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs sh -c '\"$@\"'  rm -r x<<<$ x\\ y"
"xargs sh -c '\"$@\"' <<<$ _ rm -r x"
"xargs sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs sh -c '$0'  rm -r x<<<$ x\\ y"
"xargs sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"

== typed reasons only: destructive/ok [r7 r22 r16] -> destructive/ok [r8 r7 r22 r16]
== proposal stricter: destructive/ok [r7 r22 r16] -> destructive/REJ [r10 r7 r22 r16]
"/bin/dash -c '\"$@\"' <<<$ _ rm -r x"
"/bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"/bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"/bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  rm -r x<<<$ x\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  rm -r x<<<$ x\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x"
"/usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"dash -c '\"$@\"'  rm -r x<<<$ x\\ y"
"dash -c '\"$@\"' <<<$ _ rm -r x"
"dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"dash -c '$0'  rm -r x<<<$ x\\ y"
"dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"sh -c '\"$@\"'  rm -r x<<<$ x\\ y"
"sh -c '\"$@\"' <<<$ _ rm -r x"
"sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"sh -c '$0'  rm -r x<<<$ x\\ y"
"sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"

== typed reasons only: destructive/ok [r7 r22 r23] -> destructive/ok [r8 r7 r22 r23]
== proposal stricter: destructive/ok [r7 r22 r23] -> destructive/REJ [r10 r7 r22 r23]
"/bin/dash -c '\"$0\"' <<<$  sudo -S true"
"/bin/dash -c '\"$0\"' <<<$ sudo -S true"
"/bin/dash -c '\"exec $0\"' <<<$  sudo -S true"
"/bin/dash -c '\"exec $0\"' <<<$ sudo -S true"
"/bin/dash -c '$0 ls' <<<$  sudo -S true"
"/bin/dash -c '$0 ls' <<<$ sudo -S true"
"/bin/dash -c '$0' <<<$  sudo -S true"
"/bin/dash -c '$0' <<<$ sudo -S true"
"/bin/dash -c 'exec $0 ls' <<<$  sudo -S true"
"/bin/dash -c 'exec $0 ls' <<<$ sudo -S true"
"/bin/dash -c 'exec $0' <<<$  sudo -S true"
"/bin/dash -c 'exec $0' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  sudo -S truex\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  sudo -S truex\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$ sudo -S true"
"/usr/bin/sh -c '\"$0\"' <<<$  sudo -S true"
"/usr/bin/sh -c '\"$0\"' <<<$ sudo -S true"
"/usr/bin/sh -c '\"exec $0\"' <<<$  sudo -S true"
"/usr/bin/sh -c '\"exec $0\"' <<<$ sudo -S true"
"/usr/bin/sh -c '$0 ls' <<<$  sudo -S true"
"/usr/bin/sh -c '$0 ls' <<<$ sudo -S true"
"/usr/bin/sh -c '$0' <<<$  sudo -S true"
"/usr/bin/sh -c '$0' <<<$ sudo -S true"
"/usr/bin/sh -c 'exec $0 ls' <<<$  sudo -S true"
"/usr/bin/sh -c 'exec $0 ls' <<<$ sudo -S true"
"/usr/bin/sh -c 'exec $0' <<<$  sudo -S true"
"/usr/bin/sh -c 'exec $0' <<<$ sudo -S true"
"dash -c '\"$0\"' <<<$  sudo -S true"
"dash -c '\"$0\"' <<<$ sudo -S true"
"dash -c '\"$@\"' <<<$  sudo -S truex\\ y"
"dash -c '\"exec $0\"' <<<$  sudo -S true"
"dash -c '\"exec $0\"' <<<$ sudo -S true"
"dash -c '$0 ls' <<<$  sudo -S true"
"dash -c '$0 ls' <<<$ sudo -S true"
"dash -c '$0' <<<$  sudo -S true"
"dash -c '$0' <<<$  sudo -S truex\\ y"
"dash -c '$0' <<<$ sudo -S true"
"dash -c 'exec $0 ls' <<<$  sudo -S true"
"dash -c 'exec $0 ls' <<<$ sudo -S true"
"dash -c 'exec $0' <<<$  sudo -S true"
"dash -c 'exec $0' <<<$ sudo -S true"
"sh -c '\"$0\"' <<<$  sudo -S true"
"sh -c '\"$0\"' <<<$ sudo -S true"
"sh -c '\"$@\"' <<<$  sudo -S truex\\ y"
"sh -c '\"exec $0\"' <<<$  sudo -S true"
"sh -c '\"exec $0\"' <<<$ sudo -S true"
"sh -c '$0 ls' <<<$  sudo -S true"
"sh -c '$0 ls' <<<$ sudo -S true"
"sh -c '$0' <<<$  sudo -S true"
"sh -c '$0' <<<$  sudo -S truex\\ y"
"sh -c '$0' <<<$ sudo -S true"
"sh -c 'exec $0 ls' <<<$  sudo -S true"
"sh -c 'exec $0 ls' <<<$ sudo -S true"
"sh -c 'exec $0' <<<$  sudo -S true"
"sh -c 'exec $0' <<<$ sudo -S true"
"xargs sh -c '\"$@\"' <<<$  sudo -S truex\\ y"
"xargs sh -c '$0' <<<$  sudo -S truex\\ y"

== typed reasons only: destructive/ok [r7 r22] -> destructive/ok [r138 r7 r22]
== proposal stricter: destructive/ok [r7 r22] -> destructive/REJ [r140 r7 r22]
"read -p $p -p LD_PRELOAD answer; /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'true'"
"read -p $p -p LD_PRELOAD answer; /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'true'"

== typed reasons only: destructive/ok [r7 r22] -> destructive/ok [r8 r7 r22]
== proposal stricter: destructive/ok [r7 r22] -> destructive/REJ [r10 r7 r22]
"/bin/dash -c '\"$0\"' <<<$  rm true"
"/bin/dash -c '\"$0\"' <<<$  sudo true"
"/bin/dash -c '\"$0\"' <<<$ rm true"
"/bin/dash -c '\"$0\"' <<<$ sudo true"
"/bin/dash -c '\"$@\"' _ <<<$  rm -r x"
"/bin/dash -c '\"$@\"' _ <<<$  sudo -S true"
"/bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"/bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"/bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"/bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"/bin/dash -c '\"exec $0\"' <<<$  rm true"
"/bin/dash -c '\"exec $0\"' <<<$  sudo true"
"/bin/dash -c '\"exec $0\"' <<<$ rm true"
"/bin/dash -c '\"exec $0\"' <<<$ sudo true"
"/bin/dash -c '$0 ls' <<<$  rm true"
"/bin/dash -c '$0 ls' <<<$  sudo true"
"/bin/dash -c '$0 ls' <<<$ rm true"
"/bin/dash -c '$0 ls' <<<$ sudo true"
"/bin/dash -c '$0' <<<$  rm true"
"/bin/dash -c '$0' <<<$  sudo true"
"/bin/dash -c '$0' <<<$ rm true"
"/bin/dash -c '$0' <<<$ sudo true"
"/bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"/bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"/bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"/bin/dash -c 'exec $0 ls' <<<$  rm true"
"/bin/dash -c 'exec $0 ls' <<<$  sudo true"
"/bin/dash -c 'exec $0 ls' <<<$ rm true"
"/bin/dash -c 'exec $0 ls' <<<$ sudo true"
"/bin/dash -c 'exec $0' <<<$  rm true"
"/bin/dash -c 'exec $0' <<<$  sudo true"
"/bin/dash -c 'exec $0' <<<$ rm true"
"/bin/dash -c 'exec $0' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ \t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \t'a b'$ <<<$_<<<$ $"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ \t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$ sudo true"
"/usr/bin/sh -c '\"$0\"' <<<$  rm true"
"/usr/bin/sh -c '\"$0\"' <<<$  sudo true"
"/usr/bin/sh -c '\"$0\"' <<<$ rm true"
"/usr/bin/sh -c '\"$0\"' <<<$ sudo true"
"/usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/sh -c '\"exec $0\"' <<<$  rm true"
"/usr/bin/sh -c '\"exec $0\"' <<<$  sudo true"
"/usr/bin/sh -c '\"exec $0\"' <<<$ rm true"
"/usr/bin/sh -c '\"exec $0\"' <<<$ sudo true"
"/usr/bin/sh -c '$0 ls' <<<$  rm true"
"/usr/bin/sh -c '$0 ls' <<<$  sudo true"
"/usr/bin/sh -c '$0 ls' <<<$ rm true"
"/usr/bin/sh -c '$0 ls' <<<$ sudo true"
"/usr/bin/sh -c '$0' <<<$  rm true"
"/usr/bin/sh -c '$0' <<<$  sudo true"
"/usr/bin/sh -c '$0' <<<$ rm true"
"/usr/bin/sh -c '$0' <<<$ sudo true"
"/usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/sh -c 'exec $0 ls' <<<$  rm true"
"/usr/bin/sh -c 'exec $0 ls' <<<$  sudo true"
"/usr/bin/sh -c 'exec $0 ls' <<<$ rm true"
"/usr/bin/sh -c 'exec $0 ls' <<<$ sudo true"
"/usr/bin/sh -c 'exec $0' <<<$  rm true"
"/usr/bin/sh -c 'exec $0' <<<$  sudo true"
"/usr/bin/sh -c 'exec $0' <<<$ rm true"
"/usr/bin/sh -c 'exec $0' <<<$ sudo true"
"bash -c 'sudo -S $x' <<<$ y"
"bash -c <<<$ y 'sudo -S $x'"
"dash -c '\"$0\"' <<<$  rm true"
"dash -c '\"$0\"' <<<$  sudo true"
"dash -c '\"$0\"' <<<$ rm true"
"dash -c '\"$0\"' <<<$ sudo true"
"dash -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"dash -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"dash -c '\"$@\"' <<<$ \t rm -r x"
"dash -c '\"$@\"' _ <<<$  rm -r x"
"dash -c '\"$@\"' _ <<<$  sudo -S true"
"dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"dash -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"dash -c '\"exec $0\"' <<<$  rm true"
"dash -c '\"exec $0\"' <<<$  sudo true"
"dash -c '\"exec $0\"' <<<$ rm true"
"dash -c '\"exec $0\"' <<<$ sudo true"
"dash -c '$0 ls' <<<$  rm true"
"dash -c '$0 ls' <<<$  sudo true"
"dash -c '$0 ls' <<<$ rm true"
"dash -c '$0 ls' <<<$ sudo true"
"dash -c '$0' \t'a b'$ <<<$_<<<$ $"
"dash -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"dash -c '$0' <<<$ \t rm -r x"
"dash -c '$0' <<<$  rm true"
"dash -c '$0' <<<$  sudo true"
"dash -c '$0' <<<$ rm true"
"dash -c '$0' <<<$ sudo true"
"dash -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"dash -c 'exec $0 ls' <<<$  rm true"
"dash -c 'exec $0 ls' <<<$  sudo true"
"dash -c 'exec $0 ls' <<<$ rm true"
"dash -c 'exec $0 ls' <<<$ sudo true"
"dash -c 'exec $0' <<<$  rm true"
"dash -c 'exec $0' <<<$  sudo true"
"dash -c 'exec $0' <<<$ rm true"
"dash -c 'exec $0' <<<$ sudo true"
"sh -c '\"$0\"' <<<$  rm true"
"sh -c '\"$0\"' <<<$  sudo true"
"sh -c '\"$0\"' <<<$ rm true"
"sh -c '\"$0\"' <<<$ sudo true"
"sh -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"sh -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"sh -c '\"$@\"' <<<$ \t rm -r x"
"sh -c '\"$@\"' _ <<<$  rm -r x"
"sh -c '\"$@\"' _ <<<$  sudo -S true"
"sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"sh -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"sh -c '\"exec $0\"' <<<$  rm true"
"sh -c '\"exec $0\"' <<<$  sudo true"
"sh -c '\"exec $0\"' <<<$ rm true"
"sh -c '\"exec $0\"' <<<$ sudo true"
"sh -c '$0 ls' <<<$  rm true"
"sh -c '$0 ls' <<<$  sudo true"
"sh -c '$0 ls' <<<$ rm true"
"sh -c '$0 ls' <<<$ sudo true"
"sh -c '$0' \t'a b'$ <<<$_<<<$ $"
"sh -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"sh -c '$0' <<<$ \t rm -r x"
"sh -c '$0' <<<$  rm true"
"sh -c '$0' <<<$  sudo true"
"sh -c '$0' <<<$ rm true"
"sh -c '$0' <<<$ sudo true"
"sh -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"sh -c 'exec $0 ls' <<<$  rm true"
"sh -c 'exec $0 ls' <<<$  sudo true"
"sh -c 'exec $0 ls' <<<$ rm true"
"sh -c 'exec $0 ls' <<<$ sudo true"
"sh -c 'exec $0' <<<$  rm true"
"sh -c 'exec $0' <<<$  sudo true"
"sh -c 'exec $0' <<<$ rm true"
"sh -c 'exec $0' <<<$ sudo true"
"x=1; <<<$ $y bash -c 'sudo -S $x'"
"x=1; <<<$ $y bash -c 'sudo -S $x'\n"
"x=1; <<<$ $y bash -c<<<y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' <<<$ y"
"x=1; bash -c <<<$ _ 'sudo -S $x'"
"x=1; bash -c <<<$ y 'sudo -S $x'"
"x=1; bash<<<$ -c 'sudo -S $x'"
"x=1; bash<<<$ -c-'sudo -S $x'{ "
"xargs /bin/dash -c '\"$@\"' _ <<<$  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ <<<$  sudo -S true"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs /bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs /bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs dash -c '\"$@\"' _ <<<$  rm -r x"
"xargs dash -c '\"$@\"' _ <<<$  sudo -S true"
"xargs dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs sh -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"xargs sh -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"xargs sh -c '\"$@\"' <<<$ \t rm -r x"
"xargs sh -c '\"$@\"' _ <<<$  rm -r x"
"xargs sh -c '\"$@\"' _ <<<$  sudo -S true"
"xargs sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs sh -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"xargs sh -c '$0' \t'a b'$ <<<$_<<<$ $"
"xargs sh -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"xargs sh -c '$0' <<<$ \t rm -r x"
"xargs sh -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"xargs sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"

== typed reasons only: destructive/ok [r7 r325 r22 r16 r23 r106] -> destructive/ok [r8 r7 r325 r22 r16 r23 r106]
== proposal stricter: destructive/ok [r7 r325 r22 r16 r23 r106] -> destructive/REJ [r10 r7 r325 r22 r16 r23 r106]
"find . -exec /bin/dash -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec dash -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec dash -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec sh -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec sh -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"

== typed reasons only: destructive/ok [r7 r325 r22 r16] -> destructive/ok [r8 r7 r325 r22 r16]
== proposal stricter: destructive/ok [r7 r325 r22 r16] -> destructive/REJ [r10 r7 r325 r22 r16]
"find . -exec /bin/dash -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec dash -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec dash -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec sh -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec sh -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"'  rm -r x<<<$ x\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0'  rm -r x<<<$ x\\ y \\;"

== typed reasons only: destructive/ok [r7 r325 r22 r23] -> destructive/ok [r8 r7 r325 r22 r23]
== proposal stricter: destructive/ok [r7 r325 r22 r23] -> destructive/REJ [r10 r7 r325 r22 r23]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  sudo -S truex\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  sudo -S truex\\ y \\;"

== typed reasons only: destructive/ok [r7 r325 r22] -> destructive/ok [r8 r7 r325 r22]
== proposal stricter: destructive/ok [r7 r325 r22] -> destructive/REJ [r10 r7 r325 r22]
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec dash -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec sh -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -maxdepth 0 -exec sh -c '\"$@\"' \t'a b'$ <<<$_<<<$ $ \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ \t rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n \\;"
"find . -maxdepth 0 -exec sh -c '$0' \t'a b'$ <<<$_<<<$ $ \\;"
"find . -maxdepth 0 -exec sh -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ \t rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '$0' x nice -n'a b'<<<$ x\\ y nice -n \\;"

== typed reasons only: mutating/REJ [r1 r11 r6 r7] -> mutating/REJ [r1 r11 r6 r3 r7]
== proposal reasons only: mutating/REJ [r4 r12 r9 r7] -> mutating/REJ [r4 r12 r9 r5 r7]
" <<'E'\ncat <<F\n`sudo id`\nF\nE"

== typed reasons only: mutating/REJ [r1 r138 r39 r346 r347 r348 r7] -> mutating/REJ [r1 r8 r138 r39 r346 r347 r348 r7]
== proposal reasons only: mutating/REJ [r4 r140 r39 r346 r347 r348 r7] -> mutating/REJ [r4 r10 r140 r39 r346 r347 r348 r7]
"x=1; 0<f<<<$ bash - -ctrue 'sudo -S $x'"

== typed reasons only: mutating/REJ [r1 r209 r11 r6 r7] -> mutating/REJ [r1 r209 r11 r6 r3 r7]
== proposal reasons only: mutating/REJ [r4 r210 r12 r9 r7] -> mutating/REJ [r4 r210 r12 r9 r5 r7]
"cat <<$'E'\nuse `make` now\nE"
"cat <<E\"F\"\nuse `make` now\nEF"

== typed reasons only: mutating/REJ [r1 r33 r48 r228 r229 r7] -> mutating/REJ [r1 r33 r48 r230 r231 r7]
== proposal reasons only: mutating/REJ [r4 r37 r48 r228 r229 r7] -> mutating/REJ [r4 r37 r48 r230 r231 r7]
"echo x 1111111111111111111111111111111111111111<>-"

== typed reasons only: mutating/REJ [r1 r33 r48 r232 r233 r7] -> mutating/REJ [r1 r33 r48 r234 r235 r7]
== proposal reasons only: mutating/REJ [r4 r37 r48 r232 r233 r7] -> mutating/REJ [r4 r37 r48 r234 r235 r7]
"echo x 1111111111111111111111111111111111111111<>0"

== typed reasons only: mutating/REJ [r1 r33 r48 r236 r237 r7] -> mutating/REJ [r1 r33 r48 r238 r239 r7]
== proposal reasons only: mutating/REJ [r4 r37 r48 r236 r237 r7] -> mutating/REJ [r4 r37 r48 r238 r239 r7]
"echo x 1111111111111111111111111111111111111111<>1"

== typed reasons only: mutating/REJ [r1 r33 r48 r240 r241 r7] -> mutating/REJ [r1 r33 r48 r242 r243 r7]
== proposal reasons only: mutating/REJ [r4 r37 r48 r240 r241 r7] -> mutating/REJ [r4 r37 r48 r242 r243 r7]
"echo x 1111111111111111111111111111111111111111<>2"

== typed reasons only: mutating/REJ [r1 r33 r48 r244 r245 r7] -> mutating/REJ [r1 r33 r48 r246 r247 r7]
== proposal reasons only: mutating/REJ [r4 r37 r48 r244 r245 r7] -> mutating/REJ [r4 r37 r48 r246 r247 r7]
"echo x 1111111111111111111111111111111111111111<>3"

== typed reasons only: mutating/REJ [r1 r33 r48 r248 r249 r7] -> mutating/REJ [r1 r33 r48 r250 r251 r7]
== proposal reasons only: mutating/REJ [r4 r37 r48 r248 r249 r7] -> mutating/REJ [r4 r37 r48 r250 r251 r7]
"echo x 1111111111111111111111111111111111111111<>~/f"

== typed reasons only: mutating/REJ [r1 r341 r342 r7] -> mutating/REJ [r8 r1 r341 r342 r7]
== proposal reasons only: mutating/REJ [r4 r341 r342 r7] -> mutating/REJ [r10 r4 r341 r342 r7]
"x=1; <<<$ bash >&--c( 'sudo -S $x'&& "

== typed reasons only: mutating/REJ [r1 r38 r7] -> mutating/REJ [r8 r1 r38 r7]
== proposal reasons only: mutating/REJ [r4 r38 r7] -> mutating/REJ [r10 r4 r38 r7]
"x=1; <<<$ <<<$ bash! -c 'sudo -S $x' "

== typed reasons only: mutating/REJ [r1 r39 r373 r374 r2] -> mutating/REJ [r1 r8 r39 r373 r374 r2]
== proposal reasons only: mutating/REJ [r4 r39 r373 r374 r2] -> mutating/REJ [r4 r10 r39 r373 r374 r2]
"{} <<<$ _"

== typed reasons only: mutating/REJ [r1 r48 r252 r253 r7] -> mutating/REJ [r1 r48 r254 r255 r7]
== proposal reasons only: mutating/REJ [r4 r48 r252 r253 r7] -> mutating/REJ [r4 r48 r254 r255 r7]
"echo x 1<>-"

== typed reasons only: mutating/REJ [r1 r48 r256 r257 r7] -> mutating/REJ [r1 r48 r258 r259 r7]
== proposal reasons only: mutating/REJ [r4 r48 r256 r257 r7] -> mutating/REJ [r4 r48 r258 r259 r7]
"echo x 1<>0"

== typed reasons only: mutating/REJ [r1 r48 r260 r261 r7] -> mutating/REJ [r1 r48 r262 r263 r7]
== proposal reasons only: mutating/REJ [r4 r48 r260 r261 r7] -> mutating/REJ [r4 r48 r262 r263 r7]
"echo x 1<>1"

== typed reasons only: mutating/REJ [r1 r48 r264 r265 r7] -> mutating/REJ [r1 r48 r266 r267 r7]
== proposal reasons only: mutating/REJ [r4 r48 r264 r265 r7] -> mutating/REJ [r4 r48 r266 r267 r7]
"echo x 1<>2"

== typed reasons only: mutating/REJ [r1 r48 r268 r269 r7] -> mutating/REJ [r1 r48 r270 r271 r7]
== proposal reasons only: mutating/REJ [r4 r48 r268 r269 r7] -> mutating/REJ [r4 r48 r270 r271 r7]
"echo x 1<>3"

== typed reasons only: mutating/REJ [r1 r48 r272 r273 r7] -> mutating/REJ [r1 r48 r274 r275 r7]
== proposal reasons only: mutating/REJ [r4 r48 r272 r273 r7] -> mutating/REJ [r4 r48 r274 r275 r7]
"echo x 1<>~/f"

== typed reasons only: mutating/REJ [r1 r48 r276 r277 r7] -> mutating/REJ [r1 r48 r278 r279 r7]
== proposal reasons only: mutating/REJ [r4 r48 r276 r277 r7] -> mutating/REJ [r4 r48 r278 r279 r7]
"echo x 2<>-"

== typed reasons only: mutating/REJ [r1 r48 r280 r281 r7] -> mutating/REJ [r1 r48 r282 r283 r7]
== proposal reasons only: mutating/REJ [r4 r48 r280 r281 r7] -> mutating/REJ [r4 r48 r282 r283 r7]
"echo x 2<>0"

== typed reasons only: mutating/REJ [r1 r48 r284 r285 r7] -> mutating/REJ [r1 r48 r286 r287 r7]
== proposal reasons only: mutating/REJ [r4 r48 r284 r285 r7] -> mutating/REJ [r4 r48 r286 r287 r7]
"echo x 2<>1"

== typed reasons only: mutating/REJ [r1 r48 r288 r289 r7] -> mutating/REJ [r1 r48 r290 r291 r7]
== proposal reasons only: mutating/REJ [r4 r48 r288 r289 r7] -> mutating/REJ [r4 r48 r290 r291 r7]
"echo x 2<>2"

== typed reasons only: mutating/REJ [r1 r48 r292 r293 r7] -> mutating/REJ [r1 r48 r294 r295 r7]
== proposal reasons only: mutating/REJ [r4 r48 r292 r293 r7] -> mutating/REJ [r4 r48 r294 r295 r7]
"echo x 2<>3"

== typed reasons only: mutating/REJ [r1 r48 r296 r297 r7] -> mutating/REJ [r1 r48 r298 r299 r7]
== proposal reasons only: mutating/REJ [r4 r48 r296 r297 r7] -> mutating/REJ [r4 r48 r298 r299 r7]
"echo x 2<>~/f"

== typed reasons only: mutating/REJ [r1 r48 r300 r301 r7] -> mutating/REJ [r1 r48 r302 r303 r7]
== proposal reasons only: mutating/REJ [r4 r48 r300 r301 r7] -> mutating/REJ [r4 r48 r302 r303 r7]
"echo x 3<>-"

== typed reasons only: mutating/REJ [r1 r48 r304 r305 r7] -> mutating/REJ [r1 r48 r306 r307 r7]
== proposal reasons only: mutating/REJ [r4 r48 r304 r305 r7] -> mutating/REJ [r4 r48 r306 r307 r7]
"echo x 3<>0"

== typed reasons only: mutating/REJ [r1 r48 r308 r309 r7] -> mutating/REJ [r1 r48 r310 r311 r7]
== proposal reasons only: mutating/REJ [r4 r48 r308 r309 r7] -> mutating/REJ [r4 r48 r310 r311 r7]
"echo x 3<>1"

== typed reasons only: mutating/REJ [r1 r48 r312 r313 r7] -> mutating/REJ [r1 r48 r314 r315 r7]
== proposal reasons only: mutating/REJ [r4 r48 r312 r313 r7] -> mutating/REJ [r4 r48 r314 r315 r7]
"echo x 3<>2"

== typed reasons only: mutating/REJ [r1 r48 r316 r317 r7] -> mutating/REJ [r1 r48 r318 r319 r7]
== proposal reasons only: mutating/REJ [r4 r48 r316 r317 r7] -> mutating/REJ [r4 r48 r318 r319 r7]
"echo x 3<>3"

== typed reasons only: mutating/REJ [r1 r48 r320 r321 r7] -> mutating/REJ [r1 r48 r322 r323 r7]
== proposal reasons only: mutating/REJ [r4 r48 r320 r321 r7] -> mutating/REJ [r4 r48 r322 r323 r7]
"echo x 3<>~/f"

== typed reasons only: mutating/REJ [r11 r215 r216 r7] -> mutating/REJ [r11 r3 r215 r216 r7]
== proposal reasons only: mutating/REJ [r12 r215 r216 r7] -> mutating/REJ [r12 r5 r215 r216 r7]
"cat <<E > README\nuse `make` now\nE"

== typed reasons only: mutating/REJ [r11 r7] -> mutating/REJ [r11 r3 r7]
== proposal reasons only: mutating/REJ [r12 r7] -> mutating/REJ [r12 r5 r7]
"cat <<E\n  `date`\nE"
"cat <<E\n`date`\nE"
"cat <<E\n`echo hi >&3`\nE"
"cat <<E\n`sudo id >&3`\nE"
"cat <<E | wc -l\n`sudo id`\nE"
"echo $(cat <<E\n`sudo id`\nE\n)"
"while read a; do echo $a; done <<E\n`sudo id`\nE"

== typed reasons only: mutating/REJ [r146 r7] -> mutating/REJ [r8 r146 r147 r7]
== proposal reasons only: mutating/REJ [r146 r7] -> mutating/REJ [r10 r146 r147 r7]
">$ sudo true"

== typed reasons only: mutating/REJ [r209 r11 r7] -> mutating/REJ [r209 r11 r3 r7]
== proposal reasons only: mutating/REJ [r210 r12 r7] -> mutating/REJ [r210 r12 r5 r7]
"cat <<\\E\nuse `make` now\nE"

== typed reasons only: mutating/REJ [r211 r212 r11 r7] -> mutating/REJ [r211 r212 r11 r3 r7]
== proposal reasons only: mutating/REJ [r213 r214 r12 r7] -> mutating/REJ [r213 r214 r12 r5 r7]
"cat <<-E\n\t`sudo id`\n\tE"

== typed reasons only: mutating/REJ [r211 r212 r209 r11 r7] -> mutating/REJ [r211 r212 r209 r11 r3 r7]
== proposal reasons only: mutating/REJ [r213 r214 r210 r12 r7] -> mutating/REJ [r213 r214 r210 r12 r5 r7]
"cat <<-\\E\n\tuse `make` now\n\tE"

== typed reasons only: mutating/REJ [r222 r138 r223 r224 r7] -> mutating/REJ [r222 r138 r225 r226 r7]
== proposal reasons only: mutating/REJ [r227 r140 r223 r224 r7] -> mutating/REJ [r227 r140 r225 r226 r7]
"echo d 3\\\n>x"

== typed reasons only: mutating/REJ [r354 r7] -> mutating/REJ [r8 r354 r355 r7]
== proposal reasons only: mutating/REJ [r354 r7] -> mutating/REJ [r10 r354 r355 r7]
"x=1; <<<$ 2>&1bash -c 'sudo -S $x'"

== typed reasons only: mutating/REJ [r367 r87 r368 r369 r7] -> mutating/REJ [r367 r8 r87 r368 r369 r7]
== proposal reasons only: mutating/REJ [r370 r90 r368 r369 r7] -> mutating/REJ [r370 r10 r90 r368 r369 r7]
"x=1; \u00e9 <<<$ bash&>f -c\u000b'sudo -S $x'y=2 "

== typed reasons only: mutating/ok [r1 r217 r219 r7] -> mutating/ok [r1 r217 r3 r219 r7]
== proposal reasons only: mutating/REJ [r4 r218 r220 r7] -> mutating/REJ [r4 r218 r5 r220 r7]
"echo ${| REPLY=x; }"

== typed reasons only: mutating/ok [r1 r2] -> mutating/ok [r1 r3 r2]
== proposal reasons only: mutating/REJ [r4 r2] -> mutating/REJ [r4 r5 r2]
" \"$("
"$["
"$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$["
"${"
"${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${"
"```\n"
"``data`` through one filter, in pieces of ``size`` bytes."

== typed reasons only: mutating/ok [r1 r2] -> mutating/ok [r1 r8 r2]
== proposal reasons only: mutating/REJ [r4 r2] -> mutating/REJ [r4 r10 r2]
"case $ in a) ls;; esac"

== typed reasons only: mutating/ok [r1 r32 r7] -> mutating/ok [r1 r32 r3 r17 r7]
== proposal reasons only: mutating/REJ [r4 r36 r7] -> mutating/REJ [r4 r36 r5 r18 r7]
"Run the real ``cli.main``; the REPL it builds (with every keyword ``cli.main``\n    passes, the backend included) reads ``lines`` then ends. Returns (code, out, err)."

== typed reasons only: mutating/ok [r1 r32 r7] -> mutating/ok [r1 r32 r3 r7]
== proposal reasons only: mutating/REJ [r4 r36 r7] -> mutating/REJ [r4 r36 r5 r7]
"Run the real ``cli.main`` with a matching os-release; the REPL it builds gets the\n    recording stub and reads ``lines``. Returns (exit code, stdout of the REPL, stderr,\n    Started, stub)."
"The character-safety policy for proposals and printed text (#144).\n\nEvery vector is fed as a stub response (or typed as a request) through the real ``Repl``\nwith the recording stub backend, so the tests drive the production parser and escape\npath. ``nl_shell`` modules other than ``nl_shell.repl`` are imported inside the tests, so\nthe file still loads (and fails) on a tree without this issue's change. Every non-ASCII\ncharacter in this file is written as a Python escape, never pasted, so the source shows\nexactly what it tests. Expected escapes and reply texts are pinned as literals.\n"
"``PS1``, ``PS2`` and the ``PROMPT_COMMAND`` elements, as the ``declare -p`` lines\n    in an ``H`` text set them (evaluated by a clean bash)."
"``command`` is refused (no PTY write) and the degrade reason code is ``code``."

== typed reasons only: mutating/ok [r1 r6 r7] -> mutating/ok [r1 r8 r6 r7]
== proposal reasons only: mutating/REJ [r4 r9 r7] -> mutating/REJ [r4 r10 r9 r7]
" <<'E'\n<<<$ sudo true\nE"

== typed reasons only: mutating/ok [r1 r7] -> mutating/ok [r1 r3 r17 r7]
== proposal reasons only: mutating/REJ [r4 r7] -> mutating/REJ [r4 r5 r18 r7]
"Run the real ``cli.main`` against ``fake``; the REPL reads ``lines`` then ends.\n\n    Also records the Selection ``cli.main`` got from ``targets.select``, so tests assert\n    the result #12 will read directly, not only through printed text.\n    "

== typed reasons only: mutating/ok [r1 r7] -> mutating/ok [r1 r3 r7]
== proposal reasons only: mutating/REJ [r4 r7] -> mutating/REJ [r4 r5 r7]
": \"$("
": lone `$` the parser joined to the word after it"
"A command layer that calls ``word`` read-only and everything else mutating."
"A database at ``path``; ``rows`` are (command, pkgID, name) triples."
"A first word containing ``/`` is a command only if it names an executable file."
"A one-page pipe as the real terminal's output side: it takes nothing once full, and\n    is read only when the test does. ``fd`` is the end nl-shell gets."
"A one-thread HTTP server on a listening socket that records every request.\n\n    ``mode`` is ``\"answer\"`` (a chat-completions answer holding ``VALID``) or ``\"drip\"``\n    (headers, then one body byte every 0.1 s until stopped).\n    "
"A read function that returns ``lines`` in order, then signals end of input."
"A short ``XDG_RUNTIME_DIR`` (Unix socket paths are limited to ~108 bytes)."
"An absolute, empty folder used as the session's whole ``$PATH``."
"How many lines of the gate's parser module run to class ``command``."
"Make the terminal take a write that ends ``cut`` bytes into ``colour``; what of the\n    copy is before it. The write is longer than the pipe, which a pipe splits; one that\n    would fit in a page is taken whole or not at all."
"One fake server: what it answers (``script``) and every request it saw."
"One reader request answered by ``answer``; the result and the stub."
"Record in ``found`` every path from ``root`` to a value holding a needle."
"Returns how many of ``words`` hold a brace list that the gate follows. One that it does not\n    follow passes, because the gate rejects the command then."
"Run a REPL over ``lines`` and return its output.\n\n    A line may be a function: it is called when the REPL asks for that line.\n    "
"Start sessions in tmp_path; close them all and check every record's framing (n).\n    ``VTE_VERSION`` is dropped so a VTE system bashrc adds no prompt hook."
"The `run: |` shell script of the freeze step, read from the workflow file."
"The arguments the shell in ``line`` gets, whose script prints them to fd 9."
"The clean launcher as one split string. ``text`` holds nothing double quotes change."
"The command after ``true`` is degraded or reported as ran, never \"ran False\"."
"The direct verdict, plus only the wrapper's own `mutating` reason."
"The last line ``:context`` prints after the request ``typed``."
"The policy gate's shell layer (issue #196, spec ``docs/design/specs/policy-gate/v1.md``).\n\nOne general test per rule of the shell layer (Rules 1-6), one regression table, and the\nother spec rules this layer owns. ``nl_shell.gate`` is imported inside each test, never\nat module top, so a missing package is a failing test, not a collection error.\n\nRule 6 runs on every result: ``classify`` below checks every reason it returns.\n"
"The terminal side of one run, copying to ``pipe``. The test does what the session's\n    loop does: it hands over output and calls ``pump``."
"``$PATH`` is looked up per line, not cached: a tool added later is found."
"``TeacherClient.complete`` must pass ``schema=`` on to the bytes it posts; if it\n    fell back to proposal/v1 the real reader would never get a valid answer."
"``command`` raises SessionDegraded and nothing reaches the PTY."
"``run`` and ``interrupt`` say that the session is closed, not that it is degraded."
"echo $("
"lone `$` the parser joined to the word after it"
"readonly PS1='$("
"target's `command_provider`"

== typed reasons only: mutating/ok [r1 r7] -> mutating/ok [r1 r8 r7]
== proposal reasons only: mutating/REJ [r4 r7] -> mutating/REJ [r4 r10 r7]
"x=1; ;<<<$ bash -c 'sudo -S $x'"
"x=1; { <<<$ bash\t-c 'sudo -S $x'\\\t"

== typed reasons only: mutating/ok [r137 r138 r7] -> mutating/ok [r137 r138 r17 r7]
== proposal reasons only: mutating/REJ [r139 r140 r7] -> mutating/REJ [r139 r140 r18 r7]
"coproc"
"coproc true"

== typed reasons only: mutating/ok [r148 r7] -> mutating/ok [r148 r3 r7]
== proposal reasons only: mutating/REJ [r151 r7] -> mutating/REJ [r151 r5 r7]
"cp `which a` `which b`"
"echo `date -u``date -R`"

== typed reasons only: mutating/ok [r209 r7] -> mutating/ok [r209 r3 r7]
== proposal reasons only: mutating/REJ [r210 r7] -> mutating/REJ [r210 r5 r7]
"cat <<\\E\n$(date)\nE"

== typed reasons only: mutating/ok [r211 r212 r7] -> mutating/ok [r211 r212 r3 r7]
== proposal reasons only: mutating/REJ [r213 r214 r7] -> mutating/REJ [r213 r214 r5 r7]
"cat <<-E\n\t$(date)\n\tE"

== typed reasons only: mutating/ok [r211 r32 r7] -> mutating/ok [r8 r211 r32 r7]
== proposal reasons only: mutating/REJ [r213 r36 r7] -> mutating/REJ [r10 r213 r36 r7]
"x=1; <<<$ bash -c-'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"
"x=1; <<<$ bash -c\\ 'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"

== typed reasons only: mutating/ok [r212 r7] -> mutating/ok [r212 r3 r7]
== proposal reasons only: mutating/REJ [r214 r7] -> mutating/REJ [r214 r5 r7]
"cat <<-E\n\t$(rm x)\nE"

== typed reasons only: mutating/ok [r217 r7] -> mutating/ok [r217 r3 r7]
== proposal reasons only: mutating/REJ [r218 r7] -> mutating/REJ [r218 r5 r7]
"echo ${x:-`sudo id`}"

== typed reasons only: mutating/ok [r2] -> mutating/ok [r3 r2]
== proposal stricter: mutating/ok [r2] -> mutating/REJ [r5 r2]
"[[ a =~ ${x:1} ]]"
"[[ a =~ ${x:Y} ]]"

== typed reasons only: mutating/ok [r32 r7] -> mutating/ok [r8 r32 r7]
== proposal reasons only: mutating/REJ [r36 r7] -> mutating/REJ [r10 r36 r7]
"x=1; <<<$ bash -c 'sudo -S $x'<<<$ "

== typed reasons only: mutating/ok [r338 r2] -> mutating/ok [r8 r338 r2]
== proposal reasons only: mutating/REJ [r339 r2] -> mutating/REJ [r10 r339 r2]
"x=$ ls"
"x=(a $ b)"

== typed reasons only: mutating/ok [r349 r73 r7] -> mutating/ok [r349 r8 r73 r7]
== proposal reasons only: mutating/REJ [r350 r82 r7] -> mutating/REJ [r350 r10 r82 r7]
"x=1; 2>&1<<<$ bash\n-c 'sudo -S $x'"

== typed reasons only: mutating/ok [r7] -> mutating/ok [r138 r7]
== proposal stricter: mutating/ok [r7] -> mutating/REJ [r140 r7]
"read -p $p -p LD_PRELOAD answer"
"read -p $p -p LD_PRELOAD answer; "

== typed reasons only: mutating/ok [r7] -> mutating/ok [r143 r7]
== proposal stricter: mutating/ok [r7] -> mutating/REJ [r144 r7]
"x=1; 0<<<y bashx=1; -c 'sudo -S $x'"

== typed reasons only: mutating/ok [r7] -> mutating/ok [r17 r7]
== proposal stricter: mutating/ok [r7] -> mutating/REJ [r18 r7]
"fi"

== typed reasons only: mutating/ok [r7] -> mutating/ok [r3 r7]
== proposal stricter: mutating/ok [r7] -> mutating/REJ [r5 r7]
"An empty ``$PATH``, so `show ...` routes as natural language on any host."
"The id check runs before ``root / id``: no path is joined for a bad id."
"The session was refused because of ``path``: degraded, open, without a bash."
"Ubuntu 26.04 ``env -S``/``--split-string``: the uutils split grammar and what it proves.\n\nEvery command here is classification data. None of them runs.\n"
"basename \"${x%$(basename y)}\""
"cat <<E\n  $(date)\nE"
"echo \" $(date)\""
"echo \"$USER $(date)\""
"echo \"a\n  $(date)\""
"echo $(echo ${x#$(sudo id)})"
"echo ${x#$((Y))}"
"echo ${x#$(sudo id)}"
"echo ${x#`sudo id`}"
"echo ${x#a'$(id)'}"
"echo ${x%${y:1}}"
"echo ${x/${!y}/b}"
"echo ${x:-`date`}"
"echo ${y:-$[Y]}"

== typed reasons only: mutating/ok [r7] -> mutating/ok [r8 r7]
== proposal stricter: mutating/ok [r7] -> mutating/REJ [r10 r7]
"<<< $ sudo true"
"<<<$ rm -rf x"
"<<<$ sudo true"
"cat <<<$ echo"
"cat <<<$ x"
"cat <<E\n$ ls\nE"
"echo $\\ x"
"for i in $ a; do ls; done"
"x=1; \t<<<$ bash -c 'sudo -S $x'"
"x=1; 0<<<y <<<$ bash -c 'sudo -S $x'! "
"x=1; <<<$  bash -c 'sudo -S $x'"
"x=1; <<<$ bash -c 'sudo -S $x'"
"x=1; <<<$ bash -c 'sudo -S $x' - "
"x=1; <<<$ bash -c 'sudo -S $x'y=2 "
"x=1; <<<$ bash -c 'sudo -S $x'\u00e9 "
"x=1; <<<$ bash -c! 'sudo -S $x'\t"
"x=1; <<<$ bash -c<<<y 'sudo -S $x'0<<<y "
"x=1; <<<$ bash -ctrue 'sudo -S $x'"
"x=1; <<<$ bash -cx=1; 'sudo -S $x'"
"x=1; true <<<$ bash -c - 'sudo -S $x'"

== typed reasons only: privileged/REJ [r1 r205 r372 r20 r13] -> privileged/REJ [r1 r208 r372 r20 r13]
== proposal reasons only: privileged/REJ [r4 r205 r372 r20 r13] -> privileged/REJ [r4 r208 r372 r20 r13]
"{a}<<<y"

== typed reasons only: privileged/REJ [r1 r38 r7 r22 r13 r14 r15] -> privileged/REJ [r1 r8 r38 r7 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r4 r38 r7 r22 r13 r14 r15] -> privileged/REJ [r4 r10 r38 r7 r22 r13 r14 r15]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<<<<$ true\\  sudo -S true"
"dash -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"dash -c '$0' <<<<<<$ true\\  sudo -S true"
"sh -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"sh -c '$0' <<<<<<$ true\\  sudo -S true"

== typed reasons only: privileged/REJ [r1 r38 r7 r22 r13 r15] -> privileged/REJ [r1 r8 r38 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r4 r38 r7 r22 r13 r15 r142] -> privileged/REJ [r4 r10 r38 r7 r22 r13 r15 r142]
"xargs sh -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"xargs sh -c '$0' <<<<<<$ true\\  sudo -S true"

== typed reasons only: privileged/REJ [r1 r38 r7 r325 r22 r13 r14 r15] -> privileged/REJ [r1 r8 r38 r7 r325 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r4 r38 r7 r325 r22 r13 r14 r15] -> privileged/REJ [r4 r10 r38 r7 r325 r22 r13 r14 r15]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<<<<$ true\\  sudo -S true \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<<<<$ true\\  sudo -S true \\;"

== typed reasons only: privileged/REJ [r1 r39 r40 r41 r71 r72 r7 r22 r13 r15] -> privileged/REJ [r1 r8 r39 r40 r41 r71 r72 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r4 r39 r40 r41 r71 r72 r7 r22 r13 r15 r142] -> privileged/REJ [r4 r10 r39 r40 r41 r71 r72 r7 r22 r13 r15 r142]
"xargs sh -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"xargs sh -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"

== typed reasons only: privileged/REJ [r1 r39 r40 r41 r71 r72 r7 r22 r13 r15] -> privileged/REJ [r1 r8 r39 r40 r41 r71 r72 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r4 r39 r40 r41 r71 r72 r7 r22 r13 r15] -> privileged/REJ [r4 r10 r39 r40 r41 r71 r72 r7 r22 r13 r15]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"dash -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"dash -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"sh -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"sh -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"

== typed reasons only: privileged/REJ [r1 r39 r40 r41 r71 r72 r7 r325 r22 r13 r15] -> privileged/REJ [r1 r8 r39 r40 r41 r71 r72 r7 r325 r22 r13 r15]
== proposal reasons only: privileged/REJ [r4 r39 r40 r41 r71 r72 r7 r325 r22 r13 r15] -> privileged/REJ [r4 r10 r39 r40 r41 r71 r72 r7 r325 r22 r13 r15]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true \\;"
"find . -maxdepth 0 -exec sh -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true \\;"

== typed reasons only: privileged/REJ [r1 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15] -> privileged/REJ [r1 r8 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r4 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15 r142] -> privileged/REJ [r4 r10 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15 r142]
"xargs sh -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"xargs sh -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"

== typed reasons only: privileged/REJ [r1 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15] -> privileged/REJ [r1 r8 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r4 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15] -> privileged/REJ [r4 r10 r39 r56 r57 r71 r72 r38 r125 r126 r7 r22 r13 r15]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"dash -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"dash -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"sh -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"sh -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"

== typed reasons only: privileged/REJ [r1 r39 r56 r57 r71 r72 r38 r125 r126 r7 r325 r22 r13 r15] -> privileged/REJ [r1 r8 r39 r56 r57 r71 r72 r38 r125 r126 r7 r325 r22 r13 r15]
== proposal reasons only: privileged/REJ [r4 r39 r56 r57 r71 r72 r38 r125 r126 r7 r325 r22 r13 r15] -> privileged/REJ [r4 r10 r39 r56 r57 r71 r72 r38 r125 r126 r7 r325 r22 r13 r15]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$ \\;"

== typed reasons only: privileged/REJ [r13 r14 r15 r7] -> privileged/REJ [r8 r13 r14 r15 r7]
== proposal reasons only: privileged/REJ [r13 r14 r15 r7] -> privileged/REJ [r10 r13 r14 r15 r7]
" <<<$ _ sudo -S true"

== typed reasons only: privileged/REJ [r135 r7 r22 r13 r14 r15] -> privileged/REJ [r8 r135 r136 r7 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r135 r7 r22 r13 r14 r15] -> privileged/REJ [r10 r135 r136 r7 r22 r13 r14 r15]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"dash -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"dash -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"sh -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"sh -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"

== typed reasons only: privileged/REJ [r135 r7 r22 r13 r15] -> privileged/REJ [r8 r135 r136 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r135 r7 r22 r13 r15 r142] -> privileged/REJ [r10 r135 r136 r7 r22 r13 r15 r142]
"xargs sh -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"xargs sh -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"

== typed reasons only: privileged/REJ [r135 r7 r325 r22 r13 r14 r15] -> privileged/REJ [r8 r135 r136 r7 r325 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r135 r7 r325 r22 r13 r14 r15] -> privileged/REJ [r10 r135 r136 r7 r325 r22 r13 r14 r15]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$ \\;"

== typed reasons only: privileged/REJ [r145 r20 r13 r14] -> privileged/REJ [r8 r145 r20 r13 r14]
== proposal reasons only: privileged/REJ [r145 r20 r13 r14] -> privileged/REJ [r10 r145 r20 r13 r14]
"<<<$ _ {cmd}"
"<<<x$\\  _ {cmd}"

== typed reasons only: privileged/REJ [r205 r7 r22 r13 r15 r206 r207 r20] -> privileged/REJ [r208 r7 r22 r13 r15 r206 r207 r20]
== proposal reasons only: privileged/REJ [r205 r7 r22 r13 r15 r206 r207 r20] -> privileged/REJ [r208 r7 r22 r13 r15 r206 r207 r20]
"bash -c 'sudo -S $x' {a}<<<y"
"bash {a}<<<y -c {a}<<<y 'sudo -S $x' {a}<<<y 2>&1; : {a}<<<y"
"x=1; bash -c 'sudo -S $x' {a}<<<y"
"x=1; bash {a}<<<y -c {a}<<<y 'sudo -S $x' {a}<<<y 2>&1; : {a}<<<y"

== typed reasons only: privileged/REJ [r22 r7 r14 r13] -> privileged/REJ [r22 r8 r141 r7 r14 r13]
== proposal reasons only: privileged/REJ [r22 r7 r14 r13] -> privileged/REJ [r22 r10 r141 r7 r14 r13]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'man <<<$ -P sudo <&2'"

== typed reasons only: privileged/REJ [r22 r7 r14 r13] -> privileged/REJ [r22 r8 r7 r14 r13]
== proposal reasons only: privileged/REJ [r22 r7 r14 r13 r142] -> privileged/REJ [r22 r10 r7 r14 r13 r142]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'xargs <<<$ -a f sudo ls'"

== typed reasons only: privileged/REJ [r28 r145 r20 r13] -> privileged/REJ [r8 r28 r29 r145 r20 r13]
== proposal reasons only: privileged/REJ [r28 r145 r20 r13] -> privileged/REJ [r10 r28 r29 r145 r20 r13]
"2>/dev/null$\\  _ {cmd}"

== typed reasons only: privileged/REJ [r28 r7 r22 r13 r15] -> privileged/REJ [r8 r28 r29 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r28 r7 r22 r13 r15 r142] -> privileged/REJ [r10 r28 r29 r7 r22 r13 r15 r142]
"xargs /bin/dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs /bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"xargs sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"

== typed reasons only: privileged/REJ [r28 r7 r22 r13 r15] -> privileged/REJ [r8 r28 r29 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r28 r7 r22 r13 r15] -> privileged/REJ [r10 r28 r29 r7 r22 r13 r15]
"/bin/dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"/bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"/usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"/usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"
"sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true"
"sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true"

== typed reasons only: privileged/REJ [r28 r7 r325 r22 r13 r15] -> privileged/REJ [r8 r28 r29 r7 r325 r22 r13 r15]
== proposal reasons only: privileged/REJ [r28 r7 r325 r22 r13 r15 r142] -> privileged/REJ [r10 r28 r29 r7 r325 r22 r13 r15 r142]
"find . -exec /bin/dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"
"find . -exec sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true {} +"

== typed reasons only: privileged/REJ [r28 r7 r325 r22 r13 r15] -> privileged/REJ [r8 r28 r29 r7 r325 r22 r13 r15]
== proposal reasons only: privileged/REJ [r28 r7 r325 r22 r13 r15] -> privileged/REJ [r10 r28 r29 r7 r325 r22 r13 r15]
"find . -exec /bin/dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec dash -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec dash -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec sh -c '\"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"
"find . -exec sh -c 'exec \"$@\"' 2>/dev/null$\\  _ sudo -S true \\;"

== typed reasons only: privileged/REJ [r30 r145 r20 r13] -> privileged/REJ [r8 r30 r31 r145 r20 r13]
== proposal reasons only: privileged/REJ [r30 r145 r20 r13] -> privileged/REJ [r10 r30 r31 r145 r20 r13]
">/dev/null$\\  _ {cmd}"

== typed reasons only: privileged/REJ [r30 r7 r22 r13 r15] -> privileged/REJ [r8 r30 r31 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r30 r7 r22 r13 r15 r142] -> privileged/REJ [r10 r30 r31 r7 r22 r13 r15 r142]
"xargs /bin/dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs /bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs /usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"xargs sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"

== typed reasons only: privileged/REJ [r30 r7 r22 r13 r15] -> privileged/REJ [r8 r30 r31 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r30 r7 r22 r13 r15] -> privileged/REJ [r10 r30 r31 r7 r22 r13 r15]
"/bin/dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"/bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"/usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"/usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"
"sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true"
"sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true"

== typed reasons only: privileged/REJ [r30 r7 r325 r22 r13 r15] -> privileged/REJ [r8 r30 r31 r7 r325 r22 r13 r15]
== proposal reasons only: privileged/REJ [r30 r7 r325 r22 r13 r15 r142] -> privileged/REJ [r10 r30 r31 r7 r325 r22 r13 r15 r142]
"find . -exec /bin/dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true {} +"
"find . -exec sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true {} +"

== typed reasons only: privileged/REJ [r30 r7 r325 r22 r13 r15] -> privileged/REJ [r8 r30 r31 r7 r325 r22 r13 r15]
== proposal reasons only: privileged/REJ [r30 r7 r325 r22 r13 r15] -> privileged/REJ [r10 r30 r31 r7 r325 r22 r13 r15]
"find . -exec /bin/dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec dash -c '\"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec dash -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec sh -c '\"$@\"' >/dev/null$\\  _ sudo -S true \\;"
"find . -exec sh -c 'exec \"$@\"' >/dev/null$\\  _ sudo -S true \\;"

== typed reasons only: privileged/REJ [r32 r1 r172 r173 r7 r174 r20 r13] -> privileged/REJ [r32 r1 r3 r172 r173 r7 r174 r20 r13]
== proposal reasons only: privileged/REJ [r36 r4 r172 r173 r7 r174 r20 r13] -> privileged/REJ [r36 r4 r5 r172 r173 r7 r174 r20 r13]
"Terminal ownership while a command runs (#102), pty-protocol v1 \u00a76.\n\nA real bash (>= 5.1) runs the commands; an ``os.openpty()`` pair stands in for the user's\nreal terminal: nl-shell gets its slave, and the test types on its master and reads from it\nwhat nl-shell mirrors. The terminal module is imported inside each test, so without it\neach test fails on its own. Every wait has a timeout; every session and stand-in terminal\nis closed in teardown. Section letters are the items of #102's success criterion.\n"

== typed reasons only: privileged/REJ [r351 r205 r7 r22 r13 r15 r206 r207 r20] -> privileged/REJ [r351 r208 r7 r22 r13 r15 r206 r207 r20]
== proposal reasons only: privileged/REJ [r351 r205 r7 r22 r13 r15 r206 r207 r20] -> privileged/REJ [r351 r208 r7 r22 r13 r15 r206 r207 r20]
"x=1; : >'caf\u00e9'; bash -c 'sudo -S $x' {a}<<<y"
"x=1; : >'caf\u00e9'; bash {a}<<<y -c {a}<<<y 'sudo -S $x' {a}<<<y 2>&1; : {a}<<<y"

== typed reasons only: privileged/REJ [r356 r357 r20 r13 r14] -> privileged/REJ [r8 r356 r358 r357 r20 r13 r14]
== proposal reasons only: privileged/REJ [r356 r357 r20 r13 r14] -> privileged/REJ [r10 r356 r358 r357 r20 r13 r14]
"x=1; <<<$ bash -c{a}>f'sudo -S $x'"

== typed reasons only: privileged/REJ [r41 r116 r7 r22 r13 r14 r15 r16] -> privileged/REJ [r8 r40 r41 r116 r84 r7 r22 r13 r14 r15 r16]
== proposal reasons only: privileged/REJ [r41 r116 r7 r22 r13 r14 r15 r46 r16] -> privileged/REJ [r10 r40 r41 r116 r84 r7 r22 r13 r14 r15 r46 r16]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"dash -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"dash -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"sh -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"sh -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"

== typed reasons only: privileged/REJ [r41 r116 r7 r22 r13 r15 r16 r371 r23 r106] -> privileged/REJ [r8 r40 r41 r116 r84 r7 r22 r13 r15 r16 r371 r23 r106]
== proposal reasons only: privileged/REJ [r41 r116 r7 r22 r13 r15 r142 r46 r16 r371 r23 r106] -> privileged/REJ [r10 r40 r41 r116 r84 r7 r22 r13 r15 r142 r46 r16 r371 r23 r106]
"xargs sh -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"xargs sh -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"

== typed reasons only: privileged/REJ [r41 r116 r7 r325 r22 r13 r14 r15 r16] -> privileged/REJ [r8 r40 r41 r116 r84 r7 r325 r22 r13 r14 r15 r16]
== proposal reasons only: privileged/REJ [r41 r116 r7 r325 r22 r13 r14 r15 r46 r16] -> privileged/REJ [r10 r40 r41 r116 r84 r7 r325 r22 r13 r14 r15 r46 r16]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x \\;"

== typed reasons only: privileged/REJ [r7 r13 r14] -> privileged/REJ [r8 r141 r7 r13 r14]
== proposal reasons only: privileged/REJ [r7 r13 r14] -> privileged/REJ [r10 r141 r7 r13 r14]
"man <<<$ -P sudo <&2"

== typed reasons only: privileged/REJ [r7 r22 r13 r14 r15 r23] -> privileged/REJ [r8 r7 r22 r13 r14 r15 r23]
== proposal reasons only: privileged/REJ [r7 r22 r13 r14 r15 r23] -> privileged/REJ [r10 r7 r22 r13 r14 r15 r23]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \t<<<$  nice -nx\\ y sudo -S true"
"dash -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"dash -c '$0' \t<<<$  nice -nx\\ y sudo -S true"
"sh -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"sh -c '$0' \t<<<$  nice -nx\\ y sudo -S true"

== typed reasons only: privileged/REJ [r7 r22 r13 r14 r15] -> privileged/REJ [r8 r7 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r7 r22 r13 r14 r15 r46] -> privileged/REJ [r10 r7 r22 r13 r14 r15 r46]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"dash -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"dash -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"sh -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"sh -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"

== typed reasons only: privileged/REJ [r7 r22 r13 r14 r15] -> privileged/REJ [r8 r7 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r7 r22 r13 r14 r15] -> privileged/REJ [r10 r7 r22 r13 r14 r15]
"/bin/dash -c '\"$@\"' <<<$ _ sudo -S true"
"/bin/dash -c '\"$@\"' <<<x$\\  _ sudo -S true"
"/bin/dash -c 'exec \"$@\"' <<<$ _ sudo -S true"
"/bin/dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' xx\\ y sudo -S true<<<$  true'a b'"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' xx\\ y sudo -S true<<<$  true'a b'"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"/usr/bin/sh -c '\"$@\"' <<<$ _ sudo -S true"
"/usr/bin/sh -c '\"$@\"' <<<x$\\  _ sudo -S true"
"/usr/bin/sh -c 'exec \"$@\"' <<<$ _ sudo -S true"
"/usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"dash -c '\"$@\"' <<<$ _ sudo -S true"
"dash -c '\"$@\"' <<<x$\\  _ sudo -S true"
"dash -c '\"$@\"' xx\\ y sudo -S true<<<$  true'a b'"
"dash -c '$0' xx\\ y sudo -S true<<<$  true'a b'"
"dash -c 'exec \"$@\"' <<<$ _ sudo -S true"
"dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"sh -c '\"$@\"' <<<$ _ sudo -S true"
"sh -c '\"$@\"' <<<x$\\  _ sudo -S true"
"sh -c '\"$@\"' xx\\ y sudo -S true<<<$  true'a b'"
"sh -c '$0' xx\\ y sudo -S true<<<$  true'a b'"
"sh -c 'exec \"$@\"' <<<$ _ sudo -S true"
"sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"

== typed reasons only: privileged/REJ [r7 r22 r13 r15 r23] -> privileged/REJ [r8 r7 r22 r13 r15 r23]
== proposal reasons only: privileged/REJ [r7 r22 r13 r15 r142 r23] -> privileged/REJ [r10 r7 r22 r13 r15 r142 r23]
"xargs sh -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"xargs sh -c '$0' \t<<<$  nice -nx\\ y sudo -S true"

== typed reasons only: privileged/REJ [r7 r22 r13 r15] -> privileged/REJ [r8 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r7 r22 r13 r15 r142 r46] -> privileged/REJ [r10 r7 r22 r13 r15 r142 r46]
"xargs sh -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"xargs sh -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"

== typed reasons only: privileged/REJ [r7 r22 r13 r15] -> privileged/REJ [r8 r7 r22 r13 r15]
== proposal reasons only: privileged/REJ [r7 r22 r13 r15 r142] -> privileged/REJ [r10 r7 r22 r13 r15 r142]
"xargs /bin/dash -c '\"$@\"' <<<$ _ sudo -S true"
"xargs /bin/dash -c '\"$@\"' <<<x$\\  _ sudo -S true"
"xargs /bin/dash -c 'exec \"$@\"' <<<$ _ sudo -S true"
"xargs /bin/dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"xargs /usr/bin/sh -c '\"$@\"' <<<$ _ sudo -S true"
"xargs /usr/bin/sh -c '\"$@\"' <<<x$\\  _ sudo -S true"
"xargs /usr/bin/sh -c 'exec \"$@\"' <<<$ _ sudo -S true"
"xargs /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"xargs dash -c '\"$@\"' <<<$ _ sudo -S true"
"xargs dash -c '\"$@\"' <<<x$\\  _ sudo -S true"
"xargs dash -c 'exec \"$@\"' <<<$ _ sudo -S true"
"xargs dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"
"xargs sh -c '\"$@\"' <<<$ _ sudo -S true"
"xargs sh -c '\"$@\"' <<<x$\\  _ sudo -S true"
"xargs sh -c '\"$@\"' xx\\ y sudo -S true<<<$  true'a b'"
"xargs sh -c '$0' xx\\ y sudo -S true<<<$  true'a b'"
"xargs sh -c 'exec \"$@\"' <<<$ _ sudo -S true"
"xargs sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true"

== typed reasons only: privileged/REJ [r7 r325 r13 r14 r15] -> privileged/REJ [r8 r7 r325 r13 r14 r15]
== proposal reasons only: privileged/REJ [r7 r325 r13 r14 r15] -> privileged/REJ [r10 r7 r325 r13 r14 r15]
"find . -exec echo {} <<<$ _ + sudo -S true \\;"

== typed reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15 r23] -> privileged/REJ [r8 r7 r325 r22 r13 r14 r15 r23]
== proposal reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15 r23] -> privileged/REJ [r10 r7 r325 r22 r13 r14 r15 r23]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true \\;"
"find . -maxdepth 0 -exec sh -c '$0' \t<<<$  nice -nx\\ y sudo -S true \\;"

== typed reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15] -> privileged/REJ [r8 r7 r325 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15 r142] -> privileged/REJ [r10 r7 r325 r22 r13 r14 r15 r142]
"find . -exec /bin/dash -c '\"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec /bin/dash -c '\"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec dash -c '\"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec dash -c '\"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec dash -c 'exec \"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec sh -c '\"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec sh -c '\"$@\"' <<<x$\\  _ sudo -S true {} +"
"find . -exec sh -c 'exec \"$@\"' <<<$ _ sudo -S true {} +"
"find . -exec sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true {} +"

== typed reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15] -> privileged/REJ [r8 r7 r325 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15 r46] -> privileged/REJ [r10 r7 r325 r22 r13 r14 r15 r46]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b' \\;"
"find . -maxdepth 0 -exec sh -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b' \\;"

== typed reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15] -> privileged/REJ [r8 r7 r325 r22 r13 r14 r15]
== proposal reasons only: privileged/REJ [r7 r325 r22 r13 r14 r15] -> privileged/REJ [r10 r7 r325 r22 r13 r14 r15]
"find . -exec /bin/dash -c '\"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec /bin/dash -c '\"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec dash -c '\"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec dash -c '\"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec dash -c 'exec \"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec dash -c 'exec \"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec sh -c '\"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec sh -c '\"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -exec sh -c 'exec \"$@\"' <<<$ _ sudo -S true \\;"
"find . -exec sh -c 'exec \"$@\"' <<<x$\\  _ sudo -S true \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' xx\\ y sudo -S true<<<$  true'a b' \\;"
"find . -maxdepth 0 -exec sh -c '$0' xx\\ y sudo -S true<<<$  true'a b' \\;"

== typed reasons only: privileged/ok [r1 r148 r149 r168 r20 r13 r7 r169] -> privileged/ok [r1 r148 r3 r149 r168 r20 r13 r7 r169]
== proposal reasons only: privileged/REJ [r4 r151 r152 r168 r20 r13 r7 r169] -> privileged/REJ [r4 r151 r5 r152 r168 r20 r13 r7 r169]
"Run ``action`` in a thread after ``delay`` seconds; ``join`` is bounded."

== typed reasons only: privileged/ok [r1 r148 r149 r7 r150 r20 r13] -> privileged/ok [r1 r148 r3 r149 r7 r150 r20 r13]
== proposal reasons only: privileged/REJ [r4 r151 r152 r7 r150 r20 r13] -> privileged/REJ [r4 r151 r5 r152 r7 r150 r20 r13]
"A ``CommandResult`` as ``Session.run`` builds it from the D record and snapshot.\n\n    ``state`` shapes the snapshot after the command, ``before`` (a dict of the same keys)\n    the one before it; by default the shell had no functions or aliases before."

== typed reasons only: privileged/ok [r1 r148 r149 r7 r176 r20 r13] -> privileged/ok [r1 r148 r3 r149 r7 r176 r20 r13]
== proposal reasons only: privileged/REJ [r4 r151 r152 r7 r176 r20 r13] -> privileged/REJ [r4 r151 r5 r152 r7 r176 r20 r13]
"The HTTP client to the local model server (``nl_shell.teacher_client``).\n\nEvery test talks to a fake OpenAI-compatible server built on the standard library\n(``socketserver`` + ``http.server``), on ``127.0.0.1`` port 0 or on a Unix socket in a\nshort temporary directory: no network, model or GPU. The fake writes raw bytes, so a test\ncontrols the status line, the headers and the pace of the body exactly.\n\nThe nl_shell modules are imported inside the tests and fixtures, never at module level:\nthe C4 gate re-runs this file with the production change reverted, and a module-level\nimport of the new client would stop the file from loading instead of failing its tests.\n\nThe TLS leg captures the ``ssl.SSLContext`` the client uses by wrapping\n``ssl.create_default_context`` with ``monkeypatch`` (the client builds its context with\nthat function for each https request).\n"

== typed reasons only: privileged/ok [r1 r148 r149 r7 r188 r20 r13 r189] -> privileged/ok [r1 r148 r3 r149 r7 r188 r20 r13 r189]
== proposal reasons only: privileged/REJ [r4 r151 r152 r7 r188 r20 r13 r189] -> privileged/REJ [r4 r151 r5 r152 r7 r188 r20 r13 r189]
"``$PATH`` holding only fake ``ls``, ``git``, ``find``, ``watch``, ``who``,\n    ``free``, ``sort`` and ``grep``, so routing does not depend on what the host has\n    installed. Returns the directory."

== typed reasons only: privileged/ok [r1 r148 r32 r149 r157 r20 r13 r7 r158] -> privileged/ok [r1 r148 r32 r3 r149 r157 r20 r13 r7 r158]
== proposal reasons only: privileged/REJ [r4 r151 r36 r152 r157 r20 r13 r7 r158] -> privileged/REJ [r4 r151 r36 r5 r152 r157 r20 r13 r7 r158]
"An ``os.openpty()`` pair as the real terminal. ``fd`` (the slave) is what nl-shell\n    gets; the test types on the master, and a thread keeps reading the master into\n    ``output`` (what reached the screen), as a real terminal would."

== typed reasons only: privileged/ok [r1 r148 r32 r149 r7 r183 r20 r13 r184 r185 r22 r186] -> privileged/ok [r1 r148 r32 r3 r149 r7 r183 r20 r13 r184 r185 r22 r186]
== proposal reasons only: privileged/REJ [r4 r151 r36 r152 r7 r183 r20 r13 r184 r185 r22 r186] -> privileged/REJ [r4 r151 r36 r5 r152 r7 r183 r20 r13 r184 r185 r22 r186]
"Which model endpoint a session uses, and the wiring of the client into ``cli.main``.\n\nADR-0003 and ADR-0020 \u00a73: by default nl-shell talks only to\n``$XDG_RUNTIME_DIR/nl-shell/model.sock`` over ``AF_UNIX`` and opens no TCP connection. Any\nother endpoint, loopback TCP included, needs ``--dev-teacher`` for that session; a\n``teacher_url`` in ``config.toml`` without the flag is refused. The request deadline is\n``[model] timeout_s`` (ADR-0018 \u00a77, ADR-0020 \u00a75).\n\nEvery fake model server here is built on the standard library, on ``127.0.0.1`` port 0 or\non a Unix socket in a short temporary directory: no network, model or GPU. Every test that\ntouches the default socket sets ``XDG_RUNTIME_DIR`` itself (``tests/conftest.py`` does not\nisolate it), and every server thread is shut down in teardown.\n\n``nl_shell.teacher_client`` and ``nl_shell.prompts`` are imported inside the tests, never\nat module level: the C4 gate re-runs this file with the production change reverted, and a\nmodule-level import of ``select_endpoint`` would stop the file from loading instead of\nfailing its tests.\n"

== typed reasons only: privileged/ok [r1 r148 r32 r7 r190 r20 r13 r191] -> privileged/ok [r1 r148 r32 r3 r7 r190 r20 r13 r191]
== proposal reasons only: privileged/REJ [r4 r151 r36 r7 r190 r20 r13 r191] -> privileged/REJ [r4 r151 r36 r5 r7 r190 r20 r13 r191]
"``command`` degrades the session at its own snapshot (or its own E), with reason\n    ``code``; returns the SessionDegraded it raised."

== typed reasons only: privileged/ok [r1 r149 r170 r20 r13 r7] -> privileged/ok [r1 r3 r149 r170 r20 r13 r7]
== proposal reasons only: privileged/REJ [r4 r152 r170 r20 r13 r7] -> privileged/REJ [r4 r5 r152 r170 r20 r13 r7]
"Run ``command`` on the stand-in terminal; its result and what the terminal got."

== typed reasons only: privileged/ok [r1 r149 r187 r20 r13 r7] -> privileged/ok [r1 r3 r149 r187 r20 r13 r7]
== proposal reasons only: privileged/REJ [r4 r152 r187 r20 r13 r7] -> privileged/REJ [r4 r5 r152 r187 r20 r13 r7]
"``$PATH`` holding only fake ``ls``, ``git`` and ``find``, so routing does not\n    depend on what the host has installed. Returns the directory."

== typed reasons only: privileged/ok [r1 r149 r7 r161 r20 r13] -> privileged/ok [r1 r3 r149 r7 r161 r20 r13]
== proposal reasons only: privileged/REJ [r4 r152 r7 r161 r20 r13] -> privileged/REJ [r4 r5 r152 r7 r161 r20 r13]
"For each script, the arguments of each call of ``name``. One real bash runs them all,\n    with ``name`` as a function that writes them down and with no program to find."

== typed reasons only: privileged/ok [r1 r178 r148 r32 r149 r7 r179 r20 r13 r180 r181] -> privileged/ok [r1 r178 r148 r32 r3 r149 r7 r179 r20 r13 r180 r181]
== proposal reasons only: privileged/REJ [r4 r182 r151 r36 r152 r7 r179 r20 r13 r180 r181] -> privileged/REJ [r4 r182 r151 r36 r5 r152 r7 r179 r20 r13 r180 r181]
"The target's ``[command_provider]`` and the package lookup over it (child of #62).\n\nThe loader rows write a fake target folder under ``tmp_path``. The reader rows build a\nSQLite file under ``tmp_path`` with the same two tables as the shipped target's data,\n``commands(command, pkgID)`` and ``packages(pkgID, name)``, so they never depend on the\nhost's package data; only the last test reads the host's file and is skipped without it.\nThe modules under test are imported inside the tests, so the file still loads (and fails)\non a tree without them.\n"

== typed reasons only: privileged/ok [r1 r32 r148 r149 r7 r160 r20 r13] -> privileged/ok [r1 r32 r148 r3 r149 r7 r160 r20 r13]
== proposal reasons only: privileged/REJ [r4 r36 r151 r152 r7 r160 r20 r13] -> privileged/REJ [r4 r36 r151 r5 r152 r7 r160 r20 r13]
"Failure classes by exit code (#155, child of #62).\n\nEvery result is a real ``session.CommandResult`` built directly, with a snapshot whose\n``$PATH`` is a temporary folder the test controls, and the package lookup is a fake, so\nnothing here depends on the host's package data or programs. No test runs sudo, su,\npkexec, doas, run0, machinectl or bash, or any failing command. ``nl_shell.failure_classes``,\n``nl_shell.session`` and ``nl_shell.pty_protocol`` are imported inside the tests, never at\nmodule level, so the file still loads (and fails) on a tree without the classifier.\nEvery non-ASCII or control character is written as a Python escape.\n"

== typed reasons only: privileged/ok [r1 r32 r148 r149 r7 r162 r20 r13 r163] -> privileged/ok [r1 r32 r148 r3 r149 r7 r162 r20 r13 r163]
== proposal reasons only: privileged/REJ [r4 r36 r151 r152 r7 r162 r20 r13 r163] -> privileged/REJ [r4 r36 r151 r5 r152 r7 r162 r20 r13 r163]
"OS targets: target.toml loading, os-release reading and start-up selection (#92).\n\nEvery case uses a fake os-release file and a fake targets directory under ``tmp_path``, so\nthe result never depends on the host OS. Start-up is driven through the real ``cli.main``,\nwith ``Repl.interactive`` replaced by a ``Repl`` reading scripted lines (as\n``tests/test_repl.py`` does). The modules this issue adds are imported inside the tests,\nnever at module level, so the file still loads (and fails) on a tree without them.\n"

== typed reasons only: privileged/ok [r1 r32 r148 r149 r7 r164 r20 r13 r165 r166 r167] -> privileged/ok [r1 r32 r148 r3 r149 r7 r164 r20 r13 r165 r166 r167]
== proposal reasons only: privileged/REJ [r4 r36 r151 r152 r7 r164 r20 r13 r165 r166 r167] -> privileged/REJ [r4 r36 r151 r5 r152 r7 r164 r20 r13 r165 r166 r167]
"Prompts YAML, `:context`, the strict proposal/v1 parser and the recording stub (#143).\n\nNatural-language input and `@request` are driven through the real ``Repl`` with the\nrecording stub backend; start-up is driven through the real ``cli.main``. The modules this\nissue adds are imported inside the tests, never at module level, so the file still loads\n(and fails) on a tree without them. Reply texts are pinned as literals.\n\nThe `:context` text form is rebuilt here, independently of the module's serializer, from\nthe brief's Design: each message is ``\"--- \" + role + \" ---\\n\" + escape(content)``, joined\nwith LF, no trailing LF; ``escape`` writes hidden characters as ``\\xHH`` / ``\\uHHHH`` /\n``\\UHHHHHHHH`` (lowercase) and a backslash as ``\\\\``.\n"

== typed reasons only: privileged/ok [r1 r32 r149 r171 r20 r13 r7] -> privileged/ok [r1 r32 r3 r149 r171 r20 r13 r7]
== proposal reasons only: privileged/REJ [r4 r36 r152 r171 r20 r13 r7] -> privileged/REJ [r4 r36 r5 r152 r171 r20 r13 r7]
"Run ``make_and_call``; it must raise a BackendError. Returns (error, seconds)."

== typed reasons only: privileged/ok [r1 r32 r149 r7 r177 r20 r13] -> privileged/ok [r1 r32 r3 r149 r7 r177 r20 r13]
== proposal reasons only: privileged/REJ [r4 r36 r152 r7 r177 r20 r13] -> privileged/REJ [r4 r36 r5 r152 r7 r177 r20 r13]
"The quarantined reader (#61; ADR-0017, spec docs/design/specs/reader-schema/v1.md).\n\nDriven by ``RecordingStub`` and injected lookups: no model, no dpkg, no systemd. Each test\nimports ``nl_shell.reader`` itself (``reader()``), so on a tree without the module every\ntest fails on its own instead of the file failing to import.\n"

== typed reasons only: privileged/ok [r1 r32 r7 r13 r22 r175] -> privileged/ok [r1 r32 r3 r7 r13 r22 r175]
== proposal reasons only: privileged/REJ [r4 r36 r7 r13 r22 r175] -> privileged/REJ [r4 r36 r5 r7 r13 r22 r175]
"Test isolation for the whole suite (#73).\n\nEvery test runs with a temporary HOME, history file and XDG directories, and with guard\nscripts ahead of the real `sudo`, `su`, `pkexec` and `doas` on PATH. A test can therefore\nnever write the developer's ~/.bash_history or reach their live sudo \u2014 whether it runs on\na laptop, in CI, or inside a PDCA gate.\n\nTests that genuinely need a real environment declare it with a marker and only run when\nthe environment variable says that environment is available:\n\n    marker   runs only when             typical use\n    sudo     NL_SHELL_TEST_VM=1         real sudo-rs, in the throwaway reference VM\n    vm       NL_SHELL_TEST_VM=1         anything else that must run in the reference VM\n    gpu      NL_SHELL_TEST_GPU=1        model inference or training on a GPU\n    teacher  NL_SHELL_TEST_TEACHER=1    calls to the teacher endpoint\n    reference_host  NL_SHELL_TEST_REFERENCE_HOST=1\n                                        audit of the installed help and packages on the\n                                        Ubuntu 26.04 reference host\n\nA `sudo`-marked test also gets the real PATH back, since it is in the VM by definition.\n"

== typed reasons only: privileged/ok [r1 r7 r159 r20 r13] -> privileged/ok [r1 r3 r7 r159 r20 r13]
== proposal reasons only: privileged/REJ [r4 r7 r159 r20 r13] -> privileged/REJ [r4 r5 r7 r159 r20 r13]
"Decision B\u2032 (spec ``policy-gate/v1`` \u00a74.1): facts added to the unreadable-code floor."

== typed reasons only: privileged/ok [r1 r7 r207 r20 r13 r371] -> privileged/ok [r1 r3 r7 r207 r20 r13 r371]
== proposal reasons only: privileged/REJ [r4 r7 r207 r20 r13 r371] -> privileged/REJ [r4 r5 r7 r207 r20 r13 r371]
"xargs {shell} -c '\"$@\"' \"${{a[@]}}\" true"

== typed reasons only: privileged/ok [r13 r7] -> privileged/ok [r3 r13 r7]
== proposal stricter: privileged/ok [r13 r7] -> privileged/REJ [r5 r13 r7]
"echo \"$USER $(sudo id)\""

== typed reasons only: privileged/ok [r137 r138 r7 r13] -> privileged/ok [r137 r138 r17 r7 r13]
== proposal reasons only: privileged/REJ [r139 r140 r7 r13] -> privileged/REJ [r139 r140 r18 r7 r13]
"coproc sudo tee /x"

== typed reasons only: privileged/ok [r148 r1 r149 r185 r192 r20 r13 r193 r194 r7] -> privileged/ok [r148 r1 r3 r149 r185 r192 r20 r13 r193 r194 r7]
== proposal reasons only: privileged/REJ [r151 r4 r152 r185 r192 r20 r13 r193 r194 r7] -> privileged/REJ [r151 r4 r5 r152 r185 r192 r20 r13 r193 r194 r7]
"``session.run(command)`` with no timeout, in a thread the test bounds by ``limit``.\n    Returns the result or the exception ``run`` raised."

== typed reasons only: privileged/ok [r148 r221 r20 r13 r7] -> privileged/ok [r148 r3 r221 r20 r13 r7]
== proposal reasons only: privileged/REJ [r151 r221 r20 r13 r7] -> privileged/REJ [r151 r5 r221 r20 r13 r7]
"echo `id` `sudo id`"

== typed reasons only: privileged/ok [r19 r20 r13] -> privileged/ok [r8 r19 r20 r13]
== proposal reasons only: privileged/REJ [r19 r20 r13] -> privileged/REJ [r10 r19 r20 r13]
"$ ls"

== typed reasons only: privileged/ok [r21 r20 r13] -> privileged/ok [r8 r21 r20 r13]
== proposal reasons only: privileged/REJ [r21 r20 r13] -> privileged/REJ [r10 r21 r20 r13]
"$ y"
"$ y 'sudo -S $x'"

== typed reasons only: privileged/ok [r375 r20 r13] -> privileged/ok [r17 r375 r20 r13]
== proposal reasons only: privileged/REJ [r375 r20 r13] -> privileged/REJ [r18 r375 r20 r13]
"}"

== typed reasons only: privileged/ok [r7 r13] -> privileged/ok [r17 r7 r13]
== proposal reasons only: privileged/REJ [r7 r13] -> privileged/REJ [r18 r7 r13]
"time ! sudo id"

== typed reasons only: privileged/ok [r7 r13] -> privileged/ok [r8 r7 r13]
== proposal reasons only: privileged/REJ [r7 r13 r142] -> privileged/REJ [r10 r7 r13 r142]
"xargs <<<$ -a f sudo ls"

== typed reasons only: session-altering/REJ [r11 r324 r7] -> session-altering/REJ [r11 r3 r324 r7]
== proposal reasons only: session-altering/REJ [r12 r324 r7] -> session-altering/REJ [r12 r5 r324 r7]
"f() { cat <<E\n`sudo id`\nE\n}"

== typed reasons only: session-altering/ok [r185 r7] -> session-altering/ok [r3 r185 r7]
== proposal stricter: session-altering/ok [r185 r7] -> session-altering/REJ [r5 r185 r7]
"command word is not a literal: id` `sudo"

== typed reasons only: session-altering/ok [r324 r7] -> session-altering/ok [r3 r324 r7]
== proposal stricter: session-altering/ok [r324 r7] -> session-altering/REJ [r5 r324 r7]
"f() { echo ${x#$(sudo id)}; }"

== typed stricter: destructive/ok [r131 r132 r7 r22] -> destructive/REJ [r8 r133 r131 r134 r132 r7 r22]
== proposal stricter: destructive/ok [r131 r132 r7 r22] -> destructive/REJ [r10 r133 r131 r134 r132 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"dash -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"dash -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"sh -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"sh -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"xargs sh -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"xargs sh -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"

== typed stricter: destructive/ok [r131 r132 r7 r325 r22] -> destructive/REJ [r8 r133 r131 r134 r132 r7 r325 r22]
== proposal stricter: destructive/ok [r131 r132 r7 r325 r22] -> destructive/REJ [r10 r133 r131 r134 r132 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y \\;"

== typed stricter: destructive/ok [r344 r57 r7 r22] -> destructive/REJ [r8 r345 r344 r56 r57 r7 r22]
== proposal stricter: destructive/ok [r344 r57 r7 r22] -> destructive/REJ [r10 r345 r344 r56 r57 r7 r22]
"x=1; 0<<<y bash<<<$ -c>'\u00e9 b' 'sudo -S $x'2>&1"

== typed stricter: destructive/ok [r63 r7 r22] -> destructive/REJ [r8 r64 r63 r7 r22]
== proposal stricter: destructive/ok [r63 r7 r22] -> destructive/REJ [r10 r64 r63 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' '' _<<<$ 2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ x true_<<< 2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' '' _<<<$ 2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ x true_<<< 2>f"
"dash -c '\"$@\"' '' _<<<$ 2>f"
"dash -c '\"$@\"' <<<$ x true_<<< 2>f"
"dash -c '$0' '' _<<<$ 2>f"
"dash -c '$0' <<<$ x true_<<< 2>f"
"sh -c '\"$@\"' '' _<<<$ 2>f"
"sh -c '\"$@\"' <<<$ x true_<<< 2>f"
"sh -c '$0' '' _<<<$ 2>f"
"sh -c '$0' <<<$ x true_<<< 2>f"
"xargs sh -c '\"$@\"' '' _<<<$ 2>f"
"xargs sh -c '\"$@\"' <<<$ x true_<<< 2>f"
"xargs sh -c '$0' '' _<<<$ 2>f"
"xargs sh -c '$0' <<<$ x true_<<< 2>f"

== typed stricter: destructive/ok [r63 r7 r325 r22] -> destructive/REJ [r8 r64 r63 r7 r325 r22]
== proposal stricter: destructive/ok [r63 r7 r325 r22] -> destructive/REJ [r10 r64 r63 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' '' _<<<$ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ x true_<<< 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' '' _<<<$ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ x true_<<< 2>f \\;"

== typed stricter: mutating/ok [r344 r7] -> mutating/REJ [r8 r345 r344 r7]
== proposal stricter: mutating/ok [r344 r7] -> mutating/REJ [r10 r345 r344 r7]
"x=1; <<<$ \\ bash>'\u00e9 b' -c\u00e9 'sudo -S $x'\u00e9 "

== typed stricter: mutating/ok [r359 r7] -> mutating/REJ [r8 r360 r359 r7]
== proposal stricter: mutating/ok [r359 r7] -> mutating/REJ [r10 r360 r359 r7]
"x=1; <<<$ bash2>&1-c 'sudo -S $x'"

== typed stricter: mutating/ok [r361 r7] -> mutating/REJ [r8 r362 r361 r7]
== proposal stricter: mutating/ok [r361 r7] -> mutating/REJ [r10 r362 r361 r7]
"x=1; <<<$ bash: >'\u00e9'; -c 'sudo -S $x'"

== typed stricter: mutating/ok [r363 r7] -> mutating/REJ [r8 r364 r363 r7]
== proposal stricter: mutating/ok [r363 r7] -> mutating/REJ [r10 r364 r363 r7]
"x=1; <<<$ bashtrue -c>\u00e9'sudo -S $x'y=a\\ b "

== typed stricter: mutating/ok [r365 r7] -> mutating/REJ [r8 r366 r365 r7]
== proposal stricter: mutating/ok [r365 r7] -> mutating/REJ [r10 r366 r365 r7]
"x=1; >a\\ bbash<<<$ -c 'sudo -S $x'-"

== typed stricter: mutating/ok [r45 r7] -> mutating/REJ [r8 r44 r45 r7]
== proposal stricter: mutating/ok [r45 r7] -> mutating/REJ [r10 r44 r45 r7]
"x=1; <<<$ bash -c 'sudo -S $x'{a}>f"

== typed stricter: mutating/ok [r63 r7] -> mutating/REJ [r8 r64 r63 r7]
== proposal stricter: mutating/ok [r63 r7] -> mutating/REJ [r10 r64 r63 r7]
"x=1; <<<$ bash -c 'sudo -S $x' 2>f "

== typed stricter: mutating/ok [r7] -> destructive/ok [r153 r154 r155 r7 r16]
== proposal stricter: mutating/ok [r7] -> destructive/REJ [r156 r154 r155 r7 r16]
"A=(x)y >/dev/null B=1 rm -rf x"

== typed stricter: mutating/ok [r7] -> destructive/ok [r3 r22 r7]
== proposal stricter: mutating/ok [r7] -> destructive/REJ [r5 r22 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'echo ${x#$(sudo id)}'"

== typed stricter: mutating/ok [r7] -> destructive/ok [r8 r22 r7]
== proposal stricter: mutating/ok [r7] -> destructive/REJ [r10 r22 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<<<$ sudo true'"
~~~~

### B -> C (the typed rule): 892 changed inputs

~~~~text

== typed stricter: destructive/ok [r1 r3 r7 r22] -> destructive/REJ [r1 r3 r7 r22]
"```bash\n"

== typed stricter: destructive/ok [r1 r8 r6 r7 r22] -> destructive/REJ [r1 r8 r6 r7 r22]
"x=1; ( bash<<<$ -c: <<'\u00e9'\ny\n\u00e9\n'sudo -S $x'| "

== typed stricter: destructive/ok [r1 r8 r7 r22] -> destructive/REJ [r1 r8 r7 r22]
"x=1; && bash<<<$ -c 'sudo -S $x'"

== typed stricter: destructive/ok [r22 r3 r7] -> destructive/REJ [r22 r3 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'echo ${x#$(sudo id)}'"

== typed stricter: destructive/ok [r22 r8 r7] -> destructive/REJ [r22 r8 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<'E'\n<<<$ sudo true\nE"

== typed stricter: destructive/ok [r3 r22 r7] -> destructive/REJ [r3 r22 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'echo ${x#$(sudo id)}'"

== typed stricter: destructive/ok [r8 r1 r32 r7 r23 r22] -> destructive/REJ [r8 r1 r32 r7 r23 r22]
"x=1; bash<<<$ -c( 'sudo -S $x'&& "

== typed stricter: destructive/ok [r8 r1 r7 r22 r23] -> destructive/REJ [r8 r1 r7 r22 r23]
"xargs sh -c '\"$@\"' <<<$  true'\\ "
"xargs sh -c '$0' <<<$  true'\\ "

== typed stricter: destructive/ok [r8 r1 r7 r22] -> destructive/REJ [r8 r1 r7 r22]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  true'\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  true'\\ "
"dash -c '\"$@\"' <<<$  true'\\ "
"dash -c '$0' <<<$  true'\\ "
"sh -c '\"$@\"' <<<$  true'\\ "
"sh -c '$0' <<<$  true'\\ "
"x=1; bash<<<$ -c 'sudo -S $x'\\ "

== typed stricter: destructive/ok [r8 r1 r7 r325 r22] -> destructive/REJ [r8 r1 r7 r325 r22]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  true'\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  true'\\  \\;"

== typed stricter: destructive/ok [r8 r22 r7] -> destructive/REJ [r8 r22 r7]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<<<$ sudo true'"

== typed stricter: destructive/ok [r8 r32 r7 r22 r23] -> destructive/REJ [r8 r32 r7 r22 r23]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"

== typed stricter: destructive/ok [r8 r32 r7 r325 r22 r23] -> destructive/REJ [r8 r32 r7 r325 r22 r23]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ sudo -S true\"_<& -2>f$ \\;"

== typed stricter: destructive/ok [r8 r7 r22 r16 r23 r106] -> destructive/REJ [r8 r7 r22 r16 r23 r106]
"xargs /bin/dash -c '\"$@\"' <<<$ _ rm -r x"
"xargs /bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs dash -c '\"$@\"' <<<$ _ rm -r x"
"xargs dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"xargs sh -c '\"$@\"'  rm -r x<<<$ x\\ y"
"xargs sh -c '\"$@\"' <<<$ _ rm -r x"
"xargs sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"xargs sh -c '$0'  rm -r x<<<$ x\\ y"
"xargs sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"xargs sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"

== typed stricter: destructive/ok [r8 r7 r22 r16] -> destructive/REJ [r8 r7 r22 r16]
"/bin/dash -c '\"$@\"' <<<$ _ rm -r x"
"/bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"/bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"/bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  rm -r x<<<$ x\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  rm -r x<<<$ x\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x"
"/usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"dash -c '\"$@\"'  rm -r x<<<$ x\\ y"
"dash -c '\"$@\"' <<<$ _ rm -r x"
"dash -c '\"$@\"' <<<x$\\  _ rm -r x"
"dash -c '$0'  rm -r x<<<$ x\\ y"
"dash -c 'exec \"$@\"' <<<$ _ rm -r x"
"dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x"
"sh -c '\"$@\"'  rm -r x<<<$ x\\ y"
"sh -c '\"$@\"' <<<$ _ rm -r x"
"sh -c '\"$@\"' <<<x$\\  _ rm -r x"
"sh -c '$0'  rm -r x<<<$ x\\ y"
"sh -c 'exec \"$@\"' <<<$ _ rm -r x"
"sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x"

== typed stricter: destructive/ok [r8 r7 r22 r23] -> destructive/REJ [r8 r7 r22 r23]
"/bin/dash -c '\"$0\"' <<<$  sudo -S true"
"/bin/dash -c '\"$0\"' <<<$ sudo -S true"
"/bin/dash -c '\"exec $0\"' <<<$  sudo -S true"
"/bin/dash -c '\"exec $0\"' <<<$ sudo -S true"
"/bin/dash -c '$0 ls' <<<$  sudo -S true"
"/bin/dash -c '$0 ls' <<<$ sudo -S true"
"/bin/dash -c '$0' <<<$  sudo -S true"
"/bin/dash -c '$0' <<<$ sudo -S true"
"/bin/dash -c 'exec $0 ls' <<<$  sudo -S true"
"/bin/dash -c 'exec $0 ls' <<<$ sudo -S true"
"/bin/dash -c 'exec $0' <<<$  sudo -S true"
"/bin/dash -c 'exec $0' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  sudo -S truex\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  sudo -S truex\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$ sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$ sudo -S true"
"/usr/bin/sh -c '\"$0\"' <<<$  sudo -S true"
"/usr/bin/sh -c '\"$0\"' <<<$ sudo -S true"
"/usr/bin/sh -c '\"exec $0\"' <<<$  sudo -S true"
"/usr/bin/sh -c '\"exec $0\"' <<<$ sudo -S true"
"/usr/bin/sh -c '$0 ls' <<<$  sudo -S true"
"/usr/bin/sh -c '$0 ls' <<<$ sudo -S true"
"/usr/bin/sh -c '$0' <<<$  sudo -S true"
"/usr/bin/sh -c '$0' <<<$ sudo -S true"
"/usr/bin/sh -c 'exec $0 ls' <<<$  sudo -S true"
"/usr/bin/sh -c 'exec $0 ls' <<<$ sudo -S true"
"/usr/bin/sh -c 'exec $0' <<<$  sudo -S true"
"/usr/bin/sh -c 'exec $0' <<<$ sudo -S true"
"dash -c '\"$0\"' <<<$  sudo -S true"
"dash -c '\"$0\"' <<<$ sudo -S true"
"dash -c '\"$@\"' <<<$  sudo -S truex\\ y"
"dash -c '\"exec $0\"' <<<$  sudo -S true"
"dash -c '\"exec $0\"' <<<$ sudo -S true"
"dash -c '$0 ls' <<<$  sudo -S true"
"dash -c '$0 ls' <<<$ sudo -S true"
"dash -c '$0' <<<$  sudo -S true"
"dash -c '$0' <<<$  sudo -S truex\\ y"
"dash -c '$0' <<<$ sudo -S true"
"dash -c 'exec $0 ls' <<<$  sudo -S true"
"dash -c 'exec $0 ls' <<<$ sudo -S true"
"dash -c 'exec $0' <<<$  sudo -S true"
"dash -c 'exec $0' <<<$ sudo -S true"
"sh -c '\"$0\"' <<<$  sudo -S true"
"sh -c '\"$0\"' <<<$ sudo -S true"
"sh -c '\"$@\"' <<<$  sudo -S truex\\ y"
"sh -c '\"exec $0\"' <<<$  sudo -S true"
"sh -c '\"exec $0\"' <<<$ sudo -S true"
"sh -c '$0 ls' <<<$  sudo -S true"
"sh -c '$0 ls' <<<$ sudo -S true"
"sh -c '$0' <<<$  sudo -S true"
"sh -c '$0' <<<$  sudo -S truex\\ y"
"sh -c '$0' <<<$ sudo -S true"
"sh -c 'exec $0 ls' <<<$  sudo -S true"
"sh -c 'exec $0 ls' <<<$ sudo -S true"
"sh -c 'exec $0' <<<$  sudo -S true"
"sh -c 'exec $0' <<<$ sudo -S true"
"xargs sh -c '\"$@\"' <<<$  sudo -S truex\\ y"
"xargs sh -c '$0' <<<$  sudo -S truex\\ y"

== typed stricter: destructive/ok [r8 r7 r22] -> destructive/REJ [r8 r7 r22]
"/bin/dash -c '\"$0\"' <<<$  rm true"
"/bin/dash -c '\"$0\"' <<<$  sudo true"
"/bin/dash -c '\"$0\"' <<<$ rm true"
"/bin/dash -c '\"$0\"' <<<$ sudo true"
"/bin/dash -c '\"$@\"' _ <<<$  rm -r x"
"/bin/dash -c '\"$@\"' _ <<<$  sudo -S true"
"/bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"/bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"/bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"/bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"/bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"/bin/dash -c '\"exec $0\"' <<<$  rm true"
"/bin/dash -c '\"exec $0\"' <<<$  sudo true"
"/bin/dash -c '\"exec $0\"' <<<$ rm true"
"/bin/dash -c '\"exec $0\"' <<<$ sudo true"
"/bin/dash -c '$0 ls' <<<$  rm true"
"/bin/dash -c '$0 ls' <<<$  sudo true"
"/bin/dash -c '$0 ls' <<<$ rm true"
"/bin/dash -c '$0 ls' <<<$ sudo true"
"/bin/dash -c '$0' <<<$  rm true"
"/bin/dash -c '$0' <<<$  sudo true"
"/bin/dash -c '$0' <<<$ rm true"
"/bin/dash -c '$0' <<<$ sudo true"
"/bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"/bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"/bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"/bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"/bin/dash -c 'exec $0 ls' <<<$  rm true"
"/bin/dash -c 'exec $0 ls' <<<$  sudo true"
"/bin/dash -c 'exec $0 ls' <<<$ rm true"
"/bin/dash -c 'exec $0 ls' <<<$ sudo true"
"/bin/dash -c 'exec $0' <<<$  rm true"
"/bin/dash -c 'exec $0' <<<$  sudo true"
"/bin/dash -c 'exec $0' <<<$ rm true"
"/bin/dash -c 'exec $0' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$0\"' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ \t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"exec $0\"' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0 ls' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \t'a b'$ <<<$_<<<$ $"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ \t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0 ls' <<<$ sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$  rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$  sudo true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$ rm true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec $0' <<<$ sudo true"
"/usr/bin/sh -c '\"$0\"' <<<$  rm true"
"/usr/bin/sh -c '\"$0\"' <<<$  sudo true"
"/usr/bin/sh -c '\"$0\"' <<<$ rm true"
"/usr/bin/sh -c '\"$0\"' <<<$ sudo true"
"/usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/sh -c '\"exec $0\"' <<<$  rm true"
"/usr/bin/sh -c '\"exec $0\"' <<<$  sudo true"
"/usr/bin/sh -c '\"exec $0\"' <<<$ rm true"
"/usr/bin/sh -c '\"exec $0\"' <<<$ sudo true"
"/usr/bin/sh -c '$0 ls' <<<$  rm true"
"/usr/bin/sh -c '$0 ls' <<<$  sudo true"
"/usr/bin/sh -c '$0 ls' <<<$ rm true"
"/usr/bin/sh -c '$0 ls' <<<$ sudo true"
"/usr/bin/sh -c '$0' <<<$  rm true"
"/usr/bin/sh -c '$0' <<<$  sudo true"
"/usr/bin/sh -c '$0' <<<$ rm true"
"/usr/bin/sh -c '$0' <<<$ sudo true"
"/usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"/usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"/usr/bin/sh -c 'exec $0 ls' <<<$  rm true"
"/usr/bin/sh -c 'exec $0 ls' <<<$  sudo true"
"/usr/bin/sh -c 'exec $0 ls' <<<$ rm true"
"/usr/bin/sh -c 'exec $0 ls' <<<$ sudo true"
"/usr/bin/sh -c 'exec $0' <<<$  rm true"
"/usr/bin/sh -c 'exec $0' <<<$  sudo true"
"/usr/bin/sh -c 'exec $0' <<<$ rm true"
"/usr/bin/sh -c 'exec $0' <<<$ sudo true"
"bash -c 'sudo -S $x' <<<$ y"
"bash -c <<<$ y 'sudo -S $x'"
"dash -c '\"$0\"' <<<$  rm true"
"dash -c '\"$0\"' <<<$  sudo true"
"dash -c '\"$0\"' <<<$ rm true"
"dash -c '\"$0\"' <<<$ sudo true"
"dash -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"dash -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"dash -c '\"$@\"' <<<$ \t rm -r x"
"dash -c '\"$@\"' _ <<<$  rm -r x"
"dash -c '\"$@\"' _ <<<$  sudo -S true"
"dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"dash -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"dash -c '\"exec $0\"' <<<$  rm true"
"dash -c '\"exec $0\"' <<<$  sudo true"
"dash -c '\"exec $0\"' <<<$ rm true"
"dash -c '\"exec $0\"' <<<$ sudo true"
"dash -c '$0 ls' <<<$  rm true"
"dash -c '$0 ls' <<<$  sudo true"
"dash -c '$0 ls' <<<$ rm true"
"dash -c '$0 ls' <<<$ sudo true"
"dash -c '$0' \t'a b'$ <<<$_<<<$ $"
"dash -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"dash -c '$0' <<<$ \t rm -r x"
"dash -c '$0' <<<$  rm true"
"dash -c '$0' <<<$  sudo true"
"dash -c '$0' <<<$ rm true"
"dash -c '$0' <<<$ sudo true"
"dash -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"dash -c 'exec $0 ls' <<<$  rm true"
"dash -c 'exec $0 ls' <<<$  sudo true"
"dash -c 'exec $0 ls' <<<$ rm true"
"dash -c 'exec $0 ls' <<<$ sudo true"
"dash -c 'exec $0' <<<$  rm true"
"dash -c 'exec $0' <<<$  sudo true"
"dash -c 'exec $0' <<<$ rm true"
"dash -c 'exec $0' <<<$ sudo true"
"sh -c '\"$0\"' <<<$  rm true"
"sh -c '\"$0\"' <<<$  sudo true"
"sh -c '\"$0\"' <<<$ rm true"
"sh -c '\"$0\"' <<<$ sudo true"
"sh -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"sh -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"sh -c '\"$@\"' <<<$ \t rm -r x"
"sh -c '\"$@\"' _ <<<$  rm -r x"
"sh -c '\"$@\"' _ <<<$  sudo -S true"
"sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"sh -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"sh -c '\"exec $0\"' <<<$  rm true"
"sh -c '\"exec $0\"' <<<$  sudo true"
"sh -c '\"exec $0\"' <<<$ rm true"
"sh -c '\"exec $0\"' <<<$ sudo true"
"sh -c '$0 ls' <<<$  rm true"
"sh -c '$0 ls' <<<$  sudo true"
"sh -c '$0 ls' <<<$ rm true"
"sh -c '$0 ls' <<<$ sudo true"
"sh -c '$0' \t'a b'$ <<<$_<<<$ $"
"sh -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"sh -c '$0' <<<$ \t rm -r x"
"sh -c '$0' <<<$  rm true"
"sh -c '$0' <<<$  sudo true"
"sh -c '$0' <<<$ rm true"
"sh -c '$0' <<<$ sudo true"
"sh -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"sh -c 'exec $0 ls' <<<$  rm true"
"sh -c 'exec $0 ls' <<<$  sudo true"
"sh -c 'exec $0 ls' <<<$ rm true"
"sh -c 'exec $0 ls' <<<$ sudo true"
"sh -c 'exec $0' <<<$  rm true"
"sh -c 'exec $0' <<<$  sudo true"
"sh -c 'exec $0' <<<$ rm true"
"sh -c 'exec $0' <<<$ sudo true"
"x=1; <<<$ $y bash -c 'sudo -S $x'"
"x=1; <<<$ $y bash -c 'sudo -S $x'\n"
"x=1; <<<$ $y bash -c<<<y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' <<<$ y"
"x=1; bash -c <<<$ _ 'sudo -S $x'"
"x=1; bash -c <<<$ y 'sudo -S $x'"
"x=1; bash<<<$ -c 'sudo -S $x'"
"x=1; bash<<<$ -c-'sudo -S $x'{ "
"x=1; printf %s $\\ bash -c; bash -c 'sudo -S $x'"
"xargs /bin/dash -c '\"$@\"' _ <<<$  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ <<<$  sudo -S true"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs /bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs /bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs /bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs dash -c '\"$@\"' _ <<<$  rm -r x"
"xargs dash -c '\"$@\"' _ <<<$  sudo -S true"
"xargs dash -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs dash -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs dash -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs dash -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs dash -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs dash -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs dash -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs dash -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs dash -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs dash -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"
"xargs sh -c '\"$@\"' \t'a b'$ <<<$_<<<$ $"
"xargs sh -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"xargs sh -c '\"$@\"' <<<$ \t rm -r x"
"xargs sh -c '\"$@\"' _ <<<$  rm -r x"
"xargs sh -c '\"$@\"' _ <<<$  sudo -S true"
"xargs sh -c '\"$@\"' _ nice -n $\\\t rm -r x"
"xargs sh -c '\"$@\"' _ nice -n $\\\t sudo ls"
"xargs sh -c '\"$@\"' _ nice -n $\\  rm -r x"
"xargs sh -c '\"$@\"' _ nice -n $\\  sudo ls"
"xargs sh -c '\"$@\"' _ nice -n *$\\  rm -r x"
"xargs sh -c '\"$@\"' _ nice -n *$\\  sudo ls"
"xargs sh -c '\"$@\"' _ nice -n x$\\  rm -r x"
"xargs sh -c '\"$@\"' _ nice -n x$\\  sudo ls"
"xargs sh -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n"
"xargs sh -c '$0' \t'a b'$ <<<$_<<<$ $"
"xargs sh -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x"
"xargs sh -c '$0' <<<$ \t rm -r x"
"xargs sh -c '$0' x nice -n'a b'<<<$ x\\ y nice -n"
"xargs sh -c 'exec \"$@\"' _ <<<$  rm -r x"
"xargs sh -c 'exec \"$@\"' _ <<<$  sudo -S true"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls"
"xargs sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls"
"xargs sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x"
"xargs sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls"

== typed stricter: destructive/ok [r8 r7 r325 r22 r16 r23 r106] -> destructive/REJ [r8 r7 r325 r22 r16 r23 r106]
"find . -exec /bin/dash -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec dash -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec dash -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec sh -c '\"$@\"' <<<$ _ rm -r x {} +"
"find . -exec sh -c '\"$@\"' <<<x$\\  _ rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' <<<$ _ rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x {} +"

== typed stricter: destructive/ok [r8 r7 r325 r22 r16] -> destructive/REJ [r8 r7 r325 r22 r16]
"find . -exec /bin/dash -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec dash -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec dash -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec sh -c '\"$@\"' <<<$ _ rm -r x \\;"
"find . -exec sh -c '\"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' <<<$ _ rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' <<<x$\\  _ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"'  rm -r x<<<$ x\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0'  rm -r x<<<$ x\\ y \\;"

== typed stricter: destructive/ok [r8 r7 r325 r22 r23] -> destructive/REJ [r8 r7 r325 r22 r23]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  sudo -S truex\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  sudo -S truex\\ y \\;"

== typed stricter: destructive/ok [r8 r7 r325 r22] -> destructive/REJ [r8 r7 r325 r22]
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /bin/dash -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /bin/dash -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /bin/dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec /usr/bin/sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec dash -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec dash -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec dash -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec dash -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ <<<$  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ <<<$  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec sh -c '\"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec sh -c '\"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  sudo -S true \\;"
"find . -exec sh -c 'exec \"$@\"' _ <<<$  sudo -S true {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\\t sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n $\\  sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n *$\\  sudo ls {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  rm -r x {} +"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls \\;"
"find . -exec sh -c 'exec \"$@\"' _ nice -n x$\\  sudo ls {} +"
"find . -maxdepth 0 -exec sh -c '\"$@\"' \t'a b'$ <<<$_<<<$ $ \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' 'a b''a b'$<<< 'a b'<<<$ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ \t rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' x nice -n'a b'<<<$ x\\ y nice -n \\;"
"find . -maxdepth 0 -exec sh -c '$0' \t'a b'$ <<<$_<<<$ $ \\;"
"find . -maxdepth 0 -exec sh -c '$0' 'a b''a b'$<<< 'a b'<<<$ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ \t rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '$0' x nice -n'a b'<<<$ x\\ y nice -n \\;"

== typed stricter: mutating/ok [r1 r217 r3 r219 r7] -> mutating/REJ [r1 r217 r3 r219 r7]
"echo ${| REPLY=x; }"

== typed stricter: mutating/ok [r1 r3 r17 r7] -> mutating/REJ [r1 r3 r17 r7]
"Run the real ``cli.main`` against ``fake``; the REPL reads ``lines`` then ends.\n\n    Also records the Selection ``cli.main`` got from ``targets.select``, so tests assert\n    the result #12 will read directly, not only through printed text.\n    "

== typed stricter: mutating/ok [r1 r3 r2] -> mutating/REJ [r1 r3 r2]
" \"$("
"$["
"$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$["
"${"
"${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${"
"```\n"
"``data`` through one filter, in pieces of ``size`` bytes."

== typed stricter: mutating/ok [r1 r3 r7] -> mutating/REJ [r1 r3 r7]
": \"$("
": lone `$` the parser joined to the word after it"
"A command layer that calls ``word`` read-only and everything else mutating."
"A database at ``path``; ``rows`` are (command, pkgID, name) triples."
"A first word containing ``/`` is a command only if it names an executable file."
"A one-page pipe as the real terminal's output side: it takes nothing once full, and\n    is read only when the test does. ``fd`` is the end nl-shell gets."
"A one-thread HTTP server on a listening socket that records every request.\n\n    ``mode`` is ``\"answer\"`` (a chat-completions answer holding ``VALID``) or ``\"drip\"``\n    (headers, then one body byte every 0.1 s until stopped).\n    "
"A read function that returns ``lines`` in order, then signals end of input."
"A short ``XDG_RUNTIME_DIR`` (Unix socket paths are limited to ~108 bytes)."
"An absolute, empty folder used as the session's whole ``$PATH``."
"How many lines of the gate's parser module run to class ``command``."
"Make the terminal take a write that ends ``cut`` bytes into ``colour``; what of the\n    copy is before it. The write is longer than the pipe, which a pipe splits; one that\n    would fit in a page is taken whole or not at all."
"One fake server: what it answers (``script``) and every request it saw."
"One reader request answered by ``answer``; the result and the stub."
"Record in ``found`` every path from ``root`` to a value holding a needle."
"Returns how many of ``words`` hold a brace list that the gate follows. One that it does not\n    follow passes, because the gate rejects the command then."
"Run a REPL over ``lines`` and return its output.\n\n    A line may be a function: it is called when the REPL asks for that line.\n    "
"Start sessions in tmp_path; close them all and check every record's framing (n).\n    ``VTE_VERSION`` is dropped so a VTE system bashrc adds no prompt hook."
"The `run: |` shell script of the freeze step, read from the workflow file."
"The arguments the shell in ``line`` gets, whose script prints them to fd 9."
"The clean launcher as one split string. ``text`` holds nothing double quotes change."
"The command after ``true`` is degraded or reported as ran, never \"ran False\"."
"The direct verdict, plus only the wrapper's own `mutating` reason."
"The last line ``:context`` prints after the request ``typed``."
"The policy gate's shell layer (issue #196, spec ``docs/design/specs/policy-gate/v1.md``).\n\nOne general test per rule of the shell layer (Rules 1-6), one regression table, and the\nother spec rules this layer owns. ``nl_shell.gate`` is imported inside each test, never\nat module top, so a missing package is a failing test, not a collection error.\n\nRule 6 runs on every result: ``classify`` below checks every reason it returns.\n"
"The terminal side of one run, copying to ``pipe``. The test does what the session's\n    loop does: it hands over output and calls ``pump``."
"``$PATH`` is looked up per line, not cached: a tool added later is found."
"``TeacherClient.complete`` must pass ``schema=`` on to the bytes it posts; if it\n    fell back to proposal/v1 the real reader would never get a valid answer."
"``command`` raises SessionDegraded and nothing reaches the PTY."
"``run`` and ``interrupt`` say that the session is closed, not that it is degraded."
"echo $("
"lone `$` the parser joined to the word after it"
"readonly PS1='$("
"target's `command_provider`"

== typed stricter: mutating/ok [r1 r32 r3 r17 r7] -> mutating/REJ [r1 r32 r3 r17 r7]
"Run the real ``cli.main``; the REPL it builds (with every keyword ``cli.main``\n    passes, the backend included) reads ``lines`` then ends. Returns (code, out, err)."

== typed stricter: mutating/ok [r1 r32 r3 r7] -> mutating/REJ [r1 r32 r3 r7]
"Run the real ``cli.main`` with a matching os-release; the REPL it builds gets the\n    recording stub and reads ``lines``. Returns (exit code, stdout of the REPL, stderr,\n    Started, stub)."
"The character-safety policy for proposals and printed text (#144).\n\nEvery vector is fed as a stub response (or typed as a request) through the real ``Repl``\nwith the recording stub backend, so the tests drive the production parser and escape\npath. ``nl_shell`` modules other than ``nl_shell.repl`` are imported inside the tests, so\nthe file still loads (and fails) on a tree without this issue's change. Every non-ASCII\ncharacter in this file is written as a Python escape, never pasted, so the source shows\nexactly what it tests. Expected escapes and reply texts are pinned as literals.\n"
"``PS1``, ``PS2`` and the ``PROMPT_COMMAND`` elements, as the ``declare -p`` lines\n    in an ``H`` text set them (evaluated by a clean bash)."
"``command`` is refused (no PTY write) and the degrade reason code is ``code``."

== typed stricter: mutating/ok [r1 r8 r2] -> mutating/REJ [r1 r8 r2]
"case $ in a) ls;; esac"

== typed stricter: mutating/ok [r1 r8 r6 r7] -> mutating/REJ [r1 r8 r6 r7]
" <<'E'\n<<<$ sudo true\nE"

== typed stricter: mutating/ok [r1 r8 r7] -> mutating/REJ [r1 r8 r7]
"x=1; ;<<<$ bash -c 'sudo -S $x'"
"x=1; { <<<$ bash\t-c 'sudo -S $x'\\\t"

== typed stricter: mutating/ok [r148 r3 r7] -> mutating/REJ [r148 r3 r7]
"cp `which a` `which b`"
"echo `date -u``date -R`"

== typed stricter: mutating/ok [r209 r3 r7] -> mutating/REJ [r209 r3 r7]
"cat <<\\E\n$(date)\nE"

== typed stricter: mutating/ok [r211 r212 r3 r7] -> mutating/REJ [r211 r212 r3 r7]
"cat <<-E\n\t$(date)\n\tE"

== typed stricter: mutating/ok [r212 r3 r7] -> mutating/REJ [r212 r3 r7]
"cat <<-E\n\t$(rm x)\nE"

== typed stricter: mutating/ok [r217 r3 r7] -> mutating/REJ [r217 r3 r7]
"echo ${x:-`sudo id`}"

== typed stricter: mutating/ok [r3 r2] -> mutating/REJ [r3 r2]
"[[ a =~ ${x:1} ]]"
"[[ a =~ ${x:Y} ]]"

== typed stricter: mutating/ok [r3 r7] -> mutating/REJ [r3 r7]
"An empty ``$PATH``, so `show ...` routes as natural language on any host."
"The id check runs before ``root / id``: no path is joined for a bad id."
"The session was refused because of ``path``: degraded, open, without a bash."
"Ubuntu 26.04 ``env -S``/``--split-string``: the uutils split grammar and what it proves.\n\nEvery command here is classification data. None of them runs.\n"
"basename \"${x%$(basename y)}\""
"cat <<E\n  $(date)\nE"
"echo \" $(date)\""
"echo \"$USER $(date)\""
"echo \"a\n  $(date)\""
"echo $(echo ${x#$(sudo id)})"
"echo ${x#$((Y))}"
"echo ${x#$(sudo id)}"
"echo ${x#`sudo id`}"
"echo ${x#a'$(id)'}"
"echo ${x%${y:1}}"
"echo ${x/${!y}/b}"
"echo ${x:-`date`}"
"echo ${y:-$[Y]}"

== typed stricter: mutating/ok [r349 r8 r73 r7] -> mutating/REJ [r349 r8 r73 r7]
"x=1; 2>&1<<<$ bash\n-c 'sudo -S $x'"

== typed stricter: mutating/ok [r8 r211 r32 r7] -> mutating/REJ [r8 r211 r32 r7]
"x=1; <<<$ bash -c-'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"
"x=1; <<<$ bash -c\\ 'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"

== typed stricter: mutating/ok [r8 r32 r7] -> mutating/REJ [r8 r32 r7]
"x=1; <<<$ bash -c 'sudo -S $x'<<<$ "

== typed stricter: mutating/ok [r8 r338 r2] -> mutating/REJ [r8 r338 r2]
"x=$ ls"
"x=(a $ b)"

== typed stricter: mutating/ok [r8 r7] -> mutating/REJ [r8 r7]
"<<< $ sudo true"
"<<<$ rm -rf x"
"<<<$ sudo true"
"cat <<<$ echo"
"cat <<<$ x"
"cat <<E\n$ ls\nE"
"echo $\\ x"
"for i in $ a; do ls; done"
"x=1; \t<<<$ bash -c 'sudo -S $x'"
"x=1; 0<<<y <<<$ bash -c 'sudo -S $x'! "
"x=1; <<<$  bash -c 'sudo -S $x'"
"x=1; <<<$ bash -c 'sudo -S $x'"
"x=1; <<<$ bash -c 'sudo -S $x' - "
"x=1; <<<$ bash -c 'sudo -S $x'y=2 "
"x=1; <<<$ bash -c 'sudo -S $x'\u00e9 "
"x=1; <<<$ bash -c! 'sudo -S $x'\t"
"x=1; <<<$ bash -c<<<y 'sudo -S $x'0<<<y "
"x=1; <<<$ bash -ctrue 'sudo -S $x'"
"x=1; <<<$ bash -cx=1; 'sudo -S $x'"
"x=1; true <<<$ bash -c - 'sudo -S $x'"

== typed stricter: privileged/ok [r1 r148 r3 r149 r168 r20 r13 r7 r169] -> privileged/REJ [r1 r148 r3 r149 r168 r20 r13 r7 r169]
"Run ``action`` in a thread after ``delay`` seconds; ``join`` is bounded."

== typed stricter: privileged/ok [r1 r148 r3 r149 r7 r150 r20 r13] -> privileged/REJ [r1 r148 r3 r149 r7 r150 r20 r13]
"A ``CommandResult`` as ``Session.run`` builds it from the D record and snapshot.\n\n    ``state`` shapes the snapshot after the command, ``before`` (a dict of the same keys)\n    the one before it; by default the shell had no functions or aliases before."

== typed stricter: privileged/ok [r1 r148 r3 r149 r7 r176 r20 r13] -> privileged/REJ [r1 r148 r3 r149 r7 r176 r20 r13]
"The HTTP client to the local model server (``nl_shell.teacher_client``).\n\nEvery test talks to a fake OpenAI-compatible server built on the standard library\n(``socketserver`` + ``http.server``), on ``127.0.0.1`` port 0 or on a Unix socket in a\nshort temporary directory: no network, model or GPU. The fake writes raw bytes, so a test\ncontrols the status line, the headers and the pace of the body exactly.\n\nThe nl_shell modules are imported inside the tests and fixtures, never at module level:\nthe C4 gate re-runs this file with the production change reverted, and a module-level\nimport of the new client would stop the file from loading instead of failing its tests.\n\nThe TLS leg captures the ``ssl.SSLContext`` the client uses by wrapping\n``ssl.create_default_context`` with ``monkeypatch`` (the client builds its context with\nthat function for each https request).\n"

== typed stricter: privileged/ok [r1 r148 r3 r149 r7 r188 r20 r13 r189] -> privileged/REJ [r1 r148 r3 r149 r7 r188 r20 r13 r189]
"``$PATH`` holding only fake ``ls``, ``git``, ``find``, ``watch``, ``who``,\n    ``free``, ``sort`` and ``grep``, so routing does not depend on what the host has\n    installed. Returns the directory."

== typed stricter: privileged/ok [r1 r148 r32 r3 r149 r157 r20 r13 r7 r158] -> privileged/REJ [r1 r148 r32 r3 r149 r157 r20 r13 r7 r158]
"An ``os.openpty()`` pair as the real terminal. ``fd`` (the slave) is what nl-shell\n    gets; the test types on the master, and a thread keeps reading the master into\n    ``output`` (what reached the screen), as a real terminal would."

== typed stricter: privileged/ok [r1 r148 r32 r3 r149 r7 r183 r20 r13 r184 r185 r22 r186] -> privileged/REJ [r1 r148 r32 r3 r149 r7 r183 r20 r13 r184 r185 r22 r186]
"Which model endpoint a session uses, and the wiring of the client into ``cli.main``.\n\nADR-0003 and ADR-0020 \u00a73: by default nl-shell talks only to\n``$XDG_RUNTIME_DIR/nl-shell/model.sock`` over ``AF_UNIX`` and opens no TCP connection. Any\nother endpoint, loopback TCP included, needs ``--dev-teacher`` for that session; a\n``teacher_url`` in ``config.toml`` without the flag is refused. The request deadline is\n``[model] timeout_s`` (ADR-0018 \u00a77, ADR-0020 \u00a75).\n\nEvery fake model server here is built on the standard library, on ``127.0.0.1`` port 0 or\non a Unix socket in a short temporary directory: no network, model or GPU. Every test that\ntouches the default socket sets ``XDG_RUNTIME_DIR`` itself (``tests/conftest.py`` does not\nisolate it), and every server thread is shut down in teardown.\n\n``nl_shell.teacher_client`` and ``nl_shell.prompts`` are imported inside the tests, never\nat module level: the C4 gate re-runs this file with the production change reverted, and a\nmodule-level import of ``select_endpoint`` would stop the file from loading instead of\nfailing its tests.\n"

== typed stricter: privileged/ok [r1 r148 r32 r3 r7 r190 r20 r13 r191] -> privileged/REJ [r1 r148 r32 r3 r7 r190 r20 r13 r191]
"``command`` degrades the session at its own snapshot (or its own E), with reason\n    ``code``; returns the SessionDegraded it raised."

== typed stricter: privileged/ok [r1 r178 r148 r32 r3 r149 r7 r179 r20 r13 r180 r181] -> privileged/REJ [r1 r178 r148 r32 r3 r149 r7 r179 r20 r13 r180 r181]
"The target's ``[command_provider]`` and the package lookup over it (child of #62).\n\nThe loader rows write a fake target folder under ``tmp_path``. The reader rows build a\nSQLite file under ``tmp_path`` with the same two tables as the shipped target's data,\n``commands(command, pkgID)`` and ``packages(pkgID, name)``, so they never depend on the\nhost's package data; only the last test reads the host's file and is skipped without it.\nThe modules under test are imported inside the tests, so the file still loads (and fails)\non a tree without them.\n"

== typed stricter: privileged/ok [r1 r3 r149 r170 r20 r13 r7] -> privileged/REJ [r1 r3 r149 r170 r20 r13 r7]
"Run ``command`` on the stand-in terminal; its result and what the terminal got."

== typed stricter: privileged/ok [r1 r3 r149 r187 r20 r13 r7] -> privileged/REJ [r1 r3 r149 r187 r20 r13 r7]
"``$PATH`` holding only fake ``ls``, ``git`` and ``find``, so routing does not\n    depend on what the host has installed. Returns the directory."

== typed stricter: privileged/ok [r1 r3 r149 r7 r161 r20 r13] -> privileged/REJ [r1 r3 r149 r7 r161 r20 r13]
"For each script, the arguments of each call of ``name``. One real bash runs them all,\n    with ``name`` as a function that writes them down and with no program to find."

== typed stricter: privileged/ok [r1 r3 r7 r159 r20 r13] -> privileged/REJ [r1 r3 r7 r159 r20 r13]
"Decision B\u2032 (spec ``policy-gate/v1`` \u00a74.1): facts added to the unreadable-code floor."

== typed stricter: privileged/ok [r1 r3 r7 r207 r20 r13 r371] -> privileged/REJ [r1 r3 r7 r207 r20 r13 r371]
"xargs {shell} -c '\"$@\"' \"${{a[@]}}\" true"

== typed stricter: privileged/ok [r1 r32 r148 r3 r149 r7 r160 r20 r13] -> privileged/REJ [r1 r32 r148 r3 r149 r7 r160 r20 r13]
"Failure classes by exit code (#155, child of #62).\n\nEvery result is a real ``session.CommandResult`` built directly, with a snapshot whose\n``$PATH`` is a temporary folder the test controls, and the package lookup is a fake, so\nnothing here depends on the host's package data or programs. No test runs sudo, su,\npkexec, doas, run0, machinectl or bash, or any failing command. ``nl_shell.failure_classes``,\n``nl_shell.session`` and ``nl_shell.pty_protocol`` are imported inside the tests, never at\nmodule level, so the file still loads (and fails) on a tree without the classifier.\nEvery non-ASCII or control character is written as a Python escape.\n"

== typed stricter: privileged/ok [r1 r32 r148 r3 r149 r7 r162 r20 r13 r163] -> privileged/REJ [r1 r32 r148 r3 r149 r7 r162 r20 r13 r163]
"OS targets: target.toml loading, os-release reading and start-up selection (#92).\n\nEvery case uses a fake os-release file and a fake targets directory under ``tmp_path``, so\nthe result never depends on the host OS. Start-up is driven through the real ``cli.main``,\nwith ``Repl.interactive`` replaced by a ``Repl`` reading scripted lines (as\n``tests/test_repl.py`` does). The modules this issue adds are imported inside the tests,\nnever at module level, so the file still loads (and fails) on a tree without them.\n"

== typed stricter: privileged/ok [r1 r32 r148 r3 r149 r7 r164 r20 r13 r165 r166 r167] -> privileged/REJ [r1 r32 r148 r3 r149 r7 r164 r20 r13 r165 r166 r167]
"Prompts YAML, `:context`, the strict proposal/v1 parser and the recording stub (#143).\n\nNatural-language input and `@request` are driven through the real ``Repl`` with the\nrecording stub backend; start-up is driven through the real ``cli.main``. The modules this\nissue adds are imported inside the tests, never at module level, so the file still loads\n(and fails) on a tree without them. Reply texts are pinned as literals.\n\nThe `:context` text form is rebuilt here, independently of the module's serializer, from\nthe brief's Design: each message is ``\"--- \" + role + \" ---\\n\" + escape(content)``, joined\nwith LF, no trailing LF; ``escape`` writes hidden characters as ``\\xHH`` / ``\\uHHHH`` /\n``\\UHHHHHHHH`` (lowercase) and a backslash as ``\\\\``.\n"

== typed stricter: privileged/ok [r1 r32 r3 r149 r171 r20 r13 r7] -> privileged/REJ [r1 r32 r3 r149 r171 r20 r13 r7]
"Run ``make_and_call``; it must raise a BackendError. Returns (error, seconds)."

== typed stricter: privileged/ok [r1 r32 r3 r149 r7 r177 r20 r13] -> privileged/REJ [r1 r32 r3 r149 r7 r177 r20 r13]
"The quarantined reader (#61; ADR-0017, spec docs/design/specs/reader-schema/v1.md).\n\nDriven by ``RecordingStub`` and injected lookups: no model, no dpkg, no systemd. Each test\nimports ``nl_shell.reader`` itself (``reader()``), so on a tree without the module every\ntest fails on its own instead of the file failing to import.\n"

== typed stricter: privileged/ok [r1 r32 r3 r7 r13 r22 r175] -> privileged/REJ [r1 r32 r3 r7 r13 r22 r175]
"Test isolation for the whole suite (#73).\n\nEvery test runs with a temporary HOME, history file and XDG directories, and with guard\nscripts ahead of the real `sudo`, `su`, `pkexec` and `doas` on PATH. A test can therefore\nnever write the developer's ~/.bash_history or reach their live sudo \u2014 whether it runs on\na laptop, in CI, or inside a PDCA gate.\n\nTests that genuinely need a real environment declare it with a marker and only run when\nthe environment variable says that environment is available:\n\n    marker   runs only when             typical use\n    sudo     NL_SHELL_TEST_VM=1         real sudo-rs, in the throwaway reference VM\n    vm       NL_SHELL_TEST_VM=1         anything else that must run in the reference VM\n    gpu      NL_SHELL_TEST_GPU=1        model inference or training on a GPU\n    teacher  NL_SHELL_TEST_TEACHER=1    calls to the teacher endpoint\n    reference_host  NL_SHELL_TEST_REFERENCE_HOST=1\n                                        audit of the installed help and packages on the\n                                        Ubuntu 26.04 reference host\n\nA `sudo`-marked test also gets the real PATH back, since it is in the VM by definition.\n"

== typed stricter: privileged/ok [r148 r1 r3 r149 r185 r192 r20 r13 r193 r194 r7] -> privileged/REJ [r148 r1 r3 r149 r185 r192 r20 r13 r193 r194 r7]
"``session.run(command)`` with no timeout, in a thread the test bounds by ``limit``.\n    Returns the result or the exception ``run`` raised."

== typed stricter: privileged/ok [r148 r3 r221 r20 r13 r7] -> privileged/REJ [r148 r3 r221 r20 r13 r7]
"echo `id` `sudo id`"

== typed stricter: privileged/ok [r3 r13 r7] -> privileged/REJ [r3 r13 r7]
"echo \"$USER $(sudo id)\""

== typed stricter: privileged/ok [r8 r19 r20 r13] -> privileged/REJ [r8 r19 r20 r13]
"$ ls"

== typed stricter: privileged/ok [r8 r21 r20 r13] -> privileged/REJ [r8 r21 r20 r13]
"$ y"
"$ y 'sudo -S $x'"

== typed stricter: privileged/ok [r8 r7 r13] -> privileged/REJ [r8 r7 r13]
"xargs <<<$ -a f sudo ls"

== typed stricter: session-altering/ok [r3 r185 r7] -> session-altering/REJ [r3 r185 r7]
"command word is not a literal: id` `sudo"

== typed stricter: session-altering/ok [r3 r324 r7] -> session-altering/REJ [r3 r324 r7]
"f() { echo ${x#$(sudo id)}; }"
~~~~
