# Build notes: issue 321, bashwalker 0.3.0 and the typed rule (iteration 2)

Line numbers are on the base (`main` @ `1e4b52d`) unless a note says "patched".

## For the human at sign-off

1. **The rule rejects `echo "$USER $(date)"`.** Neither the brief nor the first attempt had this. In double
   quotes, bashwalker 0.3.0 reports "expansion in text the parser did not read" for `$(…)`, `$((…))`, backticks
   or `${x:1}` right after blanks that follow another expansion, the opening quote or a line break. For all but
   the last this is a false positive: the walker does read them (`echo "$USER $(sudo id)"` still says "requests
   elevation", and `$((Y))` there still gives the arithmetic finding). For `${x:Y}` the report is right. The parser's node starts at the blanks, not at the `$(` (checked with tree-sitter; bashwalker's
   `core.py:964-965` notes the same for backticks). The new check compares start positions
   (`core.py:1471-1472`), so it takes the command for unread.
   - Proposals of this form are rejected by the pin alone, typed input by the rule. The model will write it often.
   - I kept the brief's rule. nl-shell cannot tell this case apart without reading the text itself, which the
     brief and ADR-0029 rule out. The cost is in §5, the threat model and the architecture page, and is pinned.
   - **Decision for you:** accept this until bashwalker fixes it, or wait for a fixed bashwalker first. I suggest
     a bashwalker issue either way. The false positive hides nothing, so that part can be public.
2. **An indented `$(date)` in an ordinary `<<` here-document is rejected too**, not only with `<<-`. There the
   walker really does not read the command. This is also ordinary use, and is in §5 and pinned.
3. **The verdict diff does not fit in a PR description.** It is about 299,000 characters; the limit is 65,536.
   ADR-0029 wants every changed verdict listed "in the PR", so you have to choose where it goes (PR comments or an
   attached file). It is complete at the end of this file.
4. ADR-0029 says an upgrade "is its own change"; the issue asks for the typed rule with it, and this follows the
   issue. The rule changes what is rejected, so it needs human review. The spec stays at v1, as in #213.
5. The Check of the first attempt found another form, details for the maintainer. This patch does not touch it.
   I dropped the general claim in a test comment that the other findings always show the real command.
6. Five tests in `test_teacher_client.py` and `test_teacher_endpoint.py` fail in my sandbox, which refuses
   AF_UNIX sockets (`PermissionError`). The same five fail on the unpatched base. T3 has to confirm them.

## What this iteration changed

The first attempt was sent back for the cost list in policy-gate v1 §5: wrong about a lone `$` as an argument, and
incomplete. I took over its code and its changes to existing tests, after checking them against the brief, and
rewrote the list. To do that I read `iteration-v1/`, which the brief's carry-forward points to.

- I classified 9 kinds of expansion in 64 contexts, and about 700 single forms, on the base with 0.2.1 and on the
  patched tree with 0.3.0. The new list is built from what became rejected.
- The three reported errors are fixed: `echo $\ x` and `for i in $ a` are listed as rejected; bash 5.3 `${| …; }`
  is listed; backticks with nothing between them are listed.
- Also new in the list: the double-quoted form (item 1), `<<\E` bodies, `${x:1}` in a pattern or on an indented
  here-document line, `[[ … ]]` with backticks or `${x:1}`, line breaks between backticks, and a lone `$` as an
  assigned value, a list item, a `case` word or the start of a here-document body.
- §5 now calls these examples, not a complete list. The threat model and the architecture page say the same.
- 25 new test inputs, each for both origins: 17 costs and 8 ways out.

## What changed and why

- `pyproject.toml:20`: `bashwalker==0.3.0`. The tree-sitter pins are unchanged and equal what 0.3.0 requires.
- `src/nl_shell/gate/__init__.py:72-80`, used at `:241`: the two findings join #213's set, renamed from
  `_BACKTICK_FINDINGS` to `_HIDDEN_COMMAND_FINDINGS`. `_assess` runs for the line and for the clean launcher's
  script (`-c` or literal stdin), so one set covers all three.
- `docs/design/specs/policy-gate/v1.md:67-68`, `:156` (version dropped; the fact was checked with 0.3.0),
  `:724-749`: the four findings, the scope of the rule, the accepted cost and the ways out.
- `.oss-scanner/threat_model.md:239-249`; also `:453`, where `<<<$  sudo true` was listed as an unchecked residual
  gap. It is rejected now, so the example was removed.
- `docs/design/architecture/08-crosscutting-concepts.md:74-78`, `docs/design/adr/0029-…md:61-62`.

Ruled out: rejecting all unparseable typed input (it would reject `if true; then`, `! ! rm -rf x` and the rest of
the brief's second group), and re-reading the unread text in nl-shell (ADR-0029 leaves that to bashwalker).

**Claims in §5.** Every command quoted there was run through the classifier. Real bash 5.3.9 (harmless commands,
clean environment) confirmed: `"$USER $(…)"` and the assigned form give the same text; `${x%"$(…)"}` strips the
same as the unquoted form for plain text, but not when the value is a pattern, which is why §5 says so; `<<\E`
keeps `$(…)` as text; an indented `$(…)` in a `<<` body runs; `${x#a\$\(…\)}` matches what `${x#a'$(…)'}` does;
`` `a``b` `` runs both; `[[ … =~ ^$y$ ]]` matches as with `${x:1}`; `$` before a blank stays text in `echo`, `for`,
arrays, `case` and `<<<`, and `echo $\ x` prints `$ x`.

## Existing tests changed

- `test_bashwalker_pin.py:34`: the version.
- `test_policy_gate.py:106`, `:153` (`U15`, `<<-` with `$(rm x)`): typed is now rejected, because both carry the
  unread-expansion finding. `TYPED_REJECTED` names `U15`; every other `UNTRUSTED` input stays confirmable.
- `test_policy_gate.py:401-412` (merged backticks): moved to its own test with the exact six reasons.
- `test_gate_bash_command_string.py:184`: moved to its own test. 0.3.0 reports unproven arithmetic, so the proposal
  is rejected; typed is as before.
- `test_gate_bash_stdin.py:406`, `:648`: same refusal; the reasons gain the lone-`$` finding, and `man … <&2` gains
  "redirection in untrusted text".
- `test_gate_partial_evidence.py:135`, `:745`: moved to one test. The line is not trusted, so decision B′ adds
  nothing; the test pins the whole verdict.

These are the brief's 15 cases plus the pin. No other test needed a change. Two tests were renamed because they now
cover all four findings: `test_backtick_findings_are_rejected` and
`test_other_backticks_and_findings_are_unchanged`.

## Test results

| Run | Result |
|---|---|
| C4 (`run-verify.sh`), green leg, 0.3.0 | 3030 passed |
| C4 (`run-verify.sh`), red leg: production reverted, 0.3.0 | 50 failed, 2980 passed |
| Same five test files, patched, **0.2.1** | 115 failed, 2915 passed; among them every proposal case of the new rejected table |
| T3 (`run-suite.sh`), whole suite, patched, 0.3.0 | 8450 passed, 2 skipped, 5 failed (AF_UNIX, item 6) |

While I recorded the corpus, two suites ran at once and two Ctrl-C tests failed in both, the base included
(`test_vector10_interrupt_ends_the_command`, `test_ctrl_c_typed_on_the_terminal_interrupts_the_command`). They
passed in the T3 run, which ran alone, so I take them for timing under load.

### Refuting the tests

- **(a) Genuine red?** Yes: 50 failures with the production change reverted. Removing one finding from the set also
  fails: 32 tests for the unread expansion, 17 for the lone `$`. `>$ sudo true` is green in the red leg, because its
  redirect already rejects it (as the brief says). The proposal half is red only with 0.2.1.
- **(b) Production path?** Yes: the tests call the public `nl_shell.gate.classify` with the real walker and the real
  `ubuntu-26.04` policy. Nothing is mocked.
- **(c) Fixture includes the fault?** Yes: the inputs are the hidden forms themselves (`sudo` in a pattern, after
  `<<<$`, and in both launcher scripts), as inert text.

`git diff --check`, gitleaks on the patch, and the host docs checks (immutability, links, ADR index) pass. The repo
configures no formatter. My working files are in `.pdca-scratch/` in the worktree, untracked and not in the patch.

## Verdict diff (ADR-0029)

**Corpus:** 17,813 distinct strings, used unchanged in all three runs: every string literal in `tests/` of the base
(6,033) and of the patched tree (6,117); every command passed to the classifier during a whole-suite run of the base
(12,708) and of the patched tree (12,782); and the 1,386 Rule 4 combinations. Each was classified as typed and as
proposal, giving 35,626 results per run. Commands classified only in a subprocess of a test were not recorded.
Plan's corpus was about 21,800 strings; I do not know what the rest of it was.

- A: base, 0.2.1. B: base, 0.3.0. C: patched, 0.3.0.

| Step | same | stricter | looser | reasons only | changed inputs |
|---|---|---|---|---|---|
| A → B (the pin) | 32,160 | 865 | 4 | 2,597 | 1,733 |
| B → C (the typed rule) | 34,734 | 892 | 0 | 0 | 892 |

Most changed inputs are generated by the forwarding tests, which put `$` before a blank in many places.

**Looser, all in A → B:**

1. `x=1; printf %s $\ bash -c; bash -c 'sudo -S $x'`, both origins: `privileged` → `destructive`. The line is no
   longer trusted, so decision B′ does not add the `sudo -S` facts. The proposal stays rejected. Typed, it becomes
   confirmable in A → B, and B → C rejects it again.
2. `echo PS4` and `assignment to PS4`, proposal only: rejected → `mutating`, confirmable. 0.3.0 reports a code
   variable only where the line may write it, and these write nothing. The seven writes the brief lists stay rejected
   as proposals (checked; `read PS4` is pinned).

**A wider search for looser verdicts** used 35,086 further strings: corpus commands wrapped in lists, subshells,
substitutions, functions, pipes and redirects, 64 command shapes for each of 16 shell variables, and my probes for §5. It
found 147 looser results from 145 inputs in A → B and none in B → C. I read all of them; each is one of the two kinds
above. Kind 2 also covers `PS0`, `PS1`, `PROMPT_COMMAND`, `BASH_ENV`, `ENV`, `SHELLOPTS`, `BASHOPTS`,
`POSIXLY_CORRECT` and `BASH_XTRACEFD`, in shapes that write nothing to them (`grep ENV f`, `test PS1 = a`, `x=PS4`).
`sudo PS4` as a proposal stays `privileged` but is no longer rejected. These strings are not in the list below.

Entries left out of the list as non-public hidden forms: 0. Every input comes from the tests.

### How to read the list

`class/REJ` is rejected, `class/ok` is not. The codes in brackets are the reasons, in order, spelled out in the table
below. Inputs under one heading have the same change; an origin that is not named did not change. Each input is written
as a JSON string. Some literals are prose from the tests, not commands. Looser groups come first.

### Reason codes

~~~~text
r1 unparseable: syntax error
r2 unparseable: missing token
r3 not allowlisted
r4 requests elevation
r5 runs code the gate cannot read
r6 opens a shell
r7 unparseable: expansion in text the parser did not read
r8 unparseable proposal: syntax error
r9 unparseable proposal: missing token
r10 unparseable proposal: expansion in text the parser did not read
r11 unparseable: backtick substitutions the parser merged into one
r12 unparseable: shell code the walker does not see may change how bash reads the line
r13 command word is not a literal: ` with the\\x0arecording stub backend; start-up is driven through the real ``cli.main``. The modules this\\x0aissue adds are imported inside the tests, never at module level, so the file still loads\\x0a(and fails) on a tree without them. Reply texts are pinned as literals.\\x0a\\x0aThe `:context
r14 unreadable command word
r15 command word is not a literal: `, joined\\x0awith LF, no trailing LF; `
r16 command word is a path outside the system directories: /
r17 command word is not a literal: ` /\\x0a`
r18 unparseable proposal: backtick substitutions the parser merged into one
r19 unparseable proposal: shell code the walker does not see may change how bash reads the line
r20 command word is not a literal: }
r21 unparseable: reserved word the parser took for a command name
r22 unparseable proposal: reserved word the parser took for a command name
r23 unparseable: quoted text holding a subscript with a substitution bash may evaluate
r24 command word is not a literal: commands(command, pkgID)
r25 command word is not a literal: `commands(command, pkgID)`
r26 command word is not a literal: ``commands(command, pkgID)``
r27 unparseable proposal: quoted text holding a subscript with a substitution bash may evaluate
r28 command word is not a literal: ` built directly, with a snapshot whose\\x0a`
r29 command word is not a literal: ` builds it from the D record and snapshot.\\x0a\\x0a    `
r30 unparseable: coproc, whose command runs in a subshell the walker does not model
r31 unparseable: arithmetic on a value the walker cannot prove is a number
r32 unparseable proposal: coproc, whose command runs in a subshell the walker does not model
r33 unparseable proposal: arithmetic on a value the walker cannot prove is a number
r34 unparseable: lone `$` the parser joined to the word after it
r35 unreadable elevated argv
r36 unparseable proposal: lone `$` the parser joined to the word after it
r37 forbidden stdin feed
r38 unparseable: redirection in untrusted text: <&2
r39 command word is not a literal: §4.1):
r40 command word is not a literal: with ``name
r41 forbidden stdin option
r42 indeterminate elevation option
r43 indeterminate inner command
r44 redirection rejected (descriptor other than 0, 1 or 2): <<<y
r45 command word is not a literal: a}
r46 redirection rejected (descriptor other than 0, 1 or 2): {a}<<<y
r47 command word is not a literal: $ y
r48 command word is not a literal: {cmd}
r49 redirection rejected (target is not a literal path): >/dev/null$\\\\  _
r50 unparseable: redirection in untrusted text: >/dev/null$\\\\  _
r51 redirection rejected (target is not a literal path): 2>/dev/null$\\\\  _
r52 unparseable: redirection in untrusted text: 2>/dev/null$\\\\  _
r53 indeterminate elevated argv
r54 unparseable: redirection in untrusted text: <<
r55 redirection rejected (target is not a literal path): <$ _
r56 unparseable: redirection in untrusted text: <$ _
r57 no simple command to class
r58 command word is not a literal: and ``find``,
r59 unparseable: word the parser read across whitespace
r60 unparseable: bash 5.3 ${ } substitution
r61 unparseable proposal: word the parser read across whitespace
r62 unparseable proposal: bash 5.3 ${ } substitution
r63 unparseable: backslash-newline
r64 redirection rejected (descriptor other than 0, 1 or 2): 3>x
r65 unparseable: redirection in untrusted text: 3>x
r66 redirection rejected (descriptor other than 0, 1 or 2): 3\\\\\\x0a>x
r67 unparseable: redirection in untrusted text: 3\\\\\\x0a>x
r68 unparseable proposal: backslash-newline
r69 unparseable: here-doc with <<-
r70 unparseable proposal: here-doc with <<-
r71 unparseable: backtick in an unquoted here-doc body
r72 unparseable proposal: backtick in an unquoted here-doc body
r73 unparseable: here-doc delimiter line bash does not end the body on
r74 unparseable proposal: here-doc delimiter line bash does not end the body on
r75 function definition: f
r76 unparseable: here-doc delimiter is not a plain or fully quoted word
r77 unparseable proposal: here-doc delimiter is not a plain or fully quoted word
r78 unparseable: here-doc the parser did not place
r79 unparseable proposal: here-doc the parser did not place
r80 unparseable: redirection in untrusted text: > README
r81 output redirection: > README
r82 command word is not a literal: id` `sudo
r83 unparseable: a variable bash runs as code (PS4, PROMPT_COMMAND, …) is set
r84 unparseable proposal: a variable bash runs as code (PS4, PROMPT_COMMAND, …) is set
r85 session builtin
r86 command word is not a literal: reader()``),
r87 command word is not a literal: ` holding only fake ``ls``, ``git``, ``find``, ``watch``, ``who``,\\x0a    `
r88 command word is not a literal: and ``grep``,
r89 command word is not a literal: session.run(command)
r90 command word is not a literal: `session.run(command)`
r91 command word is not a literal: ``session.run(command)``
r92 command word is not a literal: ` degrades the session at its own snapshot (or its own E), with reason\\x0a    `
r93 command word is not a literal: command`` degrades the session at its own snapshot (or its own E), with reason\\x0a    ``code``; returns
r94 redirection rejected (target relative to a cwd or ~ the command moves where the gate cannot place it): >=
r95 unparseable: redirection in untrusted text: >=
r96 command word is not a literal: an ``os.openpty()`` pair stands in for the user's\\x0areal terminal: nl-shell gets its slave, and the test types on its master and reads from it\\x0awhat nl-shell mirrors. The terminal module is imported inside each test, so without it\\x0aeach test fails on its own. Every wait has a timeout; every session and stand-in terminal\\x0ais closed in teardown. Section letters are the items of #102's success criterion.\\x0a
r97 command word is not a literal: An ``os.openpty
r98 command word is not a literal: ` (the slave) is what nl-shell\\x0a    gets; the test types on the master, and a thread keeps reading the master into\\x0a    `
r99 command word is not a literal: Run ``action
r100 command word is not a literal: ` seconds; `
r101 command word is not a literal: Run ``command
r102 command word is not a literal: ` reading scripted lines (as\\x0a`
r103 command word is not a literal: does).
r104 command word is not a literal: ` the client uses by wrapping\\x0a`
r105 command word is not a literal: Run ``make_and_call``; it
r106 command word is not a literal: ` for that session; a\\x0a`
r107 command word is not a literal: ` without the flag is refused. The request deadline is\\x0a`
r108 command word is not a literal: ` does not\\x0aisolate it), and every server thread is shut down in teardown.\\x0a\\x0a`
r109 redirection rejected (target is not a literal path): >$ sudo
r110 unparseable: redirection in untrusted text: >$ sudo
r111 command word is not a literal: $ ls
r112 unparseable: assigned text holding a substitution bash may evaluate
r113 unparseable proposal: assigned text holding a substitution bash may evaluate
r114 recursive removal
r115 unparseable: assignment after a descriptor the parser took for the command
r116 unparseable proposal: assignment after a descriptor the parser took for the command
r117 unparseable: command name the parser took from the word before it
r118 prefix assignment: A
r119 prefix assignment: B
r120 unparseable proposal: command name the parser took from the word before it
r121 output redirection: >'café'
r122 unparseable: redirection in untrusted text: <<<
r123 unparseable: redirection in untrusted text: >&-
r124 output redirection: >&-
r125 unparseable: word after a redirect close, which has no target
r126 unparseable: redirection in untrusted text: 2>f
r127 output redirection: 2>f
r128 unparseable proposal: word after a redirect close, which has no target
r129 unparseable: command the parser continued across a line break
r130 unparseable: redirect descriptor that is the target of the one before
r131 unparseable proposal: command the parser continued across a line break
r132 unparseable proposal: redirect descriptor that is the target of the one before
r133 output redirection: >&1-c
r134 unparseable: redirection in untrusted text: >&1-c
r135 hidden character (shown escaped)
r136 unparseable: redirect operand the parser split where bash does not
r137 unparseable: redirection in untrusted text: &>f
r138 output redirection: &>f
r139 proposal holds a hidden character
r140 unparseable proposal: redirect operand the parser split where bash does not
r141 output redirection: >é'sudo -S $x'y=a\\\\ b
r142 unparseable: redirection in untrusted text: >é'sudo -S $x'y=a\\\\ b
r143 redirection rejected (duplicates something other than 0, 1 or 2): <& -x
r144 unparseable: redirection in untrusted text: <& -x
r145 output redirection: >'é b'
r146 output redirection: >&1
r147 unparseable: redirection in untrusted text: >'é b'
r148 unparseable: redirection in untrusted text: >&1
r149 output redirection: >a\\\\ bbash
r150 unparseable: redirection in untrusted text: >a\\\\ bbash
r151 indeterminate option
r152 unparseable: redirection in untrusted text: 0<f
r153 redirection rejected (target is not a literal path): <$ bash
r154 unparseable: redirection in untrusted text: <$ bash
r155 redirection rejected (duplicates something other than 0, 1 or 2): 2>&1bash
r156 unparseable: redirection in untrusted text: 2>&1bash
r157 output redirection: >'é'
r158 unparseable: redirection in untrusted text: >'é'
r159 redirection rejected (target relative to a cwd or ~ the command moves where the gate cannot place it): >f'sudo -S $x'
r160 command word is not a literal: -c{a}
r161 unparseable: redirection in untrusted text: >f'sudo -S $x'
r162 output redirection: >f
r163 unparseable: redirection in untrusted text: >f
r164 redirection rejected (target is not a literal path): >$ y
r165 unparseable: redirection in untrusted text: >$ y
r166 redirection rejected (target is not a literal path): &>$ y
r167 unparseable: redirection in untrusted text: &>$ y
r168 redirection rejected (target is not a literal path): 2>$ y
r169 unparseable: redirection in untrusted text: 2>$ y
r170 redirection rejected (target is not a literal path): <$ y
r171 unparseable: redirection in untrusted text: <$ y
r172 find executes a command
r173 indeterminate removal operand
r174 redirection rejected (target is not a literal path): >/dev/null$\\\\  rm
r175 unparseable: redirection in untrusted text: >/dev/null$\\\\  rm
r176 redirection rejected (target is not a literal path): >/dev/null$\\\\  sudo
r177 unparseable: redirection in untrusted text: >/dev/null$\\\\  sudo
r178 unparseable: redirect descriptor after an escaped metacharacter
r179 redirection rejected (target is not a literal path): >f$\\\\\\x09xx2
r180 unparseable: redirection in untrusted text: >f$\\\\\\x09xx2
r181 unparseable proposal: redirect descriptor after an escaped metacharacter
r182 unparseable: redirection in untrusted text: <& -
r183 redirection rejected (target is not a literal path): 2>f$\\\\\\x09 sudo
r184 unparseable: redirection in untrusted text: 2>f$\\\\\\x09 sudo
r185 unparseable: redirect target the parser ends where bash does not
r186 redirection rejected (duplicates something other than 0, 1 or 2): <& -x\\\\ y'a b'
r187 unparseable: redirection in untrusted text: <& -x\\\\ y'a b'
r188 redirection rejected (target is not a literal path): <$ \\x09x
r189 unparseable: redirection in untrusted text: <$ \\x09x
r190 unparseable: redirection in untrusted text: <
r191 unparseable proposal: redirect target the parser ends where bash does not
r192 redirection rejected (target the parser could not read): >f\\\\ \"<<<\\\\ 2>f\\x09
r193 unparseable: redirection in untrusted text: >f\\\\ \"<<<\\\\ 2>f\\x09
r194 unparseable: redirection in untrusted text: >f\\\\ 
r195 output redirection: >f\\\\ 
r196 redirection rejected (target is not a literal path): <$ 2
r197 unparseable: redirection in untrusted text: <$ 2
r198 redirection rejected (target is not a literal path): 2>f$_2
r199 unparseable: redirection in untrusted text: 2>f$_2
r200 redirection rejected (target is not a literal path): <$  nice
r201 unparseable: redirection in untrusted text: <$  nice
r202 unparseable: redirection in untrusted text: '<<<
r203 unparseable: redirection in untrusted text: 2>f\\\\ 
r204 output redirection: 2>f\\\\ 
r205 redirection rejected (target the parser could not read): <$
r206 unparseable: redirection in untrusted text: <$
r207 redirection rejected (target is not a literal path): >f$_
r208 unparseable: redirection in untrusted text: >f$_
r209 output redirection: 2>f\\\\ ''2
r210 output redirection: >f\\\\ x\\\\ y
r211 unparseable: redirection in untrusted text: 2>f\\\\ ''2
r212 unparseable: redirection in untrusted text: >f\\\\ x\\\\ y
r213 redirection rejected (target is not a literal path): <$ _2
r214 unparseable: redirection in untrusted text: <$ _2
r215 unparseable: redirection in untrusted text: >f\\\\ 2
r216 output redirection: >f\\\\ 2
r217 redirection rejected (duplicates a descriptor other than 0, 1 or 2): 2>&12
r218 unparseable: redirection in untrusted text: 2>&12
r219 redirection rejected (descriptor other than 0, 1 or 2): 12>f
r220 unparseable: redirection in untrusted text: 12>f
r221 redirection rejected (target the parser could not read): <$ \"
r222 unparseable: redirection in untrusted text: <$ \"
r223 unparseable: redirect descriptor bash reads as a word
r224 redirection rejected (descriptor other than 0, 1 or 2): >fx\\\\ y
r225 unparseable: redirection in untrusted text: >fx\\\\ y
r226 redirection rejected (descriptor other than 0, 1 or 2): _2>fx\\\\ y
r227 unparseable: redirection in untrusted text: _2>fx\\\\ y
r228 unparseable proposal: redirect descriptor bash reads as a word
r229 redirection rejected (target is not a literal path): <$ true
r230 unparseable: redirection in untrusted text: <$ true
r231 redirection rejected (target the parser could not read): >f$\\\\ <<<$
r232 unparseable: redirection in untrusted text: >f$\\\\ <<<$
r233 redirection rejected (target is not a literal path): >f$
r234 unparseable: redirection in untrusted text: >f$
r235 undeclared elevated option
r236 unparseable: redirection in untrusted text: 1<& -
r237 output redirection: 1<& -
r238 redirection rejected (duplicates something other than 0, 1 or 2): <& -2
r239 unparseable: redirection in untrusted text: <& -2
r240 unparseable: redirection in untrusted text: >&1x\\\\ y
r241 output redirection: >&1x\\\\ y
r242 redirection rejected (target the parser could not read): >f\\\\ \"2>f$
r243 unparseable: redirection in untrusted text: >f\\\\ \"2>f$
r244 unparseable: redirection in untrusted text: >f\\\\ x
r245 output redirection: >f\\\\ x
r246 redirection rejected (duplicates something other than 0, 1 or 2): <& -x\\\\ yx\\\\ y
r247 unparseable: redirection in untrusted text: <& -x\\\\ yx\\\\ y
r248 redirection rejected (target the parser could not read): <$ \"<<<\\\\ 
r249 unparseable: redirection in untrusted text: <$ \"<<<\\\\ 
r250 unparseable: redirection in untrusted text: 2>f\\\\ 2
r251 output redirection: 2>f\\\\ 2
r252 redirection rejected (target is not a literal path): <$ \\\\\\x09$'a b'
r253 unparseable: redirection in untrusted text: <$ \\\\\\x09$'a b'
r254 redirection rejected (target the parser could not read): -n2>f\"x<<<
r255 unparseable: redirection in untrusted text: -n2>f\"x<<<
r256 redirection rejected (target is not a literal path): 2>f$
r257 unparseable: redirection in untrusted text: 2>f$
r258 redirection rejected (target the parser could not read): 2>f$<<<$
r259 unparseable: redirection in untrusted text: 2>f$<<<$
r260 redirection rejected (target is not a literal path): <$  rm
r261 unparseable: redirection in untrusted text: <$  rm
r262 redirection rejected (descriptor other than 0, 1 or 2): >f\\\\ 2
r263 redirection rejected (descriptor other than 0, 1 or 2): \\\\\\x092>f\\\\ 2
r264 unparseable: redirection in untrusted text: \\\\\\x092>f\\\\ 2
r265 redirection rejected (descriptor other than 0, 1 or 2): >f$
r266 redirection rejected (descriptor other than 0, 1 or 2): \\\\\\x092>f$
r267 unparseable: redirection in untrusted text: \\\\\\x092>f$
r268 unparseable: redirection in untrusted text: <  \\\\;
r269 redirection rejected (target the parser could not read): >f\\\\ \"<<<\\\\ 2>f\\x09 \\\\;
r270 unparseable: redirection in untrusted text: >f\\\\ \"<<<\\\\ 2>f\\x09 \\\\;
r271 unparseable: redirection in untrusted text: '<<< \\\\;
r272 redirection rejected (target the parser could not read): <$ \" \\\\;
r273 unparseable: redirection in untrusted text: <$ \" \\\\;
r274 redirection rejected (target the parser could not read): >f\\\\ \"2>f$ \\\\;
r275 unparseable: redirection in untrusted text: >f\\\\ \"2>f$ \\\\;
r276 redirection rejected (target the parser could not read): <$ \"<<<\\\\  \\\\;
r277 unparseable: redirection in untrusted text: <$ \"<<<\\\\  \\\\;
r278 redirection rejected (target the parser could not read): -n2>f\"x<<< \\\\;
r279 unparseable: redirection in untrusted text: -n2>f\"x<<< \\\\;
r280 unparseable: redirection in untrusted text: 1>0
r281 output redirection: 1>0
r282 unparseable: redirection in untrusted text: 1<>0
r283 output redirection: 1<>0
r284 unparseable: redirection in untrusted text: 1>1
r285 output redirection: 1>1
r286 unparseable: redirection in untrusted text: 1<>1
r287 output redirection: 1<>1
r288 unparseable: redirection in untrusted text: 1>2
r289 output redirection: 1>2
r290 unparseable: redirection in untrusted text: 1<>2
r291 output redirection: 1<>2
r292 unparseable: redirection in untrusted text: 1>-
r293 output redirection: 1>-
r294 unparseable: redirection in untrusted text: 1<>-
r295 output redirection: 1<>-
r296 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 1>3
r297 unparseable: redirection in untrusted text: 1>3
r298 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 1<>3
r299 unparseable: redirection in untrusted text: 1<>3
r300 unparseable: redirection in untrusted text: 1>~/f
r301 output redirection: 1>~/f
r302 unparseable: redirection in untrusted text: 1<>~/f
r303 output redirection: 1<>~/f
r304 unparseable: redirection in untrusted text: 2>0
r305 output redirection: 2>0
r306 unparseable: redirection in untrusted text: 2<>0
r307 output redirection: 2<>0
r308 unparseable: redirection in untrusted text: 2>1
r309 output redirection: 2>1
r310 unparseable: redirection in untrusted text: 2<>1
r311 output redirection: 2<>1
r312 unparseable: redirection in untrusted text: 2>2
r313 output redirection: 2>2
r314 unparseable: redirection in untrusted text: 2<>2
r315 output redirection: 2<>2
r316 unparseable: redirection in untrusted text: 2>-
r317 output redirection: 2>-
r318 unparseable: redirection in untrusted text: 2<>-
r319 output redirection: 2<>-
r320 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 2>3
r321 unparseable: redirection in untrusted text: 2>3
r322 redirection rejected (target may be descriptor 3 or higher (relative to the cwd or ~)): 2<>3
r323 unparseable: redirection in untrusted text: 2<>3
r324 unparseable: redirection in untrusted text: 2>~/f
r325 output redirection: 2>~/f
r326 unparseable: redirection in untrusted text: 2<>~/f
r327 output redirection: 2<>~/f
r328 redirection rejected (descriptor other than 0, 1 or 2): 3>0
r329 unparseable: redirection in untrusted text: 3>0
r330 redirection rejected (descriptor other than 0, 1 or 2): 3<>0
r331 unparseable: redirection in untrusted text: 3<>0
r332 redirection rejected (descriptor other than 0, 1 or 2): 3>1
r333 unparseable: redirection in untrusted text: 3>1
r334 redirection rejected (descriptor other than 0, 1 or 2): 3<>1
r335 unparseable: redirection in untrusted text: 3<>1
r336 redirection rejected (descriptor other than 0, 1 or 2): 3>2
r337 unparseable: redirection in untrusted text: 3>2
r338 redirection rejected (descriptor other than 0, 1 or 2): 3<>2
r339 unparseable: redirection in untrusted text: 3<>2
r340 redirection rejected (descriptor other than 0, 1 or 2): 3>-
r341 unparseable: redirection in untrusted text: 3>-
r342 redirection rejected (descriptor other than 0, 1 or 2): 3<>-
r343 unparseable: redirection in untrusted text: 3<>-
r344 redirection rejected (descriptor other than 0, 1 or 2): 3>3
r345 unparseable: redirection in untrusted text: 3>3
r346 redirection rejected (descriptor other than 0, 1 or 2): 3<>3
r347 unparseable: redirection in untrusted text: 3<>3
r348 redirection rejected (descriptor other than 0, 1 or 2): 3>~/f
r349 unparseable: redirection in untrusted text: 3>~/f
r350 redirection rejected (descriptor other than 0, 1 or 2): 3<>~/f
r351 unparseable: redirection in untrusted text: 3<>~/f
r352 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>0
r353 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>0
r354 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>0
r355 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>0
r356 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>1
r357 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>1
r358 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>1
r359 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>1
r360 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>2
r361 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>2
r362 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>2
r363 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>2
r364 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>-
r365 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>-
r366 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>-
r367 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>-
r368 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>3
r369 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>3
r370 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>3
r371 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>3
r372 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111>~/f
r373 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111>~/f
r374 redirection rejected (descriptor other than 0, 1 or 2): 1111111111111111111111111111111111111111<>~/f
r375 unparseable: redirection in untrusted text: 1111111111111111111111111111111111111111<>~/f
~~~~

### A -> B (the pin): 1733 changed inputs

~~~~text

== typed looser: privileged/REJ [r3 r5 r4 r41 r42 r43 r14] -> destructive/ok [r34 r3 r5]
== proposal looser: privileged/REJ [r3 r5 r4 r41 r42 r43 r14] -> destructive/REJ [r36 r3 r5]
"x=1; printf %s $\\ bash -c; bash -c 'sudo -S $x'"

== typed reasons only: mutating/ok [r83 r3] -> mutating/ok [r3]
== proposal looser: mutating/REJ [r84 r3] -> mutating/ok [r3]
"assignment to PS4"
"echo PS4"

== typed reasons only: destructive/REJ [r1 r122 r182 r3 r172 r5] -> destructive/REJ [r34 r1 r122 r182 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r122 r182 r3 r172 r5] -> destructive/REJ [r36 r8 r122 r182 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$\t<<<$ 'a b'<& - \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$\t<<<$ 'a b'<& - \\;"

== typed reasons only: destructive/REJ [r1 r122 r182 r3 r5] -> destructive/REJ [r34 r1 r122 r182 r3 r5]
== proposal reasons only: destructive/REJ [r8 r122 r182 r3 r5] -> destructive/REJ [r36 r8 r122 r182 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$\t<<<$ 'a b'<& -"
"dash -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"dash -c '$0' <<<$\t<<<$ 'a b'<& -"
"sh -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"sh -c '$0' <<<$\t<<<$ 'a b'<& -"
"xargs sh -c '\"$@\"' <<<$\t<<<$ 'a b'<& -"
"xargs sh -c '$0' <<<$\t<<<$ 'a b'<& -"

== typed reasons only: destructive/REJ [r1 r122 r3 r172 r5] -> destructive/REJ [r34 r1 r122 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r122 r3 r172 r5] -> destructive/REJ [r36 r8 r122 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ <<<$   \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ <<<$   \\;"

== typed reasons only: destructive/REJ [r1 r122 r3 r5 r151] -> destructive/REJ [r34 r1 r122 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r122 r3 r5 r151] -> destructive/REJ [r36 r8 r122 r3 r5 r151]
"xargs sh -c '\"$@\"' <<<$ <<<$  "
"xargs sh -c '$0' <<<$ <<<$  "

== typed reasons only: destructive/REJ [r1 r122 r3 r5] -> destructive/REJ [r34 r1 r122 r3 r5]
== proposal reasons only: destructive/REJ [r8 r122 r3 r5] -> destructive/REJ [r36 r8 r122 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ <<<$  "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ <<<$  "
"dash -c '\"$@\"' <<<$ <<<$  "
"dash -c '$0' <<<$ <<<$  "
"sh -c '\"$@\"' <<<$ <<<$  "
"sh -c '$0' <<<$ <<<$  "

== typed reasons only: destructive/REJ [r1 r125 r126 r127 r123 r124 r3 r5] -> destructive/REJ [r34 r1 r125 r126 r127 r123 r124 r3 r5]
== proposal reasons only: destructive/REJ [r8 r128 r126 r127 r123 r124 r3 r5] -> destructive/REJ [r36 r8 r128 r126 r127 r123 r124 r3 r5]
"x=1;  2>f  2>f bash<<<$ -c >&-'sudo -S $x' - "

== typed reasons only: destructive/REJ [r1 r136 r183 r184 r3 r5 r151] -> destructive/REJ [r34 r1 r136 r183 r184 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r140 r183 r184 r3 r5 r151] -> destructive/REJ [r36 r8 r140 r183 r184 r3 r5 r151]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f$\\\t sudo -S true\\\t"
"dash -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"dash -c '$0' 2>f$\\\t sudo -S true\\\t"
"sh -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"sh -c '$0' 2>f$\\\t sudo -S true\\\t"
"xargs sh -c '\"$@\"' 2>f$\\\t sudo -S true\\\t"
"xargs sh -c '$0' 2>f$\\\t sudo -S true\\\t"

== typed reasons only: destructive/REJ [r1 r136 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5 r151] -> destructive/REJ [r1 r34 r136 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r140 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5 r151] -> destructive/REJ [r8 r36 r140 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5 r151]
"xargs sh -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"xargs sh -c '$0' 2>f$_2>f<<<$  nice -n'<<<"

== typed reasons only: destructive/REJ [r1 r136 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5] -> destructive/REJ [r1 r34 r136 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5]
== proposal reasons only: destructive/REJ [r8 r140 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5] -> destructive/REJ [r8 r36 r140 r54 r198 r199 r163 r162 r200 r201 r202 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f$_2>f<<<$  nice -n'<<<"
"dash -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"dash -c '$0' 2>f$_2>f<<<$  nice -n'<<<"
"sh -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<<"
"sh -c '$0' 2>f$_2>f<<<$  nice -n'<<<"

== typed reasons only: destructive/REJ [r1 r136 r54 r198 r199 r163 r162 r200 r201 r271 r3 r172 r5] -> destructive/REJ [r1 r34 r136 r54 r198 r199 r163 r162 r200 r201 r271 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r140 r54 r198 r199 r163 r162 r200 r201 r271 r3 r172 r5] -> destructive/REJ [r8 r36 r140 r54 r198 r199 r163 r162 r200 r201 r271 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f$_2>f<<<$  nice -n'<<< \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f$_2>f<<<$  nice -n'<<< \\;"

== typed reasons only: destructive/REJ [r1 r178 r185 r54 r250 r251 r163 r162 r252 r253 r3 r172 r5] -> destructive/REJ [r1 r34 r178 r185 r54 r250 r251 r163 r162 r252 r253 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r181 r191 r54 r250 r251 r163 r162 r252 r253 r3 r172 r5] -> destructive/REJ [r8 r36 r181 r191 r54 r250 r251 r163 r162 r252 r253 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\  \\;"

== typed reasons only: destructive/REJ [r1 r178 r185 r54 r250 r251 r163 r162 r252 r253 r3 r5 r151] -> destructive/REJ [r1 r34 r178 r185 r54 r250 r251 r163 r162 r252 r253 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r181 r191 r54 r250 r251 r163 r162 r252 r253 r3 r5 r151] -> destructive/REJ [r8 r36 r181 r191 r54 r250 r251 r163 r162 r252 r253 r3 r5 r151]
"xargs sh -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"xargs sh -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "

== typed reasons only: destructive/REJ [r1 r178 r185 r54 r250 r251 r163 r162 r252 r253 r3 r5] -> destructive/REJ [r1 r34 r178 r185 r54 r250 r251 r163 r162 r252 r253 r3 r5]
== proposal reasons only: destructive/REJ [r8 r181 r191 r54 r250 r251 r163 r162 r252 r253 r3 r5] -> destructive/REJ [r8 r36 r181 r191 r54 r250 r251 r163 r162 r252 r253 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"dash -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"dash -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"sh -c '\"$@\"' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "
"sh -c '$0' 2>f\\ 2>f<<<$ \\\t$'a b'\\ "

== typed reasons only: destructive/REJ [r1 r182 r54 r190 r3 r5] -> destructive/REJ [r34 r1 r182 r54 r190 r3 r5]
== proposal reasons only: destructive/REJ [r8 r182 r54 r190 r3 r5] -> destructive/REJ [r36 r8 r182 r54 r190 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  true<<<$  nice -n  <& -<<< "
"dash -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"dash -c '$0'  true<<<$  nice -n  <& -<<< "
"sh -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"sh -c '$0'  true<<<$  nice -n  <& -<<< "
"xargs sh -c '\"$@\"'  true<<<$  nice -n  <& -<<< "
"xargs sh -c '$0'  true<<<$  nice -n  <& -<<< "

== typed reasons only: destructive/REJ [r1 r185 r122 r231 r232 r3 r172 r5] -> destructive/REJ [r34 r1 r185 r122 r231 r232 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r191 r122 r231 r232 r3 r172 r5] -> destructive/REJ [r36 r8 r191 r122 r231 r232 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' ''2>f$\\ <<<$\\\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' ''2>f$\\ <<<$\\\t \\;"

== typed reasons only: destructive/REJ [r1 r185 r122 r231 r232 r3 r5] -> destructive/REJ [r34 r1 r185 r122 r231 r232 r3 r5]
== proposal reasons only: destructive/REJ [r8 r191 r122 r231 r232 r3 r5] -> destructive/REJ [r36 r8 r191 r122 r231 r232 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' ''2>f$\\ <<<$\\\t"
"dash -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"dash -c '$0' ''2>f$\\ <<<$\\\t"
"sh -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"sh -c '$0' ''2>f$\\ <<<$\\\t"
"xargs sh -c '\"$@\"' ''2>f$\\ <<<$\\\t"
"xargs sh -c '$0' ''2>f$\\ <<<$\\\t"

== typed reasons only: destructive/REJ [r1 r185 r136 r54 r186 r187 r188 r189 r190 r3 r5] -> destructive/REJ [r1 r34 r185 r136 r54 r186 r187 r188 r189 r190 r3 r5]
== proposal reasons only: destructive/REJ [r8 r191 r140 r54 r186 r187 r188 r189 r190 r3 r5] -> destructive/REJ [r8 r36 r191 r140 r54 r186 r187 r188 r189 r190 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"dash -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"dash -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"sh -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"sh -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"xargs sh -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "
"xargs sh -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<< "

== typed reasons only: destructive/REJ [r1 r185 r136 r54 r186 r187 r188 r189 r268 r3 r172 r5] -> destructive/REJ [r1 r34 r185 r136 r54 r186 r187 r188 r189 r268 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r191 r140 r54 r186 r187 r188 r189 r268 r3 r172 r5] -> destructive/REJ [r8 r36 r191 r140 r54 r186 r187 r188 r189 r268 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<<  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <& -x\\ y'a b' nice -n<<<$ \tx\\ y<<<  \\;"

== typed reasons only: destructive/REJ [r1 r185 r178 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r172 r5] -> destructive/REJ [r1 r34 r185 r178 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r191 r181 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r172 r5] -> destructive/REJ [r8 r36 r191 r181 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f \\;"

== typed reasons only: destructive/REJ [r1 r185 r178 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5 r151] -> destructive/REJ [r1 r34 r185 r178 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r191 r181 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5 r151] -> destructive/REJ [r8 r36 r191 r181 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5 r151]
"xargs sh -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"xargs sh -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"

== typed reasons only: destructive/REJ [r1 r185 r178 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5] -> destructive/REJ [r1 r34 r185 r178 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5]
== proposal reasons only: destructive/REJ [r8 r191 r181 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5] -> destructive/REJ [r8 r36 r191 r181 r54 r203 r204 r182 r213 r214 r215 r216 r163 r162 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"dash -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"dash -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"sh -c '\"$@\"' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"
"sh -c '$0' 2>f\\ <& -\\\t<<<$ _2>f\\ 2>f"

== typed reasons only: destructive/REJ [r1 r185 r223 r265 r234 r3 r172 r5] -> destructive/REJ [r1 r185 r223 r266 r267 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r191 r228 r265 r234 r3 r172 r5] -> destructive/REJ [r8 r191 r228 r266 r267 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>&1\\\t2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>&1\\\t2>f$ \\;"

== typed reasons only: destructive/REJ [r1 r185 r223 r265 r234 r3 r5 r151] -> destructive/REJ [r1 r185 r223 r266 r267 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r191 r228 r265 r234 r3 r5 r151] -> destructive/REJ [r8 r191 r228 r266 r267 r3 r5 r151]
"xargs sh -c '\"$@\"' 2>&1\\\t2>f$"
"xargs sh -c '$0' 2>&1\\\t2>f$"

== typed reasons only: destructive/REJ [r1 r185 r223 r265 r234 r3 r5] -> destructive/REJ [r1 r185 r223 r266 r267 r3 r5]
== proposal reasons only: destructive/REJ [r8 r191 r228 r265 r234 r3 r5] -> destructive/REJ [r8 r191 r228 r266 r267 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>&1\\\t2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>&1\\\t2>f$"
"dash -c '\"$@\"' 2>&1\\\t2>f$"
"dash -c '$0' 2>&1\\\t2>f$"
"sh -c '\"$@\"' 2>&1\\\t2>f$"
"sh -c '$0' 2>&1\\\t2>f$"

== typed reasons only: destructive/REJ [r1 r2 r122 r3 r172 r5] -> destructive/REJ [r34 r1 r2 r122 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r9 r122 r3 r172 r5] -> destructive/REJ [r36 r8 r9 r122 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x \\;"
"find . -maxdepth 0 -exec sh -c '$0'  <<<$ <<< <<<$ x\\ y \"x \\;"

== typed reasons only: destructive/REJ [r1 r2 r122 r3 r5] -> destructive/REJ [r34 r1 r2 r122 r3 r5]
== proposal reasons only: destructive/REJ [r8 r9 r122 r3 r5] -> destructive/REJ [r36 r8 r9 r122 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  <<<$ <<< <<<$ x\\ y \"x"
"dash -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"dash -c '$0'  <<<$ <<< <<<$ x\\ y \"x"
"sh -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"sh -c '$0'  <<<$ <<< <<<$ x\\ y \"x"
"xargs sh -c '\"$@\"'  <<<$ <<< <<<$ x\\ y \"x"
"xargs sh -c '$0'  <<<$ <<< <<<$ x\\ y \"x"

== typed reasons only: destructive/REJ [r1 r2 r130 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5 r151] -> destructive/REJ [r1 r34 r2 r130 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r9 r132 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5 r151] -> destructive/REJ [r8 r36 r9 r132 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5 r151]
"xargs sh -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"xargs sh -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""

== typed reasons only: destructive/REJ [r1 r2 r130 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5] -> destructive/REJ [r1 r34 r2 r130 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5]
== proposal reasons only: destructive/REJ [r8 r9 r132 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5] -> destructive/REJ [r8 r36 r9 r132 r54 r236 r237 r238 r239 r240 r241 r221 r222 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"dash -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"dash -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"sh -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \""
"sh -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \""

== typed reasons only: destructive/REJ [r1 r2 r130 r54 r236 r237 r238 r239 r240 r241 r272 r273 r3 r172 r5] -> destructive/REJ [r1 r34 r2 r130 r54 r236 r237 r238 r239 r240 r241 r272 r273 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r9 r132 r54 r236 r237 r238 r239 r240 r241 r272 r273 r3 r172 r5] -> destructive/REJ [r8 r36 r9 r132 r54 r236 r237 r238 r239 r240 r241 r272 r273 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>&1<& -<& -2>&1x\\ y<<<$ \" \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>&1<& -<& -2>&1x\\ y<<<$ \" \\;"

== typed reasons only: destructive/REJ [r1 r2 r54 r203 r204 r205 r206 r3 r5] -> destructive/REJ [r34 r1 r2 r54 r203 r204 r205 r206 r3 r5]
== proposal reasons only: destructive/REJ [r8 r9 r54 r203 r204 r205 r206 r3 r5] -> destructive/REJ [r36 r8 r9 r54 r203 r204 r205 r206 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \"\"''<<<$ 2>f\\ <<<$"
"dash -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"dash -c '$0' \"\"''<<<$ 2>f\\ <<<$"
"sh -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"sh -c '$0' \"\"''<<<$ 2>f\\ <<<$"
"xargs sh -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$"
"xargs sh -c '$0' \"\"''<<<$ 2>f\\ <<<$"

== typed reasons only: destructive/REJ [r1 r2 r54 r207 r208 r205 r206 r3 r5] -> destructive/REJ [r34 r1 r2 r54 r207 r208 r205 r206 r3 r5]
== proposal reasons only: destructive/REJ [r8 r9 r54 r207 r208 r205 r206 r3 r5] -> destructive/REJ [r36 r8 r9 r54 r207 r208 r205 r206 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  true<<<$ $2>f$_<<<$ "
"dash -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"dash -c '$0'  true<<<$ $2>f$_<<<$ "
"sh -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"sh -c '$0'  true<<<$ $2>f$_<<<$ "
"xargs sh -c '\"$@\"'  true<<<$ $2>f$_<<<$ "
"xargs sh -c '$0'  true<<<$ $2>f$_<<<$ "

== typed reasons only: destructive/REJ [r1 r2 r54 r246 r247 r248 r249 r3 r5 r151] -> destructive/REJ [r1 r34 r2 r54 r246 r247 r248 r249 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r9 r54 r246 r247 r248 r249 r3 r5 r151] -> destructive/REJ [r8 r36 r9 r54 r246 r247 r248 r249 r3 r5 r151]
"xargs sh -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"xargs sh -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "

== typed reasons only: destructive/REJ [r1 r2 r54 r246 r247 r248 r249 r3 r5] -> destructive/REJ [r1 r34 r2 r54 r246 r247 r248 r249 r3 r5]
== proposal reasons only: destructive/REJ [r8 r9 r54 r246 r247 r248 r249 r3 r5] -> destructive/REJ [r8 r36 r9 r54 r246 r247 r248 r249 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"dash -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"dash -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"sh -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\ "
"sh -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\ "

== typed reasons only: destructive/REJ [r1 r2 r54 r246 r247 r276 r277 r3 r172 r5] -> destructive/REJ [r1 r34 r2 r54 r246 r247 r276 r277 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r9 r54 r246 r247 r276 r277 r3 r172 r5] -> destructive/REJ [r8 r36 r9 r54 r246 r247 r276 r277 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <& -x\\ yx\\ y<<<$ \"<<<\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <& -x\\ yx\\ y<<<$ \"<<<\\  \\;"

== typed reasons only: destructive/REJ [r1 r203 r204 r54 r190 r3 r172 r5] -> destructive/REJ [r34 r1 r203 r204 r54 r190 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r203 r204 r54 r190 r3 r172 r5] -> destructive/REJ [r36 r8 r203 r204 r54 r190 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \"\"''<<<$ 2>f\\ <<<$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' \"\"''<<<$ 2>f\\ <<<$ \\;"

== typed reasons only: destructive/REJ [r1 r207 r208 r54 r190 r3 r172 r5] -> destructive/REJ [r34 r1 r207 r208 r54 r190 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r207 r208 r54 r190 r3 r172 r5] -> destructive/REJ [r36 r8 r207 r208 r54 r190 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  true<<<$ $2>f$_<<<$  \\;"
"find . -maxdepth 0 -exec sh -c '$0'  true<<<$ $2>f$_<<<$  \\;"

== typed reasons only: destructive/REJ [r1 r223 r178 r262 r215 r233 r234 r3 r172 r5] -> destructive/REJ [r34 r1 r223 r178 r263 r264 r233 r234 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r228 r181 r262 r215 r233 r234 r3 r172 r5] -> destructive/REJ [r36 r8 r228 r181 r263 r264 r233 r234 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$ \\;"

== typed reasons only: destructive/REJ [r1 r223 r178 r262 r215 r233 r234 r3 r5 r151] -> destructive/REJ [r34 r1 r223 r178 r263 r264 r233 r234 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r228 r181 r262 r215 r233 r234 r3 r5 r151] -> destructive/REJ [r36 r8 r228 r181 r263 r264 r233 r234 r3 r5 r151]
"xargs sh -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"xargs sh -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"

== typed reasons only: destructive/REJ [r1 r223 r178 r262 r215 r233 r234 r3 r5] -> destructive/REJ [r34 r1 r223 r178 r263 r264 r233 r234 r3 r5]
== proposal reasons only: destructive/REJ [r8 r228 r181 r262 r215 r233 r234 r3 r5] -> destructive/REJ [r36 r8 r228 r181 r263 r264 r233 r234 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"dash -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"dash -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"sh -c '\"$@\"' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"
"sh -c '$0' <<<$  true<<<   nice -n\\\t2>f\\ 2>f$"

== typed reasons only: destructive/REJ [r1 r223 r224 r225 r182 r3 r172 r5] -> destructive/REJ [r1 r223 r226 r227 r182 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r228 r224 r225 r182 r3 r172 r5] -> destructive/REJ [r8 r228 r226 r227 r182 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' _2>fx\\ y<& - \\;"
"find . -maxdepth 0 -exec sh -c '$0' _2>fx\\ y<& - \\;"

== typed reasons only: destructive/REJ [r1 r223 r224 r225 r182 r3 r5 r151] -> destructive/REJ [r1 r223 r226 r227 r182 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r228 r224 r225 r182 r3 r5 r151] -> destructive/REJ [r8 r228 r226 r227 r182 r3 r5 r151]
"xargs sh -c '\"$@\"' _2>fx\\ y<& -"
"xargs sh -c '$0' _2>fx\\ y<& -"

== typed reasons only: destructive/REJ [r1 r223 r224 r225 r182 r3 r5] -> destructive/REJ [r1 r223 r226 r227 r182 r3 r5]
== proposal reasons only: destructive/REJ [r8 r228 r224 r225 r182 r3 r5] -> destructive/REJ [r8 r228 r226 r227 r182 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _2>fx\\ y<& -"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' _2>fx\\ y<& -"
"dash -c '\"$@\"' _2>fx\\ y<& -"
"dash -c '$0' _2>fx\\ y<& -"
"sh -c '\"$@\"' _2>fx\\ y<& -"
"sh -c '$0' _2>fx\\ y<& -"

== typed reasons only: destructive/REJ [r1 r54 r182 r244 r245 r200 r201 r3 r172 r5 r114 r151 r173] -> destructive/REJ [r1 r34 r54 r182 r244 r245 r200 r201 r3 r172 r5 r114 r151 r173]
== proposal reasons only: destructive/REJ [r8 r54 r182 r244 r245 r200 r201 r3 r172 r5 r114 r151 r173] -> destructive/REJ [r8 r36 r54 r182 r244 r245 r200 r201 r3 r172 r5 r114 r151 r173]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$ \\;"

== typed reasons only: destructive/REJ [r1 r54 r182 r244 r245 r200 r201 r3 r5 r114 r151 r173] -> destructive/REJ [r1 r34 r54 r182 r244 r245 r200 r201 r3 r5 r114 r151 r173]
== proposal reasons only: destructive/REJ [r8 r54 r182 r244 r245 r200 r201 r3 r5 r114 r151 r173] -> destructive/REJ [r8 r36 r54 r182 r244 r245 r200 r201 r3 r5 r114 r151 r173]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"
"dash -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"dash -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"
"sh -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"sh -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"
"xargs sh -c '\"$@\"' <& - rm -r x2>f\\ x<<<$  nice -n$"
"xargs sh -c '$0' <& - rm -r x2>f\\ x<<<$  nice -n$"

== typed reasons only: destructive/REJ [r1 r54 r182 r268 r3 r172 r5] -> destructive/REJ [r34 r1 r54 r182 r268 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r54 r182 r268 r3 r172 r5] -> destructive/REJ [r36 r8 r54 r182 r268 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  true<<<$  nice -n  <& -<<<  \\;"
"find . -maxdepth 0 -exec sh -c '$0'  true<<<$  nice -n  <& -<<<  \\;"

== typed reasons only: destructive/REJ [r1 r54 r190 r122 r194 r195 r3 r172 r5] -> destructive/REJ [r1 r34 r54 r190 r122 r194 r195 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r54 r190 r122 r194 r195 r3 r172 r5] -> destructive/REJ [r8 r36 r54 r190 r122 r194 r195 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\  \\;"

== typed reasons only: destructive/REJ [r1 r54 r190 r122 r194 r195 r3 r5] -> destructive/REJ [r1 r34 r54 r190 r122 r194 r195 r3 r5]
== proposal reasons only: destructive/REJ [r8 r54 r190 r122 r194 r195 r3 r5] -> destructive/REJ [r8 r36 r54 r190 r122 r194 r195 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"dash -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"dash -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"sh -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"sh -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"xargs sh -c '\"$@\"' _x2>f\\ <<< <<< <<<$ true2>f\\ "
"xargs sh -c '$0' _x2>f\\ <<< <<< <<<$ true2>f\\ "

== typed reasons only: destructive/REJ [r1 r54 r190 r163 r162 r3 r172 r5] -> destructive/REJ [r1 r34 r54 r190 r163 r162 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r54 r190 r163 r162 r3 r172 r5] -> destructive/REJ [r8 r36 r54 r190 r163 r162 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x\\ y2>f<<< <<<$\tx\\ y\\\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' x\\ y2>f<<< <<<$\tx\\ y\\\t \\;"

== typed reasons only: destructive/REJ [r1 r54 r194 r195 r229 r230 r163 r162 r3 r172 r5 r114] -> destructive/REJ [r1 r34 r54 r194 r195 r229 r230 r163 r162 r3 r172 r5 r114]
== proposal reasons only: destructive/REJ [r8 r54 r194 r195 r229 r230 r163 r162 r3 r172 r5 r114] -> destructive/REJ [r8 r36 r54 r194 r195 r229 r230 r163 r162 r3 r172 r5 r114]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0'  rm -r x2>f\\ <<<$ true true2>f \\;"

== typed reasons only: destructive/REJ [r1 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114 r151 r173] -> destructive/REJ [r1 r34 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114 r151 r173]
== proposal reasons only: destructive/REJ [r8 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114 r151 r173] -> destructive/REJ [r8 r36 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114 r151 r173]
"xargs sh -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"xargs sh -c '$0'  rm -r x2>f\\ <<<$ true true2>f"

== typed reasons only: destructive/REJ [r1 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114] -> destructive/REJ [r1 r34 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114]
== proposal reasons only: destructive/REJ [r8 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114] -> destructive/REJ [r8 r36 r54 r194 r195 r229 r230 r163 r162 r3 r5 r114]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  rm -r x2>f\\ <<<$ true true2>f"
"dash -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"dash -c '$0'  rm -r x2>f\\ <<<$ true true2>f"
"sh -c '\"$@\"'  rm -r x2>f\\ <<<$ true true2>f"
"sh -c '$0'  rm -r x2>f\\ <<<$ true true2>f"

== typed reasons only: destructive/REJ [r1 r54 r196 r197 r126 r127 r3 r172 r5] -> destructive/REJ [r1 r34 r54 r196 r197 r126 r127 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r54 r196 r197 r126 r127 r3 r172 r5] -> destructive/REJ [r8 r36 r54 r196 r197 r126 r127 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>&1 <<<$ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>&1 <<<$ 2>f \\;"

== typed reasons only: destructive/REJ [r1 r54 r196 r197 r126 r127 r3 r5 r151] -> destructive/REJ [r1 r34 r54 r196 r197 r126 r127 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r54 r196 r197 r126 r127 r3 r5 r151] -> destructive/REJ [r8 r36 r54 r196 r197 r126 r127 r3 r5 r151]
"xargs sh -c '\"$@\"' 2>&1 <<<$ 2>f"
"xargs sh -c '$0' 2>&1 <<<$ 2>f"

== typed reasons only: destructive/REJ [r1 r54 r196 r197 r126 r127 r3 r5] -> destructive/REJ [r1 r34 r54 r196 r197 r126 r127 r3 r5]
== proposal reasons only: destructive/REJ [r8 r54 r196 r197 r126 r127 r3 r5] -> destructive/REJ [r8 r36 r54 r196 r197 r126 r127 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' 2>&1 <<<$ 2>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' 2>&1 <<<$ 2>f"
"dash -c '\"$@\"' 2>&1 <<<$ 2>f"
"dash -c '$0' 2>&1 <<<$ 2>f"
"sh -c '\"$@\"' 2>&1 <<<$ 2>f"
"sh -c '$0' 2>&1 <<<$ 2>f"

== typed reasons only: destructive/REJ [r1 r54 r203 r204 r260 r261 r3 r172 r5] -> destructive/REJ [r1 r34 r54 r203 r204 r260 r261 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r54 r203 r204 r260 r261 r3 r172 r5] -> destructive/REJ [r8 r36 r54 r203 r204 r260 r261 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<2>f\\ <<<$  rm -r xx \\;"

== typed reasons only: destructive/REJ [r1 r54 r203 r204 r260 r261 r3 r5] -> destructive/REJ [r1 r34 r54 r203 r204 r260 r261 r3 r5]
== proposal reasons only: destructive/REJ [r8 r54 r203 r204 r260 r261 r3 r5] -> destructive/REJ [r8 r36 r54 r203 r204 r260 r261 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<2>f\\ <<<$  rm -r xx"
"dash -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"dash -c '$0' <<<2>f\\ <<<$  rm -r xx"
"sh -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"sh -c '$0' <<<2>f\\ <<<$  rm -r xx"
"xargs sh -c '\"$@\"' <<<2>f\\ <<<$  rm -r xx"
"xargs sh -c '$0' <<<2>f\\ <<<$  rm -r xx"

== typed reasons only: destructive/REJ [r130 r217 r218 r219 r220 r3 r172 r5] -> destructive/REJ [r34 r130 r217 r218 r219 r220 r3 r172 r5]
== proposal reasons only: destructive/REJ [r132 r217 r218 r219 r220 r3 r172 r5] -> destructive/REJ [r36 r132 r217 r218 r219 r220 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ 2>&12>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ 2>&12>f \\;"

== typed reasons only: destructive/REJ [r130 r217 r218 r219 r220 r3 r5 r151] -> destructive/REJ [r34 r130 r217 r218 r219 r220 r3 r5 r151]
== proposal reasons only: destructive/REJ [r132 r217 r218 r219 r220 r3 r5 r151] -> destructive/REJ [r36 r132 r217 r218 r219 r220 r3 r5 r151]
"xargs sh -c '\"$@\"' <<<$ 2>&12>f"
"xargs sh -c '$0' <<<$ 2>&12>f"

== typed reasons only: destructive/REJ [r130 r217 r218 r219 r220 r3 r5] -> destructive/REJ [r34 r130 r217 r218 r219 r220 r3 r5]
== proposal reasons only: destructive/REJ [r132 r217 r218 r219 r220 r3 r5] -> destructive/REJ [r36 r132 r217 r218 r219 r220 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ 2>&12>f"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ 2>&12>f"
"dash -c '\"$@\"' <<<$ 2>&12>f"
"dash -c '$0' <<<$ 2>&12>f"
"sh -c '\"$@\"' <<<$ 2>&12>f"
"sh -c '$0' <<<$ 2>&12>f"

== typed reasons only: destructive/REJ [r136 r183 r184 r3 r172 r5 r151] -> destructive/REJ [r34 r136 r183 r184 r3 r172 r5 r151]
== proposal reasons only: destructive/REJ [r140 r183 r184 r3 r172 r5 r151] -> destructive/REJ [r36 r140 r183 r184 r3 r172 r5 r151]
"find . -maxdepth 0 -exec sh -c '\"$@\"' 2>f$\\\t sudo -S true\\\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' 2>f$\\\t sudo -S true\\\t \\;"

== typed reasons only: destructive/REJ [r143 r3 r5] -> destructive/REJ [r34 r143 r144 r3 r5]
== proposal reasons only: destructive/REJ [r143 r3 r5] -> destructive/REJ [r36 r143 r144 r3 r5]
"x=1; <& -x bash<<<$ -c 'sudo -S $x'"

== typed reasons only: destructive/REJ [r164 r3 r5] -> destructive/REJ [r34 r164 r165 r3 r5]
== proposal reasons only: destructive/REJ [r164 r3 r5] -> destructive/REJ [r36 r164 r165 r3 r5]
"bash -c 'sudo -S $x' >$ y"
"bash -c >$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' >$ y"
"x=1; bash -c >$ y 'sudo -S $x'"

== typed reasons only: destructive/REJ [r166 r3 r5] -> destructive/REJ [r34 r166 r167 r3 r5]
== proposal reasons only: destructive/REJ [r166 r3 r5] -> destructive/REJ [r36 r166 r167 r3 r5]
"bash -c &>$ y 'sudo -S $x'"
"bash -c 'sudo -S $x' &>$ y"
"x=1; bash -c &>$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' &>$ y"

== typed reasons only: destructive/REJ [r168 r3 r5] -> destructive/REJ [r34 r168 r169 r3 r5]
== proposal reasons only: destructive/REJ [r168 r3 r5] -> destructive/REJ [r36 r168 r169 r3 r5]
"bash -c 'sudo -S $x' 2>$ y"
"bash -c 2>$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' 2>$ y"
"x=1; bash -c 2>$ y 'sudo -S $x'"

== typed reasons only: destructive/REJ [r170 r3 r5] -> destructive/REJ [r34 r170 r171 r3 r5]
== proposal reasons only: destructive/REJ [r170 r3 r5] -> destructive/REJ [r36 r170 r171 r3 r5]
"bash -c 'sudo -S $x' <$ y"
"bash -c <$ y 'sudo -S $x'"
"x=1; bash -c 'sudo -S $x' <$ y"
"x=1; bash -c <$ y 'sudo -S $x'"

== typed reasons only: destructive/REJ [r174 r3 r5] -> destructive/REJ [r34 r174 r175 r3 r5]
== proposal reasons only: destructive/REJ [r174 r3 r5] -> destructive/REJ [r36 r174 r175 r3 r5]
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

== typed reasons only: destructive/REJ [r176 r3 r5 r151] -> destructive/REJ [r34 r176 r177 r3 r5 r151]
== proposal reasons only: destructive/REJ [r176 r3 r5 r151] -> destructive/REJ [r36 r176 r177 r3 r5 r151]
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

== typed reasons only: destructive/REJ [r176 r3 r5] -> destructive/REJ [r34 r176 r177 r3 r5]
== proposal reasons only: destructive/REJ [r176 r3 r5] -> destructive/REJ [r36 r176 r177 r3 r5]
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

== typed reasons only: destructive/REJ [r178 r179 r180 r148 r146 r3 r172 r5] -> destructive/REJ [r34 r178 r179 r180 r148 r146 r3 r172 r5]
== proposal reasons only: destructive/REJ [r181 r179 r180 r148 r146 r3 r172 r5] -> destructive/REJ [r36 r181 r179 r180 r148 r146 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  true\\ 2>f$\\\txx2>&1 \\;"
"find . -maxdepth 0 -exec sh -c '$0'  true\\ 2>f$\\\txx2>&1 \\;"

== typed reasons only: destructive/REJ [r178 r179 r180 r148 r146 r3 r5] -> destructive/REJ [r34 r178 r179 r180 r148 r146 r3 r5]
== proposal reasons only: destructive/REJ [r181 r179 r180 r148 r146 r3 r5] -> destructive/REJ [r36 r181 r179 r180 r148 r146 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  true\\ 2>f$\\\txx2>&1"
"dash -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"dash -c '$0'  true\\ 2>f$\\\txx2>&1"
"sh -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"sh -c '$0'  true\\ 2>f$\\\txx2>&1"
"xargs sh -c '\"$@\"'  true\\ 2>f$\\\txx2>&1"
"xargs sh -c '$0'  true\\ 2>f$\\\txx2>&1"

== typed reasons only: destructive/REJ [r2 r1 r202 r3 r5] -> destructive/REJ [r2 r34 r1 r202 r3 r5]
== proposal reasons only: destructive/REJ [r9 r8 r202 r3 r5] -> destructive/REJ [r9 r36 r8 r202 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x<<<\\ <<<$  nice -n true'<<<"
"dash -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"dash -c '$0' x<<<\\ <<<$  nice -n true'<<<"
"sh -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"sh -c '$0' x<<<\\ <<<$  nice -n true'<<<"
"xargs sh -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<<"
"xargs sh -c '$0' x<<<\\ <<<$  nice -n true'<<<"

== typed reasons only: destructive/REJ [r2 r1 r271 r3 r172 r5] -> destructive/REJ [r2 r34 r1 r271 r3 r172 r5]
== proposal reasons only: destructive/REJ [r9 r8 r271 r3 r172 r5] -> destructive/REJ [r9 r36 r8 r271 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x<<<\\ <<<$  nice -n true'<<< \\;"
"find . -maxdepth 0 -exec sh -c '$0' x<<<\\ <<<$  nice -n true'<<< \\;"

== typed reasons only: destructive/REJ [r2 r1 r54 r194 r195 r221 r222 r3 r5 r151] -> destructive/REJ [r2 r1 r34 r54 r194 r195 r221 r222 r3 r5 r151]
== proposal reasons only: destructive/REJ [r9 r8 r54 r194 r195 r221 r222 r3 r5 r151] -> destructive/REJ [r9 r8 r36 r54 r194 r195 r221 r222 r3 r5 r151]
"xargs sh -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"xargs sh -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""

== typed reasons only: destructive/REJ [r2 r1 r54 r194 r195 r221 r222 r3 r5] -> destructive/REJ [r2 r1 r34 r54 r194 r195 r221 r222 r3 r5]
== proposal reasons only: destructive/REJ [r9 r8 r54 r194 r195 r221 r222 r3 r5] -> destructive/REJ [r9 r8 r36 r54 r194 r195 r221 r222 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"dash -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"dash -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"sh -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""
"sh -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \""

== typed reasons only: destructive/REJ [r2 r1 r54 r194 r195 r272 r273 r3 r172 r5] -> destructive/REJ [r2 r1 r34 r54 r194 r195 r272 r273 r3 r172 r5]
== proposal reasons only: destructive/REJ [r9 r8 r54 r194 r195 r272 r273 r3 r172 r5] -> destructive/REJ [r9 r8 r36 r54 r194 r195 r272 r273 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \" \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ <<<\\ 'a b''a b'x\\ y2>f\\ <<<$ \" \\;"

== typed reasons only: destructive/REJ [r2 r178 r192 r193 r3 r5 r151] -> destructive/REJ [r2 r34 r178 r192 r193 r3 r5 r151]
== proposal reasons only: destructive/REJ [r9 r181 r192 r193 r3 r5 r151] -> destructive/REJ [r9 r36 r181 r192 r193 r3 r5 r151]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"dash -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"dash -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"sh -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"sh -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"xargs sh -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"
"xargs sh -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t"

== typed reasons only: destructive/REJ [r2 r178 r269 r270 r3 r172 r5 r151] -> destructive/REJ [r2 r34 r178 r269 r270 r3 r172 r5 r151]
== proposal reasons only: destructive/REJ [r9 r181 r269 r270 r3 r172 r5 r151] -> destructive/REJ [r9 r36 r181 r269 r270 r3 r172 r5 r151]
"find . -maxdepth 0 -exec sh -c '\"$@\"' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t \\;"
"find . -maxdepth 0 -exec sh -c '$0' $<<<$\\\t2>f\\ \"<<<\\ 2>f\t \\;"

== typed reasons only: destructive/REJ [r2 r223 r254 r255 r3 r5] -> destructive/REJ [r34 r2 r223 r254 r255 r3 r5]
== proposal reasons only: destructive/REJ [r9 r228 r254 r255 r3 r5] -> destructive/REJ [r36 r9 r228 r254 r255 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"
"dash -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"dash -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"
"sh -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"sh -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"
"xargs sh -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<<"
"xargs sh -c '$0' \t nice -n<<<$ nice -n2>f\"x<<<"

== typed reasons only: destructive/REJ [r2 r223 r278 r279 r3 r172 r5] -> destructive/REJ [r34 r2 r223 r278 r279 r3 r172 r5]
== proposal reasons only: destructive/REJ [r9 r228 r278 r279 r3 r172 r5] -> destructive/REJ [r36 r9 r228 r278 r279 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \t nice -n<<<$ nice -n2>f\"x<<< \\;"
"find . -maxdepth 0 -exec sh -c '$0' \t nice -n<<<$ nice -n2>f\"x<<< \\;"

== typed reasons only: destructive/REJ [r2 r242 r243 r3 r5] -> destructive/REJ [r34 r2 r242 r243 r3 r5]
== proposal reasons only: destructive/REJ [r9 r242 r243 r3 r5] -> destructive/REJ [r36 r9 r242 r243 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"dash -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"dash -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"sh -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"sh -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"xargs sh -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"
"xargs sh -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$"

== typed reasons only: destructive/REJ [r2 r274 r275 r3 r172 r5] -> destructive/REJ [r34 r2 r274 r275 r3 r172 r5]
== proposal reasons only: destructive/REJ [r9 r274 r275 r3 r172 r5] -> destructive/REJ [r36 r9 r274 r275 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' ''<<<$  rm -r x'a b'2>f\\ \"2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' ''<<<$  rm -r x'a b'2>f\\ \"2>f$ \\;"

== typed reasons only: destructive/REJ [r49 r3 r172 r5 r114 r151 r173] -> destructive/REJ [r34 r49 r50 r3 r172 r5 r114 r151 r173]
== proposal reasons only: destructive/REJ [r49 r3 r172 r5 r114 r151 r173] -> destructive/REJ [r36 r49 r50 r3 r172 r5 r114 r151 r173]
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

== typed reasons only: destructive/REJ [r49 r3 r172 r5 r114] -> destructive/REJ [r34 r49 r50 r3 r172 r5 r114]
== proposal reasons only: destructive/REJ [r49 r3 r172 r5 r114] -> destructive/REJ [r36 r49 r50 r3 r172 r5 r114]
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

== typed reasons only: destructive/REJ [r49 r3 r5 r114 r151 r173] -> destructive/REJ [r34 r49 r50 r3 r5 r114 r151 r173]
== proposal reasons only: destructive/REJ [r49 r3 r5 r114 r151 r173] -> destructive/REJ [r36 r49 r50 r3 r5 r114 r151 r173]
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

== typed reasons only: destructive/REJ [r49 r3 r5 r114] -> destructive/REJ [r34 r49 r50 r3 r5 r114]
== proposal reasons only: destructive/REJ [r49 r3 r5 r114] -> destructive/REJ [r36 r49 r50 r3 r5 r114]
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

== typed reasons only: destructive/REJ [r5 r71 r3] -> destructive/REJ [r5 r71 r7 r3]
== proposal reasons only: destructive/REJ [r5 r72 r3] -> destructive/REJ [r5 r72 r10 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<'E'\ncat <<F\n`sudo id`\nF\nE"

== typed reasons only: destructive/REJ [r51 r3 r172 r5 r114 r151 r173] -> destructive/REJ [r34 r51 r52 r3 r172 r5 r114 r151 r173]
== proposal reasons only: destructive/REJ [r51 r3 r172 r5 r114 r151 r173] -> destructive/REJ [r36 r51 r52 r3 r172 r5 r114 r151 r173]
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

== typed reasons only: destructive/REJ [r51 r3 r172 r5 r114] -> destructive/REJ [r34 r51 r52 r3 r172 r5 r114]
== proposal reasons only: destructive/REJ [r51 r3 r172 r5 r114] -> destructive/REJ [r36 r51 r52 r3 r172 r5 r114]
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

== typed reasons only: destructive/REJ [r51 r3 r5 r114 r151 r173] -> destructive/REJ [r34 r51 r52 r3 r5 r114 r151 r173]
== proposal reasons only: destructive/REJ [r51 r3 r5 r114 r151 r173] -> destructive/REJ [r36 r51 r52 r3 r5 r114 r151 r173]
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

== typed reasons only: destructive/REJ [r51 r3 r5 r114] -> destructive/REJ [r34 r51 r52 r3 r5 r114]
== proposal reasons only: destructive/REJ [r51 r3 r5 r114] -> destructive/REJ [r36 r51 r52 r3 r5 r114]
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

== typed reasons only: destructive/REJ [r71 r5 r3] -> destructive/REJ [r71 r5 r7 r3]
== proposal reasons only: destructive/REJ [r72 r5 r3] -> destructive/REJ [r72 r5 r10 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'cat <<E\n`sudo id >&3`\nE'"

== typed reasons only: destructive/ok [r1 r2 r3 r151 r5] -> destructive/ok [r34 r1 r2 r3 r151 r5]
== proposal reasons only: destructive/REJ [r8 r9 r3 r151 r5] -> destructive/REJ [r36 r8 r9 r3 r151 r5]
"x=1; bash<<<$ -c( 'sudo -S $x'&& "

== typed reasons only: destructive/ok [r1 r3 r172 r5] -> destructive/ok [r34 r1 r3 r172 r5]
== proposal reasons only: destructive/REJ [r8 r3 r172 r5] -> destructive/REJ [r36 r8 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  true'\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  true'\\  \\;"

== typed reasons only: destructive/ok [r1 r3 r5 r151] -> destructive/ok [r34 r1 r3 r5 r151]
== proposal reasons only: destructive/REJ [r8 r3 r5 r151] -> destructive/REJ [r36 r8 r3 r5 r151]
"xargs sh -c '\"$@\"' <<<$  true'\\ "
"xargs sh -c '$0' <<<$  true'\\ "

== typed reasons only: destructive/ok [r1 r3 r5] -> destructive/ok [r1 r34 r3 r5]
== proposal reasons only: destructive/REJ [r8 r3 r5] -> destructive/REJ [r8 r36 r3 r5]
"x=1; && bash<<<$ -c 'sudo -S $x'"

== typed reasons only: destructive/ok [r1 r3 r5] -> destructive/ok [r1 r7 r3 r5]
== proposal reasons only: destructive/REJ [r8 r3 r5] -> destructive/REJ [r8 r10 r3 r5]
"```bash\n"

== typed reasons only: destructive/ok [r1 r3 r5] -> destructive/ok [r34 r1 r3 r5]
== proposal reasons only: destructive/REJ [r8 r3 r5] -> destructive/REJ [r36 r8 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  true'\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  true'\\ "
"dash -c '\"$@\"' <<<$  true'\\ "
"dash -c '$0' <<<$  true'\\ "
"sh -c '\"$@\"' <<<$  true'\\ "
"sh -c '$0' <<<$  true'\\ "
"x=1; bash<<<$ -c 'sudo -S $x'\\ "

== typed reasons only: destructive/ok [r1 r78 r3 r5] -> destructive/ok [r1 r34 r78 r3 r5]
== proposal reasons only: destructive/REJ [r8 r79 r3 r5] -> destructive/REJ [r8 r36 r79 r3 r5]
"x=1; ( bash<<<$ -c: <<'\u00e9'\ny\n\u00e9\n'sudo -S $x'| "

== typed reasons only: destructive/ok [r2 r3 r172 r5 r151] -> destructive/ok [r34 r2 r3 r172 r5 r151]
== proposal reasons only: destructive/REJ [r9 r3 r172 r5 r151] -> destructive/REJ [r36 r9 r3 r172 r5 r151]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ sudo -S true\"_<& -2>f$ \\;"

== typed reasons only: destructive/ok [r2 r3 r5 r151] -> destructive/ok [r34 r2 r3 r5 r151]
== proposal reasons only: destructive/REJ [r9 r3 r5 r151] -> destructive/REJ [r36 r9 r3 r5 r151]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"

== typed reasons only: destructive/ok [r3 r114] -> destructive/ok [r115 r3 r114]
== proposal stricter: destructive/ok [r3 r114] -> destructive/REJ [r116 r3 r114]
"0<<<w B=2 rm -rf x"

== typed reasons only: destructive/ok [r3 r114] -> destructive/ok [r21 r3 r114]
== proposal stricter: destructive/ok [r3 r114] -> destructive/REJ [r22 r3 r114]
"! ! rm -rf x"

== typed reasons only: destructive/ok [r3 r172 r5 r114 r151 r173] -> destructive/ok [r34 r3 r172 r5 r114 r151 r173]
== proposal stricter: destructive/ok [r3 r172 r5 r114 r151 r173] -> destructive/REJ [r36 r3 r172 r5 r114 r151 r173]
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

== typed reasons only: destructive/ok [r3 r172 r5 r114] -> destructive/ok [r34 r3 r172 r5 r114]
== proposal stricter: destructive/ok [r3 r172 r5 r114] -> destructive/REJ [r36 r3 r172 r5 r114]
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

== typed reasons only: destructive/ok [r3 r172 r5 r151] -> destructive/ok [r34 r3 r172 r5 r151]
== proposal stricter: destructive/ok [r3 r172 r5 r151] -> destructive/REJ [r36 r3 r172 r5 r151]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  sudo -S truex\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  sudo -S truex\\ y \\;"

== typed reasons only: destructive/ok [r3 r172 r5] -> destructive/ok [r34 r3 r172 r5]
== proposal stricter: destructive/ok [r3 r172 r5] -> destructive/REJ [r36 r3 r172 r5]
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

== typed reasons only: destructive/ok [r3 r5 r114 r151 r173] -> destructive/ok [r34 r3 r5 r114 r151 r173]
== proposal stricter: destructive/ok [r3 r5 r114 r151 r173] -> destructive/REJ [r36 r3 r5 r114 r151 r173]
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

== typed reasons only: destructive/ok [r3 r5 r114] -> destructive/ok [r34 r3 r5 r114]
== proposal stricter: destructive/ok [r3 r5 r114] -> destructive/REJ [r36 r3 r5 r114]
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

== typed reasons only: destructive/ok [r3 r5 r151] -> destructive/ok [r34 r3 r5 r151]
== proposal stricter: destructive/ok [r3 r5 r151] -> destructive/REJ [r36 r3 r5 r151]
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

== typed reasons only: destructive/ok [r3 r5] -> destructive/ok [r31 r3 r5]
== proposal stricter: destructive/ok [r3 r5] -> destructive/REJ [r33 r3 r5]
"read -p $p -p LD_PRELOAD answer; /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'true'"
"read -p $p -p LD_PRELOAD answer; /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'true'"

== typed reasons only: destructive/ok [r3 r5] -> destructive/ok [r34 r3 r5]
== proposal stricter: destructive/ok [r3 r5] -> destructive/REJ [r36 r3 r5]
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

== typed reasons only: destructive/ok [r30 r5 r31 r3] -> destructive/ok [r30 r5 r31 r21 r3]
== proposal reasons only: destructive/REJ [r32 r5 r33 r3] -> destructive/REJ [r32 r5 r33 r22 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'coproc true'"

== typed reasons only: destructive/ok [r5 r3] -> destructive/ok [r5 r34 r3]
== proposal stricter: destructive/ok [r5 r3] -> destructive/REJ [r5 r36 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<'E'\n<<<$ sudo true\nE"

== typed reasons only: destructive/ok [r5 r3] -> destructive/ok [r5 r7 r3]
== proposal stricter: destructive/ok [r5 r3] -> destructive/REJ [r5 r10 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'echo ${x#$(sudo id)}'"

== typed reasons only: mutating/REJ [r1 r122 r3] -> mutating/REJ [r34 r1 r122 r3]
== proposal reasons only: mutating/REJ [r8 r122 r3] -> mutating/REJ [r36 r8 r122 r3]
"x=1; <<<$ <<<$ bash! -c 'sudo -S $x' "

== typed reasons only: mutating/REJ [r1 r123 r124 r3] -> mutating/REJ [r34 r1 r123 r124 r3]
== proposal reasons only: mutating/REJ [r8 r123 r124 r3] -> mutating/REJ [r36 r8 r123 r124 r3]
"x=1; <<<$ bash >&--c( 'sudo -S $x'&& "

== typed reasons only: mutating/REJ [r1 r190 r280 r281 r3] -> mutating/REJ [r1 r190 r282 r283 r3]
== proposal reasons only: mutating/REJ [r8 r190 r280 r281 r3] -> mutating/REJ [r8 r190 r282 r283 r3]
"echo x 1<>0"

== typed reasons only: mutating/REJ [r1 r190 r284 r285 r3] -> mutating/REJ [r1 r190 r286 r287 r3]
== proposal reasons only: mutating/REJ [r8 r190 r284 r285 r3] -> mutating/REJ [r8 r190 r286 r287 r3]
"echo x 1<>1"

== typed reasons only: mutating/REJ [r1 r190 r288 r289 r3] -> mutating/REJ [r1 r190 r290 r291 r3]
== proposal reasons only: mutating/REJ [r8 r190 r288 r289 r3] -> mutating/REJ [r8 r190 r290 r291 r3]
"echo x 1<>2"

== typed reasons only: mutating/REJ [r1 r190 r292 r293 r3] -> mutating/REJ [r1 r190 r294 r295 r3]
== proposal reasons only: mutating/REJ [r8 r190 r292 r293 r3] -> mutating/REJ [r8 r190 r294 r295 r3]
"echo x 1<>-"

== typed reasons only: mutating/REJ [r1 r190 r296 r297 r3] -> mutating/REJ [r1 r190 r298 r299 r3]
== proposal reasons only: mutating/REJ [r8 r190 r296 r297 r3] -> mutating/REJ [r8 r190 r298 r299 r3]
"echo x 1<>3"

== typed reasons only: mutating/REJ [r1 r190 r300 r301 r3] -> mutating/REJ [r1 r190 r302 r303 r3]
== proposal reasons only: mutating/REJ [r8 r190 r300 r301 r3] -> mutating/REJ [r8 r190 r302 r303 r3]
"echo x 1<>~/f"

== typed reasons only: mutating/REJ [r1 r190 r304 r305 r3] -> mutating/REJ [r1 r190 r306 r307 r3]
== proposal reasons only: mutating/REJ [r8 r190 r304 r305 r3] -> mutating/REJ [r8 r190 r306 r307 r3]
"echo x 2<>0"

== typed reasons only: mutating/REJ [r1 r190 r308 r309 r3] -> mutating/REJ [r1 r190 r310 r311 r3]
== proposal reasons only: mutating/REJ [r8 r190 r308 r309 r3] -> mutating/REJ [r8 r190 r310 r311 r3]
"echo x 2<>1"

== typed reasons only: mutating/REJ [r1 r190 r312 r313 r3] -> mutating/REJ [r1 r190 r314 r315 r3]
== proposal reasons only: mutating/REJ [r8 r190 r312 r313 r3] -> mutating/REJ [r8 r190 r314 r315 r3]
"echo x 2<>2"

== typed reasons only: mutating/REJ [r1 r190 r316 r317 r3] -> mutating/REJ [r1 r190 r318 r319 r3]
== proposal reasons only: mutating/REJ [r8 r190 r316 r317 r3] -> mutating/REJ [r8 r190 r318 r319 r3]
"echo x 2<>-"

== typed reasons only: mutating/REJ [r1 r190 r320 r321 r3] -> mutating/REJ [r1 r190 r322 r323 r3]
== proposal reasons only: mutating/REJ [r8 r190 r320 r321 r3] -> mutating/REJ [r8 r190 r322 r323 r3]
"echo x 2<>3"

== typed reasons only: mutating/REJ [r1 r190 r324 r325 r3] -> mutating/REJ [r1 r190 r326 r327 r3]
== proposal reasons only: mutating/REJ [r8 r190 r324 r325 r3] -> mutating/REJ [r8 r190 r326 r327 r3]
"echo x 2<>~/f"

== typed reasons only: mutating/REJ [r1 r190 r328 r329 r3] -> mutating/REJ [r1 r190 r330 r331 r3]
== proposal reasons only: mutating/REJ [r8 r190 r328 r329 r3] -> mutating/REJ [r8 r190 r330 r331 r3]
"echo x 3<>0"

== typed reasons only: mutating/REJ [r1 r190 r332 r333 r3] -> mutating/REJ [r1 r190 r334 r335 r3]
== proposal reasons only: mutating/REJ [r8 r190 r332 r333 r3] -> mutating/REJ [r8 r190 r334 r335 r3]
"echo x 3<>1"

== typed reasons only: mutating/REJ [r1 r190 r336 r337 r3] -> mutating/REJ [r1 r190 r338 r339 r3]
== proposal reasons only: mutating/REJ [r8 r190 r336 r337 r3] -> mutating/REJ [r8 r190 r338 r339 r3]
"echo x 3<>2"

== typed reasons only: mutating/REJ [r1 r190 r340 r341 r3] -> mutating/REJ [r1 r190 r342 r343 r3]
== proposal reasons only: mutating/REJ [r8 r190 r340 r341 r3] -> mutating/REJ [r8 r190 r342 r343 r3]
"echo x 3<>-"

== typed reasons only: mutating/REJ [r1 r190 r344 r345 r3] -> mutating/REJ [r1 r190 r346 r347 r3]
== proposal reasons only: mutating/REJ [r8 r190 r344 r345 r3] -> mutating/REJ [r8 r190 r346 r347 r3]
"echo x 3<>3"

== typed reasons only: mutating/REJ [r1 r190 r348 r349 r3] -> mutating/REJ [r1 r190 r350 r351 r3]
== proposal reasons only: mutating/REJ [r8 r190 r348 r349 r3] -> mutating/REJ [r8 r190 r350 r351 r3]
"echo x 3<>~/f"

== typed reasons only: mutating/REJ [r1 r223 r190 r352 r353 r3] -> mutating/REJ [r1 r223 r190 r354 r355 r3]
== proposal reasons only: mutating/REJ [r8 r228 r190 r352 r353 r3] -> mutating/REJ [r8 r228 r190 r354 r355 r3]
"echo x 1111111111111111111111111111111111111111<>0"

== typed reasons only: mutating/REJ [r1 r223 r190 r356 r357 r3] -> mutating/REJ [r1 r223 r190 r358 r359 r3]
== proposal reasons only: mutating/REJ [r8 r228 r190 r356 r357 r3] -> mutating/REJ [r8 r228 r190 r358 r359 r3]
"echo x 1111111111111111111111111111111111111111<>1"

== typed reasons only: mutating/REJ [r1 r223 r190 r360 r361 r3] -> mutating/REJ [r1 r223 r190 r362 r363 r3]
== proposal reasons only: mutating/REJ [r8 r228 r190 r360 r361 r3] -> mutating/REJ [r8 r228 r190 r362 r363 r3]
"echo x 1111111111111111111111111111111111111111<>2"

== typed reasons only: mutating/REJ [r1 r223 r190 r364 r365 r3] -> mutating/REJ [r1 r223 r190 r366 r367 r3]
== proposal reasons only: mutating/REJ [r8 r228 r190 r364 r365 r3] -> mutating/REJ [r8 r228 r190 r366 r367 r3]
"echo x 1111111111111111111111111111111111111111<>-"

== typed reasons only: mutating/REJ [r1 r223 r190 r368 r369 r3] -> mutating/REJ [r1 r223 r190 r370 r371 r3]
== proposal reasons only: mutating/REJ [r8 r228 r190 r368 r369 r3] -> mutating/REJ [r8 r228 r190 r370 r371 r3]
"echo x 1111111111111111111111111111111111111111<>3"

== typed reasons only: mutating/REJ [r1 r223 r190 r372 r373 r3] -> mutating/REJ [r1 r223 r190 r374 r375 r3]
== proposal reasons only: mutating/REJ [r8 r228 r190 r372 r373 r3] -> mutating/REJ [r8 r228 r190 r374 r375 r3]
"echo x 1111111111111111111111111111111111111111<>~/f"

== typed reasons only: mutating/REJ [r1 r31 r54 r152 r153 r154 r3] -> mutating/REJ [r1 r34 r31 r54 r152 r153 r154 r3]
== proposal reasons only: mutating/REJ [r8 r33 r54 r152 r153 r154 r3] -> mutating/REJ [r8 r36 r33 r54 r152 r153 r154 r3]
"x=1; 0<f<<<$ bash - -ctrue 'sudo -S $x'"

== typed reasons only: mutating/REJ [r1 r54 r55 r56 r57] -> mutating/REJ [r1 r34 r54 r55 r56 r57]
== proposal reasons only: mutating/REJ [r8 r54 r55 r56 r57] -> mutating/REJ [r8 r36 r54 r55 r56 r57]
"{} <<<$ _"

== typed reasons only: mutating/REJ [r1 r71 r78 r3] -> mutating/REJ [r1 r71 r78 r7 r3]
== proposal reasons only: mutating/REJ [r8 r72 r79 r3] -> mutating/REJ [r8 r72 r79 r10 r3]
" <<'E'\ncat <<F\n`sudo id`\nF\nE"

== typed reasons only: mutating/REJ [r1 r76 r71 r78 r3] -> mutating/REJ [r1 r76 r71 r78 r7 r3]
== proposal reasons only: mutating/REJ [r8 r77 r72 r79 r3] -> mutating/REJ [r8 r77 r72 r79 r10 r3]
"cat <<$'E'\nuse `make` now\nE"
"cat <<E\"F\"\nuse `make` now\nEF"

== typed reasons only: mutating/REJ [r109 r3] -> mutating/REJ [r34 r109 r110 r3]
== proposal reasons only: mutating/REJ [r109 r3] -> mutating/REJ [r36 r109 r110 r3]
">$ sudo true"

== typed reasons only: mutating/REJ [r135 r136 r137 r138 r3] -> mutating/REJ [r135 r34 r136 r137 r138 r3]
== proposal reasons only: mutating/REJ [r139 r140 r137 r138 r3] -> mutating/REJ [r139 r36 r140 r137 r138 r3]
"x=1; \u00e9 <<<$ bash&>f -c\u000b'sudo -S $x'y=2 "

== typed reasons only: mutating/REJ [r155 r3] -> mutating/REJ [r34 r155 r156 r3]
== proposal reasons only: mutating/REJ [r155 r3] -> mutating/REJ [r36 r155 r156 r3]
"x=1; <<<$ 2>&1bash -c 'sudo -S $x'"

== typed reasons only: mutating/REJ [r63 r31 r64 r65 r3] -> mutating/REJ [r63 r31 r66 r67 r3]
== proposal reasons only: mutating/REJ [r68 r33 r64 r65 r3] -> mutating/REJ [r68 r33 r66 r67 r3]
"echo d 3\\\n>x"

== typed reasons only: mutating/REJ [r71 r3] -> mutating/REJ [r71 r7 r3]
== proposal reasons only: mutating/REJ [r72 r3] -> mutating/REJ [r72 r10 r3]
"cat <<E\n`date`\nE"
"cat <<E\n`echo hi >&3`\nE"
"cat <<E\n`sudo id >&3`\nE"
"cat <<E | wc -l\n`sudo id`\nE"
"echo $(cat <<E\n`sudo id`\nE\n)"
"while read a; do echo $a; done <<E\n`sudo id`\nE"

== typed reasons only: mutating/REJ [r71 r80 r81 r3] -> mutating/REJ [r71 r7 r80 r81 r3]
== proposal reasons only: mutating/REJ [r72 r80 r81 r3] -> mutating/REJ [r72 r10 r80 r81 r3]
"cat <<E > README\nuse `make` now\nE"

== typed reasons only: mutating/REJ [r73 r69 r71 r3] -> mutating/REJ [r73 r69 r71 r7 r3]
== proposal reasons only: mutating/REJ [r74 r70 r72 r3] -> mutating/REJ [r74 r70 r72 r10 r3]
"cat <<-E\n\t`sudo id`\n\tE"

== typed reasons only: mutating/REJ [r73 r69 r76 r71 r3] -> mutating/REJ [r73 r69 r76 r71 r7 r3]
== proposal reasons only: mutating/REJ [r74 r70 r77 r72 r3] -> mutating/REJ [r74 r70 r77 r72 r10 r3]
"cat <<-\\E\n\tuse `make` now\n\tE"

== typed reasons only: mutating/REJ [r76 r71 r3] -> mutating/REJ [r76 r71 r7 r3]
== proposal reasons only: mutating/REJ [r77 r72 r3] -> mutating/REJ [r77 r72 r10 r3]
"cat <<\\E\nuse `make` now\nE"

== typed reasons only: mutating/ok [r1 r2 r3] -> mutating/ok [r1 r2 r7 r21 r3]
== proposal reasons only: mutating/REJ [r8 r9 r3] -> mutating/REJ [r8 r9 r10 r22 r3]
"Run the real ``cli.main``; the REPL it builds (with every keyword ``cli.main``\n    passes, the backend included) reads ``lines`` then ends. Returns (code, out, err)."

== typed reasons only: mutating/ok [r1 r2 r3] -> mutating/ok [r1 r2 r7 r3]
== proposal reasons only: mutating/REJ [r8 r9 r3] -> mutating/REJ [r8 r9 r10 r3]
"Run the real ``cli.main`` with a matching os-release; the REPL it builds gets the\n    recording stub and reads ``lines``. Returns (exit code, stdout of the REPL, stderr,\n    Started, stub)."
"The character-safety policy for proposals and printed text (#144).\n\nEvery vector is fed as a stub response (or typed as a request) through the real ``Repl``\nwith the recording stub backend, so the tests drive the production parser and escape\npath. ``nl_shell`` modules other than ``nl_shell.repl`` are imported inside the tests, so\nthe file still loads (and fails) on a tree without this issue's change. Every non-ASCII\ncharacter in this file is written as a Python escape, never pasted, so the source shows\nexactly what it tests. Expected escapes and reply texts are pinned as literals.\n"
"``PS1``, ``PS2`` and the ``PROMPT_COMMAND`` elements, as the ``declare -p`` lines\n    in an ``H`` text set them (evaluated by a clean bash)."
"``command`` is refused (no PTY write) and the degrade reason code is ``code``."

== typed reasons only: mutating/ok [r1 r3] -> mutating/ok [r1 r34 r3]
== proposal reasons only: mutating/REJ [r8 r3] -> mutating/REJ [r8 r36 r3]
"x=1; ;<<<$ bash -c 'sudo -S $x'"
"x=1; { <<<$ bash\t-c 'sudo -S $x'\\\t"

== typed reasons only: mutating/ok [r1 r3] -> mutating/ok [r1 r7 r21 r3]
== proposal reasons only: mutating/REJ [r8 r3] -> mutating/REJ [r8 r10 r22 r3]
"Run the real ``cli.main`` against ``fake``; the REPL reads ``lines`` then ends.\n\n    Also records the Selection ``cli.main`` got from ``targets.select``, so tests assert\n    the result #12 will read directly, not only through printed text.\n    "

== typed reasons only: mutating/ok [r1 r3] -> mutating/ok [r1 r7 r3]
== proposal reasons only: mutating/REJ [r8 r3] -> mutating/REJ [r8 r10 r3]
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

== typed reasons only: mutating/ok [r1 r57] -> mutating/ok [r1 r34 r57]
== proposal reasons only: mutating/REJ [r8 r57] -> mutating/REJ [r8 r36 r57]
"case $ in a) ls;; esac"

== typed reasons only: mutating/ok [r1 r57] -> mutating/ok [r1 r7 r57]
== proposal reasons only: mutating/REJ [r8 r57] -> mutating/REJ [r8 r10 r57]
" \"$("
"$["
"$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$["
"${"
"${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${"
"```\n"
"``data`` through one filter, in pieces of ``size`` bytes."

== typed reasons only: mutating/ok [r1 r59 r60 r3] -> mutating/ok [r1 r59 r7 r60 r3]
== proposal reasons only: mutating/REJ [r8 r61 r62 r3] -> mutating/REJ [r8 r61 r10 r62 r3]
"echo ${| REPLY=x; }"

== typed reasons only: mutating/ok [r1 r78 r3] -> mutating/ok [r1 r34 r78 r3]
== proposal reasons only: mutating/REJ [r8 r79 r3] -> mutating/REJ [r8 r36 r79 r3]
" <<'E'\n<<<$ sudo true\nE"

== typed reasons only: mutating/ok [r11 r3] -> mutating/ok [r11 r7 r3]
== proposal reasons only: mutating/REJ [r18 r3] -> mutating/REJ [r18 r10 r3]
"cp `which a` `which b`"
"echo `date -u``date -R`"

== typed reasons only: mutating/ok [r112 r57] -> mutating/ok [r34 r112 r57]
== proposal reasons only: mutating/REJ [r113 r57] -> mutating/REJ [r36 r113 r57]
"x=$ ls"
"x=(a $ b)"

== typed reasons only: mutating/ok [r129 r130 r3] -> mutating/ok [r129 r34 r130 r3]
== proposal reasons only: mutating/REJ [r131 r132 r3] -> mutating/REJ [r131 r36 r132 r3]
"x=1; 2>&1<<<$ bash\n-c 'sudo -S $x'"

== typed reasons only: mutating/ok [r2 r3] -> mutating/ok [r34 r2 r3]
== proposal reasons only: mutating/REJ [r9 r3] -> mutating/REJ [r36 r9 r3]
"x=1; <<<$ bash -c 'sudo -S $x'<<<$ "

== typed reasons only: mutating/ok [r30 r31 r3] -> mutating/ok [r30 r31 r21 r3]
== proposal reasons only: mutating/REJ [r32 r33 r3] -> mutating/REJ [r32 r33 r22 r3]
"coproc"
"coproc true"

== typed reasons only: mutating/ok [r3] -> mutating/ok [r115 r3]
== proposal stricter: mutating/ok [r3] -> mutating/REJ [r116 r3]
"x=1; 0<<<y bashx=1; -c 'sudo -S $x'"

== typed reasons only: mutating/ok [r3] -> mutating/ok [r21 r3]
== proposal stricter: mutating/ok [r3] -> mutating/REJ [r22 r3]
"fi"

== typed reasons only: mutating/ok [r3] -> mutating/ok [r31 r3]
== proposal stricter: mutating/ok [r3] -> mutating/REJ [r33 r3]
"read -p $p -p LD_PRELOAD answer"
"read -p $p -p LD_PRELOAD answer; "

== typed reasons only: mutating/ok [r3] -> mutating/ok [r34 r3]
== proposal stricter: mutating/ok [r3] -> mutating/REJ [r36 r3]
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

== typed reasons only: mutating/ok [r3] -> mutating/ok [r7 r3]
== proposal stricter: mutating/ok [r3] -> mutating/REJ [r10 r3]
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

== typed reasons only: mutating/ok [r57] -> mutating/ok [r7 r57]
== proposal stricter: mutating/ok [r57] -> mutating/REJ [r10 r57]
"[[ a =~ ${x:1} ]]"
"[[ a =~ ${x:Y} ]]"

== typed reasons only: mutating/ok [r59 r3] -> mutating/ok [r59 r7 r3]
== proposal reasons only: mutating/REJ [r61 r3] -> mutating/REJ [r61 r10 r3]
"echo ${x:-`sudo id`}"

== typed reasons only: mutating/ok [r69 r3] -> mutating/ok [r69 r7 r3]
== proposal reasons only: mutating/REJ [r70 r3] -> mutating/REJ [r70 r10 r3]
"cat <<-E\n\t$(rm x)\nE"

== typed reasons only: mutating/ok [r73 r2 r3] -> mutating/ok [r34 r73 r2 r3]
== proposal reasons only: mutating/REJ [r74 r9 r3] -> mutating/REJ [r36 r74 r9 r3]
"x=1; <<<$ bash -c-'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"
"x=1; <<<$ bash -c\\ 'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"

== typed reasons only: mutating/ok [r73 r69 r3] -> mutating/ok [r73 r69 r7 r3]
== proposal reasons only: mutating/REJ [r74 r70 r3] -> mutating/REJ [r74 r70 r10 r3]
"cat <<-E\n\t$(date)\n\tE"

== typed reasons only: mutating/ok [r76 r3] -> mutating/ok [r76 r7 r3]
== proposal reasons only: mutating/REJ [r77 r3] -> mutating/REJ [r77 r10 r3]
"cat <<\\E\n$(date)\nE"

== typed reasons only: privileged/REJ [r1 r122 r3 r172 r5 r4 r37 r41] -> privileged/REJ [r1 r34 r122 r3 r172 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r8 r122 r3 r172 r5 r4 r37 r41] -> privileged/REJ [r8 r36 r122 r3 r172 r5 r4 r37 r41]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<<<<$ true\\  sudo -S true \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<<<<$ true\\  sudo -S true \\;"

== typed reasons only: privileged/REJ [r1 r122 r3 r5 r4 r37 r41] -> privileged/REJ [r1 r34 r122 r3 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r8 r122 r3 r5 r4 r37 r41] -> privileged/REJ [r8 r36 r122 r3 r5 r4 r37 r41]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<<<<$ true\\  sudo -S true"
"dash -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"dash -c '$0' <<<<<<$ true\\  sudo -S true"
"sh -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"sh -c '$0' <<<<<<$ true\\  sudo -S true"

== typed reasons only: privileged/REJ [r1 r122 r3 r5 r4 r41] -> privileged/REJ [r1 r34 r122 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r8 r122 r3 r5 r4 r41 r35] -> privileged/REJ [r8 r36 r122 r3 r5 r4 r41 r35]
"xargs sh -c '\"$@\"' <<<<<<$ true\\  sudo -S true"
"xargs sh -c '$0' <<<<<<$ true\\  sudo -S true"

== typed reasons only: privileged/REJ [r1 r44 r45 r14 r4] -> privileged/REJ [r1 r46 r45 r14 r4]
== proposal reasons only: privileged/REJ [r8 r44 r45 r14 r4] -> privileged/REJ [r8 r46 r45 r14 r4]
"{a}<<<y"

== typed reasons only: privileged/REJ [r1 r54 r148 r146 r196 r197 r122 r258 r259 r3 r172 r5 r4 r41] -> privileged/REJ [r1 r34 r54 r148 r146 r196 r197 r122 r258 r259 r3 r172 r5 r4 r41]
== proposal reasons only: privileged/REJ [r8 r54 r148 r146 r196 r197 r122 r258 r259 r3 r172 r5 r4 r41] -> privileged/REJ [r8 r36 r54 r148 r146 r196 r197 r122 r258 r259 r3 r172 r5 r4 r41]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$ \\;"

== typed reasons only: privileged/REJ [r1 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41] -> privileged/REJ [r1 r34 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r8 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41 r35] -> privileged/REJ [r8 r36 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41 r35]
"xargs sh -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"xargs sh -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"

== typed reasons only: privileged/REJ [r1 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41] -> privileged/REJ [r1 r34 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r8 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41] -> privileged/REJ [r8 r36 r54 r148 r146 r196 r197 r122 r258 r259 r3 r5 r4 r41]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"dash -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"dash -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"sh -c '\"$@\"' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"
"sh -c '$0' \\ '' sudo -S true2>&1 true<<<$ 2>f$<<<$"

== typed reasons only: privileged/REJ [r1 r54 r194 r195 r196 r197 r3 r172 r5 r4 r41] -> privileged/REJ [r1 r34 r54 r194 r195 r196 r197 r3 r172 r5 r4 r41]
== proposal reasons only: privileged/REJ [r8 r54 r194 r195 r196 r197 r3 r172 r5 r4 r41] -> privileged/REJ [r8 r36 r54 r194 r195 r196 r197 r3 r172 r5 r4 r41]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true \\;"
"find . -maxdepth 0 -exec sh -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true \\;"

== typed reasons only: privileged/REJ [r1 r54 r194 r195 r196 r197 r3 r5 r4 r41] -> privileged/REJ [r1 r34 r54 r194 r195 r196 r197 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r8 r54 r194 r195 r196 r197 r3 r5 r4 r41 r35] -> privileged/REJ [r8 r36 r54 r194 r195 r196 r197 r3 r5 r4 r41 r35]
"xargs sh -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"xargs sh -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"

== typed reasons only: privileged/REJ [r1 r54 r194 r195 r196 r197 r3 r5 r4 r41] -> privileged/REJ [r1 r34 r54 r194 r195 r196 r197 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r8 r54 r194 r195 r196 r197 r3 r5 r4 r41] -> privileged/REJ [r8 r36 r54 r194 r195 r196 r197 r3 r5 r4 r41]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"dash -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"dash -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"sh -c '\"$@\"' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"
"sh -c '$0' \\ x\\ y2>f\\ <<<$ 2>&1 sudo -S true"

== typed reasons only: privileged/REJ [r121 r44 r3 r5 r4 r41 r42 r43 r14] -> privileged/REJ [r121 r46 r3 r5 r4 r41 r42 r43 r14]
== proposal reasons only: privileged/REJ [r121 r44 r3 r5 r4 r41 r42 r43 r14] -> privileged/REJ [r121 r46 r3 r5 r4 r41 r42 r43 r14]
"x=1; : >'caf\u00e9'; bash -c 'sudo -S $x' {a}<<<y"
"x=1; : >'caf\u00e9'; bash {a}<<<y -c {a}<<<y 'sudo -S $x' {a}<<<y 2>&1; : {a}<<<y"

== typed reasons only: privileged/REJ [r159 r160 r14 r4 r37] -> privileged/REJ [r34 r159 r161 r160 r14 r4 r37]
== proposal reasons only: privileged/REJ [r159 r160 r14 r4 r37] -> privileged/REJ [r36 r159 r161 r160 r14 r4 r37]
"x=1; <<<$ bash -c{a}>f'sudo -S $x'"

== typed reasons only: privileged/REJ [r195 r233 r3 r172 r5 r4 r37 r41 r114] -> privileged/REJ [r34 r194 r195 r233 r234 r3 r172 r5 r4 r37 r41 r114]
== proposal reasons only: privileged/REJ [r195 r233 r3 r172 r5 r4 r37 r41 r235 r114] -> privileged/REJ [r36 r194 r195 r233 r234 r3 r172 r5 r4 r37 r41 r235 r114]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x \\;"

== typed reasons only: privileged/REJ [r195 r233 r3 r5 r4 r37 r41 r114] -> privileged/REJ [r34 r194 r195 r233 r234 r3 r5 r4 r37 r41 r114]
== proposal reasons only: privileged/REJ [r195 r233 r3 r5 r4 r37 r41 r235 r114] -> privileged/REJ [r36 r194 r195 r233 r234 r3 r5 r4 r37 r41 r235 r114]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"dash -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"dash -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"sh -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"sh -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"

== typed reasons only: privileged/REJ [r195 r233 r3 r5 r4 r41 r114 r53 r151 r173] -> privileged/REJ [r34 r194 r195 r233 r234 r3 r5 r4 r41 r114 r53 r151 r173]
== proposal reasons only: privileged/REJ [r195 r233 r3 r5 r4 r41 r35 r235 r114 r53 r151 r173] -> privileged/REJ [r36 r194 r195 r233 r234 r3 r5 r4 r41 r35 r235 r114 r53 r151 r173]
"xargs sh -c '\"$@\"' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"
"xargs sh -c '$0' <<<$ x2>f\\  sudo -S truex\\ y2>f$ rm -r x"

== typed reasons only: privileged/REJ [r2 r1 r94 r95 r3 r96 r14 r4] -> privileged/REJ [r2 r1 r7 r94 r95 r3 r96 r14 r4]
== proposal reasons only: privileged/REJ [r9 r8 r94 r95 r3 r96 r14 r4] -> privileged/REJ [r9 r8 r10 r94 r95 r3 r96 r14 r4]
"Terminal ownership while a command runs (#102), pty-protocol v1 \u00a76.\n\nA real bash (>= 5.1) runs the commands; an ``os.openpty()`` pair stands in for the user's\nreal terminal: nl-shell gets its slave, and the test types on its master and reads from it\nwhat nl-shell mirrors. The terminal module is imported inside each test, so without it\neach test fails on its own. Every wait has a timeout; every session and stand-in terminal\nis closed in teardown. Section letters are the items of #102's success criterion.\n"

== typed reasons only: privileged/REJ [r256 r3 r172 r5 r4 r37 r41] -> privileged/REJ [r34 r256 r257 r3 r172 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r256 r3 r172 r5 r4 r37 r41] -> privileged/REJ [r36 r256 r257 r3 r172 r5 r4 r37 r41]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$ \\;"

== typed reasons only: privileged/REJ [r256 r3 r5 r4 r37 r41] -> privileged/REJ [r34 r256 r257 r3 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r256 r3 r5 r4 r37 r41] -> privileged/REJ [r36 r256 r257 r3 r5 r4 r37 r41]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"dash -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"dash -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"sh -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"sh -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"

== typed reasons only: privileged/REJ [r256 r3 r5 r4 r41] -> privileged/REJ [r34 r256 r257 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r256 r3 r5 r4 r41 r35] -> privileged/REJ [r36 r256 r257 r3 r5 r4 r41 r35]
"xargs sh -c '\"$@\"' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"
"xargs sh -c '$0' x\\ y true'a b'<<<$ x\\ y sudo -S true<<< 2>f$"

== typed reasons only: privileged/REJ [r3 r172 r4 r37 r41] -> privileged/REJ [r34 r3 r172 r4 r37 r41]
== proposal reasons only: privileged/REJ [r3 r172 r4 r37 r41] -> privileged/REJ [r36 r3 r172 r4 r37 r41]
"find . -exec echo {} <<<$ _ + sudo -S true \\;"

== typed reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41 r151] -> privileged/REJ [r34 r3 r172 r5 r4 r37 r41 r151]
== proposal reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41 r151] -> privileged/REJ [r36 r3 r172 r5 r4 r37 r41 r151]
"find . -maxdepth 0 -exec sh -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true \\;"
"find . -maxdepth 0 -exec sh -c '$0' \t<<<$  nice -nx\\ y sudo -S true \\;"

== typed reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41] -> privileged/REJ [r34 r3 r172 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41 r235] -> privileged/REJ [r36 r3 r172 r5 r4 r37 r41 r235]
"find . -maxdepth 0 -exec sh -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b' \\;"
"find . -maxdepth 0 -exec sh -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b' \\;"

== typed reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41] -> privileged/REJ [r34 r3 r172 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41 r35] -> privileged/REJ [r36 r3 r172 r5 r4 r37 r41 r35]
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

== typed reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41] -> privileged/REJ [r34 r3 r172 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r3 r172 r5 r4 r37 r41] -> privileged/REJ [r36 r3 r172 r5 r4 r37 r41]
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

== typed reasons only: privileged/REJ [r3 r4 r37] -> privileged/REJ [r34 r38 r3 r4 r37]
== proposal reasons only: privileged/REJ [r3 r4 r37] -> privileged/REJ [r36 r38 r3 r4 r37]
"man <<<$ -P sudo <&2"

== typed reasons only: privileged/REJ [r3 r5 r4 r37 r41 r151] -> privileged/REJ [r34 r3 r5 r4 r37 r41 r151]
== proposal reasons only: privileged/REJ [r3 r5 r4 r37 r41 r151] -> privileged/REJ [r36 r3 r5 r4 r37 r41 r151]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' \t<<<$  nice -nx\\ y sudo -S true"
"dash -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"dash -c '$0' \t<<<$  nice -nx\\ y sudo -S true"
"sh -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"sh -c '$0' \t<<<$  nice -nx\\ y sudo -S true"

== typed reasons only: privileged/REJ [r3 r5 r4 r37 r41] -> privileged/REJ [r34 r3 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r3 r5 r4 r37 r41 r235] -> privileged/REJ [r36 r3 r5 r4 r37 r41 r235]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"dash -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"dash -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"sh -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"sh -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"

== typed reasons only: privileged/REJ [r3 r5 r4 r37 r41] -> privileged/REJ [r34 r3 r5 r4 r37 r41]
== proposal reasons only: privileged/REJ [r3 r5 r4 r37 r41] -> privileged/REJ [r36 r3 r5 r4 r37 r41]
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

== typed reasons only: privileged/REJ [r3 r5 r4 r41 r151] -> privileged/REJ [r34 r3 r5 r4 r41 r151]
== proposal reasons only: privileged/REJ [r3 r5 r4 r41 r35 r151] -> privileged/REJ [r36 r3 r5 r4 r41 r35 r151]
"xargs sh -c '\"$@\"' \t<<<$  nice -nx\\ y sudo -S true"
"xargs sh -c '$0' \t<<<$  nice -nx\\ y sudo -S true"

== typed reasons only: privileged/REJ [r3 r5 r4 r41] -> privileged/REJ [r34 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r3 r5 r4 r41 r35 r235] -> privileged/REJ [r36 r3 r5 r4 r41 r35 r235]
"xargs sh -c '\"$@\"'  sudo -S true<<<$  rm -r x<<<$ $'a b'"
"xargs sh -c '$0'  sudo -S true<<<$  rm -r x<<<$ $'a b'"

== typed reasons only: privileged/REJ [r3 r5 r4 r41] -> privileged/REJ [r34 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r3 r5 r4 r41 r35] -> privileged/REJ [r36 r3 r5 r4 r41 r35]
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

== typed reasons only: privileged/REJ [r4 r37 r41 r3] -> privileged/REJ [r34 r4 r37 r41 r3]
== proposal reasons only: privileged/REJ [r4 r37 r41 r3] -> privileged/REJ [r36 r4 r37 r41 r3]
" <<<$ _ sudo -S true"

== typed reasons only: privileged/REJ [r44 r3 r5 r4 r41 r42 r43 r14] -> privileged/REJ [r46 r3 r5 r4 r41 r42 r43 r14]
== proposal reasons only: privileged/REJ [r44 r3 r5 r4 r41 r42 r43 r14] -> privileged/REJ [r46 r3 r5 r4 r41 r42 r43 r14]
"bash -c 'sudo -S $x' {a}<<<y"
"bash {a}<<<y -c {a}<<<y 'sudo -S $x' {a}<<<y 2>&1; : {a}<<<y"
"x=1; bash -c 'sudo -S $x' {a}<<<y"
"x=1; bash {a}<<<y -c {a}<<<y 'sudo -S $x' {a}<<<y 2>&1; : {a}<<<y"

== typed reasons only: privileged/REJ [r48 r14 r4 r37] -> privileged/REJ [r34 r48 r14 r4 r37]
== proposal reasons only: privileged/REJ [r48 r14 r4 r37] -> privileged/REJ [r36 r48 r14 r4 r37]
"<<<$ _ {cmd}"
"<<<x$\\  _ {cmd}"

== typed reasons only: privileged/REJ [r49 r3 r172 r5 r4 r41] -> privileged/REJ [r34 r49 r50 r3 r172 r5 r4 r41]
== proposal reasons only: privileged/REJ [r49 r3 r172 r5 r4 r41 r35] -> privileged/REJ [r36 r49 r50 r3 r172 r5 r4 r41 r35]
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

== typed reasons only: privileged/REJ [r49 r3 r172 r5 r4 r41] -> privileged/REJ [r34 r49 r50 r3 r172 r5 r4 r41]
== proposal reasons only: privileged/REJ [r49 r3 r172 r5 r4 r41] -> privileged/REJ [r36 r49 r50 r3 r172 r5 r4 r41]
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

== typed reasons only: privileged/REJ [r49 r3 r5 r4 r41] -> privileged/REJ [r34 r49 r50 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r49 r3 r5 r4 r41 r35] -> privileged/REJ [r36 r49 r50 r3 r5 r4 r41 r35]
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

== typed reasons only: privileged/REJ [r49 r3 r5 r4 r41] -> privileged/REJ [r34 r49 r50 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r49 r3 r5 r4 r41] -> privileged/REJ [r36 r49 r50 r3 r5 r4 r41]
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

== typed reasons only: privileged/REJ [r49 r48 r14 r4] -> privileged/REJ [r34 r49 r50 r48 r14 r4]
== proposal reasons only: privileged/REJ [r49 r48 r14 r4] -> privileged/REJ [r36 r49 r50 r48 r14 r4]
">/dev/null$\\  _ {cmd}"

== typed reasons only: privileged/REJ [r5 r3 r37 r4] -> privileged/REJ [r5 r34 r3 r37 r4]
== proposal reasons only: privileged/REJ [r5 r3 r37 r4 r35] -> privileged/REJ [r5 r36 r3 r37 r4 r35]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'xargs <<<$ -a f sudo ls'"

== typed reasons only: privileged/REJ [r5 r3 r37 r4] -> privileged/REJ [r5 r34 r38 r3 r37 r4]
== proposal reasons only: privileged/REJ [r5 r3 r37 r4] -> privileged/REJ [r5 r36 r38 r3 r37 r4]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'man <<<$ -P sudo <&2'"

== typed reasons only: privileged/REJ [r51 r3 r172 r5 r4 r41] -> privileged/REJ [r34 r51 r52 r3 r172 r5 r4 r41]
== proposal reasons only: privileged/REJ [r51 r3 r172 r5 r4 r41 r35] -> privileged/REJ [r36 r51 r52 r3 r172 r5 r4 r41 r35]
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

== typed reasons only: privileged/REJ [r51 r3 r172 r5 r4 r41] -> privileged/REJ [r34 r51 r52 r3 r172 r5 r4 r41]
== proposal reasons only: privileged/REJ [r51 r3 r172 r5 r4 r41] -> privileged/REJ [r36 r51 r52 r3 r172 r5 r4 r41]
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

== typed reasons only: privileged/REJ [r51 r3 r5 r4 r41] -> privileged/REJ [r34 r51 r52 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r51 r3 r5 r4 r41 r35] -> privileged/REJ [r36 r51 r52 r3 r5 r4 r41 r35]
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

== typed reasons only: privileged/REJ [r51 r3 r5 r4 r41] -> privileged/REJ [r34 r51 r52 r3 r5 r4 r41]
== proposal reasons only: privileged/REJ [r51 r3 r5 r4 r41] -> privileged/REJ [r36 r51 r52 r3 r5 r4 r41]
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

== typed reasons only: privileged/REJ [r51 r48 r14 r4] -> privileged/REJ [r34 r51 r52 r48 r14 r4]
== proposal reasons only: privileged/REJ [r51 r48 r14 r4] -> privileged/REJ [r36 r51 r52 r48 r14 r4]
"2>/dev/null$\\  _ {cmd}"

== typed reasons only: privileged/ok [r1 r11 r12 r3 r104 r14 r4] -> privileged/ok [r1 r11 r7 r12 r3 r104 r14 r4]
== proposal reasons only: privileged/REJ [r8 r18 r19 r3 r104 r14 r4] -> privileged/REJ [r8 r18 r10 r19 r3 r104 r14 r4]
"The HTTP client to the local model server (``nl_shell.teacher_client``).\n\nEvery test talks to a fake OpenAI-compatible server built on the standard library\n(``socketserver`` + ``http.server``), on ``127.0.0.1`` port 0 or on a Unix socket in a\nshort temporary directory: no network, model or GPU. The fake writes raw bytes, so a test\ncontrols the status line, the headers and the pace of the body exactly.\n\nThe nl_shell modules are imported inside the tests and fixtures, never at module level:\nthe C4 gate re-runs this file with the production change reverted, and a module-level\nimport of the new client would stop the file from loading instead of failing its tests.\n\nThe TLS leg captures the ``ssl.SSLContext`` the client uses by wrapping\n``ssl.create_default_context`` with ``monkeypatch`` (the client builds its context with\nthat function for each https request).\n"

== typed reasons only: privileged/ok [r1 r11 r12 r3 r29 r14 r4] -> privileged/ok [r1 r11 r7 r12 r3 r29 r14 r4]
== proposal reasons only: privileged/REJ [r8 r18 r19 r3 r29 r14 r4] -> privileged/REJ [r8 r18 r10 r19 r3 r29 r14 r4]
"A ``CommandResult`` as ``Session.run`` builds it from the D record and snapshot.\n\n    ``state`` shapes the snapshot after the command, ``before`` (a dict of the same keys)\n    the one before it; by default the shell had no functions or aliases before."

== typed reasons only: privileged/ok [r1 r11 r12 r3 r87 r14 r4 r88] -> privileged/ok [r1 r11 r7 r12 r3 r87 r14 r4 r88]
== proposal reasons only: privileged/REJ [r8 r18 r19 r3 r87 r14 r4 r88] -> privileged/REJ [r8 r18 r10 r19 r3 r87 r14 r4 r88]
"``$PATH`` holding only fake ``ls``, ``git``, ``find``, ``watch``, ``who``,\n    ``free``, ``sort`` and ``grep``, so routing does not depend on what the host has\n    installed. Returns the directory."

== typed reasons only: privileged/ok [r1 r11 r12 r99 r14 r4 r3 r100] -> privileged/ok [r1 r11 r7 r12 r99 r14 r4 r3 r100]
== proposal reasons only: privileged/REJ [r8 r18 r19 r99 r14 r4 r3 r100] -> privileged/REJ [r8 r18 r10 r19 r99 r14 r4 r3 r100]
"Run ``action`` in a thread after ``delay`` seconds; ``join`` is bounded."

== typed reasons only: privileged/ok [r1 r11 r2 r12 r3 r106 r14 r4 r107 r85 r5 r108] -> privileged/ok [r1 r11 r2 r7 r12 r3 r106 r14 r4 r107 r85 r5 r108]
== proposal reasons only: privileged/REJ [r8 r18 r9 r19 r3 r106 r14 r4 r107 r85 r5 r108] -> privileged/REJ [r8 r18 r9 r10 r19 r3 r106 r14 r4 r107 r85 r5 r108]
"Which model endpoint a session uses, and the wiring of the client into ``cli.main``.\n\nADR-0003 and ADR-0020 \u00a73: by default nl-shell talks only to\n``$XDG_RUNTIME_DIR/nl-shell/model.sock`` over ``AF_UNIX`` and opens no TCP connection. Any\nother endpoint, loopback TCP included, needs ``--dev-teacher`` for that session; a\n``teacher_url`` in ``config.toml`` without the flag is refused. The request deadline is\n``[model] timeout_s`` (ADR-0018 \u00a77, ADR-0020 \u00a75).\n\nEvery fake model server here is built on the standard library, on ``127.0.0.1`` port 0 or\non a Unix socket in a short temporary directory: no network, model or GPU. Every test that\ntouches the default socket sets ``XDG_RUNTIME_DIR`` itself (``tests/conftest.py`` does not\nisolate it), and every server thread is shut down in teardown.\n\n``nl_shell.teacher_client`` and ``nl_shell.prompts`` are imported inside the tests, never\nat module level: the C4 gate re-runs this file with the production change reverted, and a\nmodule-level import of ``select_endpoint`` would stop the file from loading instead of\nfailing its tests.\n"

== typed reasons only: privileged/ok [r1 r11 r2 r12 r97 r14 r4 r3 r98] -> privileged/ok [r1 r11 r2 r7 r12 r97 r14 r4 r3 r98]
== proposal reasons only: privileged/REJ [r8 r18 r9 r19 r97 r14 r4 r3 r98] -> privileged/REJ [r8 r18 r9 r10 r19 r97 r14 r4 r3 r98]
"An ``os.openpty()`` pair as the real terminal. ``fd`` (the slave) is what nl-shell\n    gets; the test types on the master, and a thread keeps reading the master into\n    ``output`` (what reached the screen), as a real terminal would."

== typed reasons only: privileged/ok [r1 r11 r2 r3 r92 r14 r4 r93] -> privileged/ok [r1 r11 r2 r7 r3 r92 r14 r4 r93]
== proposal reasons only: privileged/REJ [r8 r18 r9 r3 r92 r14 r4 r93] -> privileged/REJ [r8 r18 r9 r10 r3 r92 r14 r4 r93]
"``command`` degrades the session at its own snapshot (or its own E), with reason\n    ``code``; returns the SessionDegraded it raised."

== typed reasons only: privileged/ok [r1 r12 r101 r14 r4 r3] -> privileged/ok [r1 r7 r12 r101 r14 r4 r3]
== proposal reasons only: privileged/REJ [r8 r19 r101 r14 r4 r3] -> privileged/REJ [r8 r10 r19 r101 r14 r4 r3]
"Run ``command`` on the stand-in terminal; its result and what the terminal got."

== typed reasons only: privileged/ok [r1 r12 r3 r40 r14 r4] -> privileged/ok [r1 r7 r12 r3 r40 r14 r4]
== proposal reasons only: privileged/REJ [r8 r19 r3 r40 r14 r4] -> privileged/REJ [r8 r10 r19 r3 r40 r14 r4]
"For each script, the arguments of each call of ``name``. One real bash runs them all,\n    with ``name`` as a function that writes them down and with no program to find."

== typed reasons only: privileged/ok [r1 r12 r58 r14 r4 r3] -> privileged/ok [r1 r7 r12 r58 r14 r4 r3]
== proposal reasons only: privileged/REJ [r8 r19 r58 r14 r4 r3] -> privileged/REJ [r8 r10 r19 r58 r14 r4 r3]
"``$PATH`` holding only fake ``ls``, ``git`` and ``find``, so routing does not\n    depend on what the host has installed. Returns the directory."

== typed reasons only: privileged/ok [r1 r2 r11 r12 r3 r102 r14 r4 r103] -> privileged/ok [r1 r2 r11 r7 r12 r3 r102 r14 r4 r103]
== proposal reasons only: privileged/REJ [r8 r9 r18 r19 r3 r102 r14 r4 r103] -> privileged/REJ [r8 r9 r18 r10 r19 r3 r102 r14 r4 r103]
"OS targets: target.toml loading, os-release reading and start-up selection (#92).\n\nEvery case uses a fake os-release file and a fake targets directory under ``tmp_path``, so\nthe result never depends on the host OS. Start-up is driven through the real ``cli.main``,\nwith ``Repl.interactive`` replaced by a ``Repl`` reading scripted lines (as\n``tests/test_repl.py`` does). The modules this issue adds are imported inside the tests,\nnever at module level, so the file still loads (and fails) on a tree without them.\n"

== typed reasons only: privileged/ok [r1 r2 r11 r12 r3 r13 r14 r4 r15 r16 r17] -> privileged/ok [r1 r2 r11 r7 r12 r3 r13 r14 r4 r15 r16 r17]
== proposal reasons only: privileged/REJ [r8 r9 r18 r19 r3 r13 r14 r4 r15 r16 r17] -> privileged/REJ [r8 r9 r18 r10 r19 r3 r13 r14 r4 r15 r16 r17]
"Prompts YAML, `:context`, the strict proposal/v1 parser and the recording stub (#143).\n\nNatural-language input and `@request` are driven through the real ``Repl`` with the\nrecording stub backend; start-up is driven through the real ``cli.main``. The modules this\nissue adds are imported inside the tests, never at module level, so the file still loads\n(and fails) on a tree without them. Reply texts are pinned as literals.\n\nThe `:context` text form is rebuilt here, independently of the module's serializer, from\nthe brief's Design: each message is ``\"--- \" + role + \" ---\\n\" + escape(content)``, joined\nwith LF, no trailing LF; ``escape`` writes hidden characters as ``\\xHH`` / ``\\uHHHH`` /\n``\\UHHHHHHHH`` (lowercase) and a backslash as ``\\\\``.\n"

== typed reasons only: privileged/ok [r1 r2 r11 r12 r3 r28 r14 r4] -> privileged/ok [r1 r2 r11 r7 r12 r3 r28 r14 r4]
== proposal reasons only: privileged/REJ [r8 r9 r18 r19 r3 r28 r14 r4] -> privileged/REJ [r8 r9 r18 r10 r19 r3 r28 r14 r4]
"Failure classes by exit code (#155, child of #62).\n\nEvery result is a real ``session.CommandResult`` built directly, with a snapshot whose\n``$PATH`` is a temporary folder the test controls, and the package lookup is a fake, so\nnothing here depends on the host's package data or programs. No test runs sudo, su,\npkexec, doas, run0, machinectl or bash, or any failing command. ``nl_shell.failure_classes``,\n``nl_shell.session`` and ``nl_shell.pty_protocol`` are imported inside the tests, never at\nmodule level, so the file still loads (and fails) on a tree without the classifier.\nEvery non-ASCII or control character is written as a Python escape.\n"

== typed reasons only: privileged/ok [r1 r2 r12 r105 r14 r4 r3] -> privileged/ok [r1 r2 r7 r12 r105 r14 r4 r3]
== proposal reasons only: privileged/REJ [r8 r9 r19 r105 r14 r4 r3] -> privileged/REJ [r8 r9 r10 r19 r105 r14 r4 r3]
"Run ``make_and_call``; it must raise a BackendError. Returns (error, seconds)."

== typed reasons only: privileged/ok [r1 r2 r12 r3 r86 r14 r4] -> privileged/ok [r1 r2 r7 r12 r3 r86 r14 r4]
== proposal reasons only: privileged/REJ [r8 r9 r19 r3 r86 r14 r4] -> privileged/REJ [r8 r9 r10 r19 r3 r86 r14 r4]
"The quarantined reader (#61; ADR-0017, spec docs/design/specs/reader-schema/v1.md).\n\nDriven by ``RecordingStub`` and injected lookups: no model, no dpkg, no systemd. Each test\nimports ``nl_shell.reader`` itself (``reader()``), so on a tree without the module every\ntest fails on its own instead of the file failing to import.\n"

== typed reasons only: privileged/ok [r1 r2 r3 r4 r5 r6] -> privileged/ok [r1 r2 r7 r3 r4 r5 r6]
== proposal reasons only: privileged/REJ [r8 r9 r3 r4 r5 r6] -> privileged/REJ [r8 r9 r10 r3 r4 r5 r6]
"Test isolation for the whole suite (#73).\n\nEvery test runs with a temporary HOME, history file and XDG directories, and with guard\nscripts ahead of the real `sudo`, `su`, `pkexec` and `doas` on PATH. A test can therefore\nnever write the developer's ~/.bash_history or reach their live sudo \u2014 whether it runs on\na laptop, in CI, or inside a PDCA gate.\n\nTests that genuinely need a real environment declare it with a marker and only run when\nthe environment variable says that environment is available:\n\n    marker   runs only when             typical use\n    sudo     NL_SHELL_TEST_VM=1         real sudo-rs, in the throwaway reference VM\n    vm       NL_SHELL_TEST_VM=1         anything else that must run in the reference VM\n    gpu      NL_SHELL_TEST_GPU=1        model inference or training on a GPU\n    teacher  NL_SHELL_TEST_TEACHER=1    calls to the teacher endpoint\n    reference_host  NL_SHELL_TEST_REFERENCE_HOST=1\n                                        audit of the installed help and packages on the\n                                        Ubuntu 26.04 reference host\n\nA `sudo`-marked test also gets the real PATH back, since it is in the VM by definition.\n"

== typed reasons only: privileged/ok [r1 r23 r11 r2 r12 r3 r24 r14 r4 r25 r26] -> privileged/ok [r1 r23 r11 r2 r7 r12 r3 r24 r14 r4 r25 r26]
== proposal reasons only: privileged/REJ [r8 r27 r18 r9 r19 r3 r24 r14 r4 r25 r26] -> privileged/REJ [r8 r27 r18 r9 r10 r19 r3 r24 r14 r4 r25 r26]
"The target's ``[command_provider]`` and the package lookup over it (child of #62).\n\nThe loader rows write a fake target folder under ``tmp_path``. The reader rows build a\nSQLite file under ``tmp_path`` with the same two tables as the shipped target's data,\n``commands(command, pkgID)`` and ``packages(pkgID, name)``, so they never depend on the\nhost's package data; only the last test reads the host's file and is skipped without it.\nThe modules under test are imported inside the tests, so the file still loads (and fails)\non a tree without them.\n"

== typed reasons only: privileged/ok [r1 r3 r39 r14 r4] -> privileged/ok [r1 r7 r3 r39 r14 r4]
== proposal reasons only: privileged/REJ [r8 r3 r39 r14 r4] -> privileged/REJ [r8 r10 r3 r39 r14 r4]
"Decision B\u2032 (spec ``policy-gate/v1`` \u00a74.1): facts added to the unreadable-code floor."

== typed reasons only: privileged/ok [r1 r3 r43 r14 r4 r53] -> privileged/ok [r1 r7 r3 r43 r14 r4 r53]
== proposal reasons only: privileged/REJ [r8 r3 r43 r14 r4 r53] -> privileged/REJ [r8 r10 r3 r43 r14 r4 r53]
"xargs {shell} -c '\"$@\"' \"${{a[@]}}\" true"

== typed reasons only: privileged/ok [r11 r1 r12 r85 r89 r14 r4 r90 r91 r3] -> privileged/ok [r11 r1 r7 r12 r85 r89 r14 r4 r90 r91 r3]
== proposal reasons only: privileged/REJ [r18 r8 r19 r85 r89 r14 r4 r90 r91 r3] -> privileged/REJ [r18 r8 r10 r19 r85 r89 r14 r4 r90 r91 r3]
"``session.run(command)`` with no timeout, in a thread the test bounds by ``limit``.\n    Returns the result or the exception ``run`` raised."

== typed reasons only: privileged/ok [r11 r82 r14 r4 r3] -> privileged/ok [r11 r7 r82 r14 r4 r3]
== proposal reasons only: privileged/REJ [r18 r82 r14 r4 r3] -> privileged/REJ [r18 r10 r82 r14 r4 r3]
"echo `id` `sudo id`"

== typed reasons only: privileged/ok [r111 r14 r4] -> privileged/ok [r34 r111 r14 r4]
== proposal reasons only: privileged/REJ [r111 r14 r4] -> privileged/REJ [r36 r111 r14 r4]
"$ ls"

== typed reasons only: privileged/ok [r20 r14 r4] -> privileged/ok [r21 r20 r14 r4]
== proposal reasons only: privileged/REJ [r20 r14 r4] -> privileged/REJ [r22 r20 r14 r4]
"}"

== typed reasons only: privileged/ok [r3 r4] -> privileged/ok [r21 r3 r4]
== proposal reasons only: privileged/REJ [r3 r4] -> privileged/REJ [r22 r3 r4]
"time ! sudo id"

== typed reasons only: privileged/ok [r3 r4] -> privileged/ok [r34 r3 r4]
== proposal reasons only: privileged/REJ [r3 r4 r35] -> privileged/REJ [r36 r3 r4 r35]
"xargs <<<$ -a f sudo ls"

== typed reasons only: privileged/ok [r30 r31 r3 r4] -> privileged/ok [r30 r31 r21 r3 r4]
== proposal reasons only: privileged/REJ [r32 r33 r3 r4] -> privileged/REJ [r32 r33 r22 r3 r4]
"coproc sudo tee /x"

== typed reasons only: privileged/ok [r4 r3] -> privileged/ok [r7 r4 r3]
== proposal stricter: privileged/ok [r4 r3] -> privileged/REJ [r10 r4 r3]
"echo \"$USER $(sudo id)\""

== typed reasons only: privileged/ok [r47 r14 r4] -> privileged/ok [r34 r47 r14 r4]
== proposal reasons only: privileged/REJ [r47 r14 r4] -> privileged/REJ [r36 r47 r14 r4]
"$ y"
"$ y 'sudo -S $x'"

== typed reasons only: session-altering/REJ [r71 r75 r3] -> session-altering/REJ [r71 r7 r75 r3]
== proposal reasons only: session-altering/REJ [r72 r75 r3] -> session-altering/REJ [r72 r10 r75 r3]
"f() { cat <<E\n`sudo id`\nE\n}"

== typed reasons only: session-altering/ok [r75 r3] -> session-altering/ok [r7 r75 r3]
== proposal stricter: session-altering/ok [r75 r3] -> session-altering/REJ [r10 r75 r3]
"f() { echo ${x#$(sudo id)}; }"

== typed reasons only: session-altering/ok [r85 r3] -> session-altering/ok [r7 r85 r3]
== proposal stricter: session-altering/ok [r85 r3] -> session-altering/REJ [r10 r85 r3]
"command word is not a literal: id` `sudo"

== typed stricter: destructive/ok [r127 r3 r172 r5] -> destructive/REJ [r34 r126 r127 r3 r172 r5]
== proposal stricter: destructive/ok [r127 r3 r172 r5] -> destructive/REJ [r36 r126 r127 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' '' _<<<$ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ x true_<<< 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' '' _<<<$ 2>f \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ x true_<<< 2>f \\;"

== typed stricter: destructive/ok [r127 r3 r5] -> destructive/REJ [r34 r126 r127 r3 r5]
== proposal stricter: destructive/ok [r127 r3 r5] -> destructive/REJ [r36 r126 r127 r3 r5]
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

== typed stricter: destructive/ok [r145 r146 r3 r5] -> destructive/REJ [r34 r147 r145 r148 r146 r3 r5]
== proposal stricter: destructive/ok [r145 r146 r3 r5] -> destructive/REJ [r36 r147 r145 r148 r146 r3 r5]
"x=1; 0<<<y bash<<<$ -c>'\u00e9 b' 'sudo -S $x'2>&1"

== typed stricter: destructive/ok [r209 r210 r3 r172 r5] -> destructive/REJ [r34 r211 r209 r212 r210 r3 r172 r5]
== proposal stricter: destructive/ok [r209 r210 r3 r172 r5] -> destructive/REJ [r36 r211 r209 r212 r210 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y \\;"

== typed stricter: destructive/ok [r209 r210 r3 r5] -> destructive/REJ [r34 r211 r209 r212 r210 r3 r5]
== proposal stricter: destructive/ok [r209 r210 r3 r5] -> destructive/REJ [r36 r211 r209 r212 r210 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"dash -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"dash -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"sh -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"sh -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"xargs sh -c '\"$@\"' x<<<$ 2>f\\ ''2>f\\ x\\ y"
"xargs sh -c '$0' x<<<$ 2>f\\ ''2>f\\ x\\ y"

== typed stricter: mutating/ok [r127 r3] -> mutating/REJ [r34 r126 r127 r3]
== proposal stricter: mutating/ok [r127 r3] -> mutating/REJ [r36 r126 r127 r3]
"x=1; <<<$ bash -c 'sudo -S $x' 2>f "

== typed stricter: mutating/ok [r133 r3] -> mutating/REJ [r34 r134 r133 r3]
== proposal stricter: mutating/ok [r133 r3] -> mutating/REJ [r36 r134 r133 r3]
"x=1; <<<$ bash2>&1-c 'sudo -S $x'"

== typed stricter: mutating/ok [r141 r3] -> mutating/REJ [r34 r142 r141 r3]
== proposal stricter: mutating/ok [r141 r3] -> mutating/REJ [r36 r142 r141 r3]
"x=1; <<<$ bashtrue -c>\u00e9'sudo -S $x'y=a\\ b "

== typed stricter: mutating/ok [r145 r3] -> mutating/REJ [r34 r147 r145 r3]
== proposal stricter: mutating/ok [r145 r3] -> mutating/REJ [r36 r147 r145 r3]
"x=1; <<<$ \\ bash>'\u00e9 b' -c\u00e9 'sudo -S $x'\u00e9 "

== typed stricter: mutating/ok [r149 r3] -> mutating/REJ [r34 r150 r149 r3]
== proposal stricter: mutating/ok [r149 r3] -> mutating/REJ [r36 r150 r149 r3]
"x=1; >a\\ bbash<<<$ -c 'sudo -S $x'-"

== typed stricter: mutating/ok [r157 r3] -> mutating/REJ [r34 r158 r157 r3]
== proposal stricter: mutating/ok [r157 r3] -> mutating/REJ [r36 r158 r157 r3]
"x=1; <<<$ bash: >'\u00e9'; -c 'sudo -S $x'"

== typed stricter: mutating/ok [r162 r3] -> mutating/REJ [r34 r163 r162 r3]
== proposal stricter: mutating/ok [r162 r3] -> mutating/REJ [r36 r163 r162 r3]
"x=1; <<<$ bash -c 'sudo -S $x'{a}>f"

== typed stricter: mutating/ok [r3] -> destructive/ok [r117 r118 r119 r3 r114]
== proposal stricter: mutating/ok [r3] -> destructive/REJ [r120 r118 r119 r3 r114]
"A=(x)y >/dev/null B=1 rm -rf x"

== typed stricter: mutating/ok [r3] -> destructive/ok [r34 r5 r3]
== proposal stricter: mutating/ok [r3] -> destructive/REJ [r36 r5 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<<<$ sudo true'"

== typed stricter: mutating/ok [r3] -> destructive/ok [r7 r5 r3]
== proposal stricter: mutating/ok [r3] -> destructive/REJ [r10 r5 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'echo ${x#$(sudo id)}'"
~~~~

### B -> C (the typed rule): 892 changed inputs

~~~~text

== typed stricter: destructive/ok [r1 r34 r3 r5] -> destructive/REJ [r1 r34 r3 r5]
"x=1; && bash<<<$ -c 'sudo -S $x'"

== typed stricter: destructive/ok [r1 r34 r78 r3 r5] -> destructive/REJ [r1 r34 r78 r3 r5]
"x=1; ( bash<<<$ -c: <<'\u00e9'\ny\n\u00e9\n'sudo -S $x'| "

== typed stricter: destructive/ok [r1 r7 r3 r5] -> destructive/REJ [r1 r7 r3 r5]
"```bash\n"

== typed stricter: destructive/ok [r34 r1 r2 r3 r151 r5] -> destructive/REJ [r34 r1 r2 r3 r151 r5]
"x=1; bash<<<$ -c( 'sudo -S $x'&& "

== typed stricter: destructive/ok [r34 r1 r3 r172 r5] -> destructive/REJ [r34 r1 r3 r172 r5]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  true'\\  \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  true'\\  \\;"

== typed stricter: destructive/ok [r34 r1 r3 r5 r151] -> destructive/REJ [r34 r1 r3 r5 r151]
"xargs sh -c '\"$@\"' <<<$  true'\\ "
"xargs sh -c '$0' <<<$  true'\\ "

== typed stricter: destructive/ok [r34 r1 r3 r5] -> destructive/REJ [r34 r1 r3 r5]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$  true'\\ "
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$  true'\\ "
"dash -c '\"$@\"' <<<$  true'\\ "
"dash -c '$0' <<<$  true'\\ "
"sh -c '\"$@\"' <<<$  true'\\ "
"sh -c '$0' <<<$  true'\\ "
"x=1; bash<<<$ -c 'sudo -S $x'\\ "

== typed stricter: destructive/ok [r34 r2 r3 r172 r5 r151] -> destructive/REJ [r34 r2 r3 r172 r5 r151]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$ \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$ sudo -S true\"_<& -2>f$ \\;"

== typed stricter: destructive/ok [r34 r2 r3 r5 r151] -> destructive/REJ [r34 r2 r3 r5 r151]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"dash -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '\"$@\"' <<<$ sudo -S true\"_<& -2>f$"
"xargs sh -c '$0' <<<$ sudo -S true\"_<& -2>f$"

== typed stricter: destructive/ok [r34 r3 r172 r5 r114 r151 r173] -> destructive/REJ [r34 r3 r172 r5 r114 r151 r173]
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

== typed stricter: destructive/ok [r34 r3 r172 r5 r114] -> destructive/REJ [r34 r3 r172 r5 r114]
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

== typed stricter: destructive/ok [r34 r3 r172 r5 r151] -> destructive/REJ [r34 r3 r172 r5 r151]
"find . -maxdepth 0 -exec sh -c '\"$@\"' <<<$  sudo -S truex\\ y \\;"
"find . -maxdepth 0 -exec sh -c '$0' <<<$  sudo -S truex\\ y \\;"

== typed stricter: destructive/ok [r34 r3 r172 r5] -> destructive/REJ [r34 r3 r172 r5]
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

== typed stricter: destructive/ok [r34 r3 r5 r114 r151 r173] -> destructive/REJ [r34 r3 r5 r114 r151 r173]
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

== typed stricter: destructive/ok [r34 r3 r5 r114] -> destructive/REJ [r34 r3 r5 r114]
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

== typed stricter: destructive/ok [r34 r3 r5 r151] -> destructive/REJ [r34 r3 r5 r151]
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

== typed stricter: destructive/ok [r34 r3 r5] -> destructive/REJ [r34 r3 r5]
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

== typed stricter: destructive/ok [r34 r5 r3] -> destructive/REJ [r34 r5 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<<<$ sudo true'"

== typed stricter: destructive/ok [r5 r34 r3] -> destructive/REJ [r5 r34 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<'E'\n<<<$ sudo true\nE"

== typed stricter: destructive/ok [r5 r7 r3] -> destructive/REJ [r5 r7 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<< 'echo ${x#$(sudo id)}'"

== typed stricter: destructive/ok [r7 r5 r3] -> destructive/REJ [r7 r5 r3]
"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'echo ${x#$(sudo id)}'"

== typed stricter: mutating/ok [r1 r2 r7 r21 r3] -> mutating/REJ [r1 r2 r7 r21 r3]
"Run the real ``cli.main``; the REPL it builds (with every keyword ``cli.main``\n    passes, the backend included) reads ``lines`` then ends. Returns (code, out, err)."

== typed stricter: mutating/ok [r1 r2 r7 r3] -> mutating/REJ [r1 r2 r7 r3]
"Run the real ``cli.main`` with a matching os-release; the REPL it builds gets the\n    recording stub and reads ``lines``. Returns (exit code, stdout of the REPL, stderr,\n    Started, stub)."
"The character-safety policy for proposals and printed text (#144).\n\nEvery vector is fed as a stub response (or typed as a request) through the real ``Repl``\nwith the recording stub backend, so the tests drive the production parser and escape\npath. ``nl_shell`` modules other than ``nl_shell.repl`` are imported inside the tests, so\nthe file still loads (and fails) on a tree without this issue's change. Every non-ASCII\ncharacter in this file is written as a Python escape, never pasted, so the source shows\nexactly what it tests. Expected escapes and reply texts are pinned as literals.\n"
"``PS1``, ``PS2`` and the ``PROMPT_COMMAND`` elements, as the ``declare -p`` lines\n    in an ``H`` text set them (evaluated by a clean bash)."
"``command`` is refused (no PTY write) and the degrade reason code is ``code``."

== typed stricter: mutating/ok [r1 r34 r3] -> mutating/REJ [r1 r34 r3]
"x=1; ;<<<$ bash -c 'sudo -S $x'"
"x=1; { <<<$ bash\t-c 'sudo -S $x'\\\t"

== typed stricter: mutating/ok [r1 r34 r57] -> mutating/REJ [r1 r34 r57]
"case $ in a) ls;; esac"

== typed stricter: mutating/ok [r1 r34 r78 r3] -> mutating/REJ [r1 r34 r78 r3]
" <<'E'\n<<<$ sudo true\nE"

== typed stricter: mutating/ok [r1 r59 r7 r60 r3] -> mutating/REJ [r1 r59 r7 r60 r3]
"echo ${| REPLY=x; }"

== typed stricter: mutating/ok [r1 r7 r21 r3] -> mutating/REJ [r1 r7 r21 r3]
"Run the real ``cli.main`` against ``fake``; the REPL reads ``lines`` then ends.\n\n    Also records the Selection ``cli.main`` got from ``targets.select``, so tests assert\n    the result #12 will read directly, not only through printed text.\n    "

== typed stricter: mutating/ok [r1 r7 r3] -> mutating/REJ [r1 r7 r3]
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

== typed stricter: mutating/ok [r1 r7 r57] -> mutating/REJ [r1 r7 r57]
" \"$("
"$["
"$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$[$["
"${"
"${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${${"
"```\n"
"``data`` through one filter, in pieces of ``size`` bytes."

== typed stricter: mutating/ok [r11 r7 r3] -> mutating/REJ [r11 r7 r3]
"cp `which a` `which b`"
"echo `date -u``date -R`"

== typed stricter: mutating/ok [r129 r34 r130 r3] -> mutating/REJ [r129 r34 r130 r3]
"x=1; 2>&1<<<$ bash\n-c 'sudo -S $x'"

== typed stricter: mutating/ok [r34 r112 r57] -> mutating/REJ [r34 r112 r57]
"x=$ ls"
"x=(a $ b)"

== typed stricter: mutating/ok [r34 r2 r3] -> mutating/REJ [r34 r2 r3]
"x=1; <<<$ bash -c 'sudo -S $x'<<<$ "

== typed stricter: mutating/ok [r34 r3] -> mutating/REJ [r34 r3]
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

== typed stricter: mutating/ok [r34 r73 r2 r3] -> mutating/REJ [r34 r73 r2 r3]
"x=1; <<<$ bash -c-'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"
"x=1; <<<$ bash -c\\ 'sudo -S $x': <<'\u00e9'\ny\n\u00e9\n"

== typed stricter: mutating/ok [r59 r7 r3] -> mutating/REJ [r59 r7 r3]
"echo ${x:-`sudo id`}"

== typed stricter: mutating/ok [r69 r7 r3] -> mutating/REJ [r69 r7 r3]
"cat <<-E\n\t$(rm x)\nE"

== typed stricter: mutating/ok [r7 r3] -> mutating/REJ [r7 r3]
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

== typed stricter: mutating/ok [r7 r57] -> mutating/REJ [r7 r57]
"[[ a =~ ${x:1} ]]"
"[[ a =~ ${x:Y} ]]"

== typed stricter: mutating/ok [r73 r69 r7 r3] -> mutating/REJ [r73 r69 r7 r3]
"cat <<-E\n\t$(date)\n\tE"

== typed stricter: mutating/ok [r76 r7 r3] -> mutating/REJ [r76 r7 r3]
"cat <<\\E\n$(date)\nE"

== typed stricter: privileged/ok [r1 r11 r2 r7 r12 r3 r106 r14 r4 r107 r85 r5 r108] -> privileged/REJ [r1 r11 r2 r7 r12 r3 r106 r14 r4 r107 r85 r5 r108]
"Which model endpoint a session uses, and the wiring of the client into ``cli.main``.\n\nADR-0003 and ADR-0020 \u00a73: by default nl-shell talks only to\n``$XDG_RUNTIME_DIR/nl-shell/model.sock`` over ``AF_UNIX`` and opens no TCP connection. Any\nother endpoint, loopback TCP included, needs ``--dev-teacher`` for that session; a\n``teacher_url`` in ``config.toml`` without the flag is refused. The request deadline is\n``[model] timeout_s`` (ADR-0018 \u00a77, ADR-0020 \u00a75).\n\nEvery fake model server here is built on the standard library, on ``127.0.0.1`` port 0 or\non a Unix socket in a short temporary directory: no network, model or GPU. Every test that\ntouches the default socket sets ``XDG_RUNTIME_DIR`` itself (``tests/conftest.py`` does not\nisolate it), and every server thread is shut down in teardown.\n\n``nl_shell.teacher_client`` and ``nl_shell.prompts`` are imported inside the tests, never\nat module level: the C4 gate re-runs this file with the production change reverted, and a\nmodule-level import of ``select_endpoint`` would stop the file from loading instead of\nfailing its tests.\n"

== typed stricter: privileged/ok [r1 r11 r2 r7 r12 r97 r14 r4 r3 r98] -> privileged/REJ [r1 r11 r2 r7 r12 r97 r14 r4 r3 r98]
"An ``os.openpty()`` pair as the real terminal. ``fd`` (the slave) is what nl-shell\n    gets; the test types on the master, and a thread keeps reading the master into\n    ``output`` (what reached the screen), as a real terminal would."

== typed stricter: privileged/ok [r1 r11 r2 r7 r3 r92 r14 r4 r93] -> privileged/REJ [r1 r11 r2 r7 r3 r92 r14 r4 r93]
"``command`` degrades the session at its own snapshot (or its own E), with reason\n    ``code``; returns the SessionDegraded it raised."

== typed stricter: privileged/ok [r1 r11 r7 r12 r3 r104 r14 r4] -> privileged/REJ [r1 r11 r7 r12 r3 r104 r14 r4]
"The HTTP client to the local model server (``nl_shell.teacher_client``).\n\nEvery test talks to a fake OpenAI-compatible server built on the standard library\n(``socketserver`` + ``http.server``), on ``127.0.0.1`` port 0 or on a Unix socket in a\nshort temporary directory: no network, model or GPU. The fake writes raw bytes, so a test\ncontrols the status line, the headers and the pace of the body exactly.\n\nThe nl_shell modules are imported inside the tests and fixtures, never at module level:\nthe C4 gate re-runs this file with the production change reverted, and a module-level\nimport of the new client would stop the file from loading instead of failing its tests.\n\nThe TLS leg captures the ``ssl.SSLContext`` the client uses by wrapping\n``ssl.create_default_context`` with ``monkeypatch`` (the client builds its context with\nthat function for each https request).\n"

== typed stricter: privileged/ok [r1 r11 r7 r12 r3 r29 r14 r4] -> privileged/REJ [r1 r11 r7 r12 r3 r29 r14 r4]
"A ``CommandResult`` as ``Session.run`` builds it from the D record and snapshot.\n\n    ``state`` shapes the snapshot after the command, ``before`` (a dict of the same keys)\n    the one before it; by default the shell had no functions or aliases before."

== typed stricter: privileged/ok [r1 r11 r7 r12 r3 r87 r14 r4 r88] -> privileged/REJ [r1 r11 r7 r12 r3 r87 r14 r4 r88]
"``$PATH`` holding only fake ``ls``, ``git``, ``find``, ``watch``, ``who``,\n    ``free``, ``sort`` and ``grep``, so routing does not depend on what the host has\n    installed. Returns the directory."

== typed stricter: privileged/ok [r1 r11 r7 r12 r99 r14 r4 r3 r100] -> privileged/REJ [r1 r11 r7 r12 r99 r14 r4 r3 r100]
"Run ``action`` in a thread after ``delay`` seconds; ``join`` is bounded."

== typed stricter: privileged/ok [r1 r2 r11 r7 r12 r3 r102 r14 r4 r103] -> privileged/REJ [r1 r2 r11 r7 r12 r3 r102 r14 r4 r103]
"OS targets: target.toml loading, os-release reading and start-up selection (#92).\n\nEvery case uses a fake os-release file and a fake targets directory under ``tmp_path``, so\nthe result never depends on the host OS. Start-up is driven through the real ``cli.main``,\nwith ``Repl.interactive`` replaced by a ``Repl`` reading scripted lines (as\n``tests/test_repl.py`` does). The modules this issue adds are imported inside the tests,\nnever at module level, so the file still loads (and fails) on a tree without them.\n"

== typed stricter: privileged/ok [r1 r2 r11 r7 r12 r3 r13 r14 r4 r15 r16 r17] -> privileged/REJ [r1 r2 r11 r7 r12 r3 r13 r14 r4 r15 r16 r17]
"Prompts YAML, `:context`, the strict proposal/v1 parser and the recording stub (#143).\n\nNatural-language input and `@request` are driven through the real ``Repl`` with the\nrecording stub backend; start-up is driven through the real ``cli.main``. The modules this\nissue adds are imported inside the tests, never at module level, so the file still loads\n(and fails) on a tree without them. Reply texts are pinned as literals.\n\nThe `:context` text form is rebuilt here, independently of the module's serializer, from\nthe brief's Design: each message is ``\"--- \" + role + \" ---\\n\" + escape(content)``, joined\nwith LF, no trailing LF; ``escape`` writes hidden characters as ``\\xHH`` / ``\\uHHHH`` /\n``\\UHHHHHHHH`` (lowercase) and a backslash as ``\\\\``.\n"

== typed stricter: privileged/ok [r1 r2 r11 r7 r12 r3 r28 r14 r4] -> privileged/REJ [r1 r2 r11 r7 r12 r3 r28 r14 r4]
"Failure classes by exit code (#155, child of #62).\n\nEvery result is a real ``session.CommandResult`` built directly, with a snapshot whose\n``$PATH`` is a temporary folder the test controls, and the package lookup is a fake, so\nnothing here depends on the host's package data or programs. No test runs sudo, su,\npkexec, doas, run0, machinectl or bash, or any failing command. ``nl_shell.failure_classes``,\n``nl_shell.session`` and ``nl_shell.pty_protocol`` are imported inside the tests, never at\nmodule level, so the file still loads (and fails) on a tree without the classifier.\nEvery non-ASCII or control character is written as a Python escape.\n"

== typed stricter: privileged/ok [r1 r2 r7 r12 r105 r14 r4 r3] -> privileged/REJ [r1 r2 r7 r12 r105 r14 r4 r3]
"Run ``make_and_call``; it must raise a BackendError. Returns (error, seconds)."

== typed stricter: privileged/ok [r1 r2 r7 r12 r3 r86 r14 r4] -> privileged/REJ [r1 r2 r7 r12 r3 r86 r14 r4]
"The quarantined reader (#61; ADR-0017, spec docs/design/specs/reader-schema/v1.md).\n\nDriven by ``RecordingStub`` and injected lookups: no model, no dpkg, no systemd. Each test\nimports ``nl_shell.reader`` itself (``reader()``), so on a tree without the module every\ntest fails on its own instead of the file failing to import.\n"

== typed stricter: privileged/ok [r1 r2 r7 r3 r4 r5 r6] -> privileged/REJ [r1 r2 r7 r3 r4 r5 r6]
"Test isolation for the whole suite (#73).\n\nEvery test runs with a temporary HOME, history file and XDG directories, and with guard\nscripts ahead of the real `sudo`, `su`, `pkexec` and `doas` on PATH. A test can therefore\nnever write the developer's ~/.bash_history or reach their live sudo \u2014 whether it runs on\na laptop, in CI, or inside a PDCA gate.\n\nTests that genuinely need a real environment declare it with a marker and only run when\nthe environment variable says that environment is available:\n\n    marker   runs only when             typical use\n    sudo     NL_SHELL_TEST_VM=1         real sudo-rs, in the throwaway reference VM\n    vm       NL_SHELL_TEST_VM=1         anything else that must run in the reference VM\n    gpu      NL_SHELL_TEST_GPU=1        model inference or training on a GPU\n    teacher  NL_SHELL_TEST_TEACHER=1    calls to the teacher endpoint\n    reference_host  NL_SHELL_TEST_REFERENCE_HOST=1\n                                        audit of the installed help and packages on the\n                                        Ubuntu 26.04 reference host\n\nA `sudo`-marked test also gets the real PATH back, since it is in the VM by definition.\n"

== typed stricter: privileged/ok [r1 r23 r11 r2 r7 r12 r3 r24 r14 r4 r25 r26] -> privileged/REJ [r1 r23 r11 r2 r7 r12 r3 r24 r14 r4 r25 r26]
"The target's ``[command_provider]`` and the package lookup over it (child of #62).\n\nThe loader rows write a fake target folder under ``tmp_path``. The reader rows build a\nSQLite file under ``tmp_path`` with the same two tables as the shipped target's data,\n``commands(command, pkgID)`` and ``packages(pkgID, name)``, so they never depend on the\nhost's package data; only the last test reads the host's file and is skipped without it.\nThe modules under test are imported inside the tests, so the file still loads (and fails)\non a tree without them.\n"

== typed stricter: privileged/ok [r1 r7 r12 r101 r14 r4 r3] -> privileged/REJ [r1 r7 r12 r101 r14 r4 r3]
"Run ``command`` on the stand-in terminal; its result and what the terminal got."

== typed stricter: privileged/ok [r1 r7 r12 r3 r40 r14 r4] -> privileged/REJ [r1 r7 r12 r3 r40 r14 r4]
"For each script, the arguments of each call of ``name``. One real bash runs them all,\n    with ``name`` as a function that writes them down and with no program to find."

== typed stricter: privileged/ok [r1 r7 r12 r58 r14 r4 r3] -> privileged/REJ [r1 r7 r12 r58 r14 r4 r3]
"``$PATH`` holding only fake ``ls``, ``git`` and ``find``, so routing does not\n    depend on what the host has installed. Returns the directory."

== typed stricter: privileged/ok [r1 r7 r3 r39 r14 r4] -> privileged/REJ [r1 r7 r3 r39 r14 r4]
"Decision B\u2032 (spec ``policy-gate/v1`` \u00a74.1): facts added to the unreadable-code floor."

== typed stricter: privileged/ok [r1 r7 r3 r43 r14 r4 r53] -> privileged/REJ [r1 r7 r3 r43 r14 r4 r53]
"xargs {shell} -c '\"$@\"' \"${{a[@]}}\" true"

== typed stricter: privileged/ok [r11 r1 r7 r12 r85 r89 r14 r4 r90 r91 r3] -> privileged/REJ [r11 r1 r7 r12 r85 r89 r14 r4 r90 r91 r3]
"``session.run(command)`` with no timeout, in a thread the test bounds by ``limit``.\n    Returns the result or the exception ``run`` raised."

== typed stricter: privileged/ok [r11 r7 r82 r14 r4 r3] -> privileged/REJ [r11 r7 r82 r14 r4 r3]
"echo `id` `sudo id`"

== typed stricter: privileged/ok [r34 r111 r14 r4] -> privileged/REJ [r34 r111 r14 r4]
"$ ls"

== typed stricter: privileged/ok [r34 r3 r4] -> privileged/REJ [r34 r3 r4]
"xargs <<<$ -a f sudo ls"

== typed stricter: privileged/ok [r34 r47 r14 r4] -> privileged/REJ [r34 r47 r14 r4]
"$ y"
"$ y 'sudo -S $x'"

== typed stricter: privileged/ok [r7 r4 r3] -> privileged/REJ [r7 r4 r3]
"echo \"$USER $(sudo id)\""

== typed stricter: session-altering/ok [r7 r75 r3] -> session-altering/REJ [r7 r75 r3]
"f() { echo ${x#$(sudo id)}; }"

== typed stricter: session-altering/ok [r7 r85 r3] -> session-altering/REJ [r7 r85 r3]
"command word is not a literal: id` `sudo"
~~~~
