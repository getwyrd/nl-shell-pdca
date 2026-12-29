# Brief — issue 321 / bashwalker-0-3-0-typed-hidden-expansion

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `1e4b52d`, which already has #212 and #213.
> Every sample is inert text passed to the classifier; nothing here is executed.

- **Slug:** bashwalker-0-3-0-typed-hidden-expansion
- **Defect:** The gate's pinned walker, bashwalker 0.2.1, misses some commands that bash runs. For ``echo ${x#$(sudo id)}`` and `<<<$ sudo true` the gate answers `mutating`, not rejected, for proposals and typed input alike, and no reason mentions a parse problem or `sudo`. bashwalker 0.3.0 reports both forms. With 0.3.0 and no other change, proposals are rejected, but typed input is only marked "unparseable", stays `mutating`, and can be confirmed with a plain `y`. The shipped CLI does not run commands yet, so what is wrong today is the verdict, not an execution.
- **Success criterion:** With bashwalker 0.3.0 installed, `pyproject.toml` pins `bashwalker==0.3.0` (tree-sitter pins unchanged and equal to what 0.3.0 requires), and new cases in `tests/test_policy_gate.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass: every input under "Must be rejected" has `rejected=True` for `typed` and for `proposal`, has the class listed there, and has a reason that names the finding; every input under "Must stay confirmable when typed" has, for `typed` and for `proposal`, exactly the class, `rejected` value and reasons given there; and ``echo `id` `sudo id` `` has exactly the reasons given under "The merged-backtick case", for both origins. The whole suite passes, with only the existing expectations listed under "Tests that must change" altered.
- **Falsifiability:** Red in the ordinary pytest run of `C4-verify`; no VM, sudo or live shell. That gate runs both legs with bashwalker **0.3.0** (`.venv-bashwalker-0.3.0`) and reverts only production hunks. Confirmed at Plan on unpatched `main` with 0.3.0: every typed input under "Must be rejected" is `rejected=False`, except `>$ sudo true`, which its redirect already rejects; the pin test is red too. The **proposal** half is green in that red leg, because the walker there is already 0.3.0. Its red shows only under 0.2.1: run the new tests once with `/home/eddie/development/nl-shell/nl-shell-pdca/.venv/bin/python3 -m pytest` and record the result in the build notes. `T3-suite` is red on the base (13 failures) until this change lands.
- **Invariant to restore:** When the walker reports that bash may run a command which neither the class nor the reasons show, the input is rejected whoever wrote it, in every text the gate assesses in full. With 0.3.0 that is four findings: the two from #213 and the two here. Sources: policy-gate v1 §5 (`docs/design/specs/policy-gate/v1.md:724-733`), ADR-0013 point 6, ADR-0029 (exact pins, verdict diff per upgrade). It changes what is rejected, so it goes on the human-only review list.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** No scheduling fields. #212 and #213, which the issue depends on, are merged. No PR is open.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** The walker pin, and the typed verdict for the findings `expansion in text the parser did not read` and ``lone `$` the parser joined to the word after it``, in every text `_assess` handles: the line itself, and the script of the clean launcher, given with `-c` or as literal stdin. In the same patch: the affected tests, the documents listed under "Documents", and the verdict diff that ADR-0029 requires (in the build notes, for the PR text). Threat model: `.oss-scanner/threat_model.md:239-249` is updated. / out of scope: every other finding, which leaves typed input confirmable (see "Why only these two"); text the gate does not read, such as a plain `bash -c '…'`; decision B′, which goes on ignoring text it does not trust; reading the unread text in nl-shell to decide whether it is harmful (ADR-0029 leaves the parse to bashwalker); new bashwalker 0.3.0 API; the differential parser test; the REPL's rejection message; class rules and allowlists.
- **Repro instruction:** With bashwalker 0.3.0: `classify("echo ${x#$(sudo id)}", origin="typed", target_id="ubuntu-26.04")` and the same with `"<<<$ sudo true"`. Both give `mutating`, `rejected=False`.
- **External dependencies:** `bashwalker-0.3.0`, `bashwalker-0.2.1`, `tree-sitter-bash`
- **Test file:** `tests/test_policy_gate.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change. The peer is #213's rule: the finding names at `src/nl_shell/gate/__init__.py:72-80`, used at `:238-246`, and its tests at `tests/test_policy_gate.py:332-450`.
- **Prior-art check (triage cycles):** By path. `pyproject.toml` and `tests/test_bashwalker_pin.py`: `b33efa8` (#280, to 0.2.0) and `d99474d` (#289, to 0.2.1) are the earlier bumps; each listed its verdict diff in the PR. `src/nl_shell/gate/__init__.py`: `db6eb04` (#213) added the typed rule for two findings. No open PR, and no closed unmerged PR touches `pyproject.toml`, the gate module, the pin test, ADR-0029 or policy-gate v1.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype (priority P1). **ADRs:** ADR-0013, ADR-0029. **Threat model:** gate section, property (1).

## Must be rejected (both origins)

`⏎` is a newline, `<tab>` a tab. Launcher = `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`. Class is `mutating` unless given.

Finding `expansion in text the parser did not read`:

- `echo ${x#$(sudo id)}`, ``echo ${x#`sudo id`}``, ``echo ${x:-`sudo id`}``, `echo $(echo ${x#$(sudo id)})`
- `[[ a =~ ${x:Y} ]]`, `echo ${x#$((Y))}`, `echo ${y:-$[Y]}`, `echo ${x/${!y}/b}` (bash evaluates a run-time value)
- `f() { echo ${x#$(sudo id)}; }` (`session-altering`)
- Launcher `-c 'echo ${x#$(sudo id)}'` and Launcher `<<< 'echo ${x#$(sudo id)}'` (`destructive`)
- The accepted cost, see below: `basename "${x%$(basename y)}"`, ``cp `which a` `which b` ``, `echo ${x#a'$(id)'}`, `cat <<-E⏎<tab>$(date)⏎<tab>E`, `echo $(`; and ``echo `id` `sudo id` `` (`privileged`)

Finding ``lone `$` the parser joined to the word after it``:

- `<<<$ sudo true`, `<<< $ sudo true`, `<<<$ rm -rf x`, `cat <<<$ echo`
- `>$ sudo true` (already rejected for its redirect; pin it with the finding)
- Launcher `-c '<<<$ sudo true'` and Launcher `<<'E'⏎<<<$ sudo true⏎E` (`destructive`)
- `$ ls` (`privileged`; accepted cost)
- `x=1; printf %s $\ bash -c; bash -c 'sudo -S $x'` (`destructive`; rejected with 0.2.1, but confirmable when typed with 0.3.0 and no typed rule)

## Must stay confirmable when typed

Test both origins and compare the whole `reasons` tuple. Measured at Plan with 0.3.0 and the typed rule in a scratch copy. NA = `not allowlisted`, OPAQUE = `runs code the gate cannot read`.

- Forms the parser reads: `rejected=False` in **both** origins, `mutating`, reasons `(NA,)`, the same as with 0.2.1: `echo ${x:-$(id)}`, `echo ${x/$(id)/b}`, `echo ${x##"$(id)"}`, `[[ a =~ $(id) ]]`, `echo ${f%.txt}`, `echo ${x#$y}`, `echo $ x`, `echo "$ a"`, `<<<a$ echo ran`, `<<<"$" echo ran`, `<<<\$ echo ran`. Also `echo ${x:-$(sudo id)}`: `privileged`, `(requests elevation, NA)`.
- Other findings: typed `rejected=False`, proposal `rejected=True`, same class in both. The first reason is `unparseable: <finding>` when typed and `unparseable proposal: <finding>` for a proposal; the rest is the same in both:
  - `if true; then`: `mutating`, finding `missing token`, then `(NA,)`
  - `! ! rm -rf x`: `destructive`, finding `reserved word the parser took for a command name`, then `(NA, recursive removal)`
  - `time ! sudo id`: `privileged`, the same finding, then `(NA, requests elevation)`
  - `0<<<w B=2 rm -rf x`: `destructive`, finding `assignment after a descriptor the parser took for the command`, then `(NA, recursive removal)`
  - `A=(x)y >/dev/null B=1 rm -rf x`: `destructive`, finding `command name the parser took from the word before it`, then `(prefix assignment: A, prefix assignment: B, NA, recursive removal)`
- Text the gate does not read: `rejected=False` in **both** origins, `destructive`, reasons `(NA, OPAQUE)`, the same as with 0.2.1: `bash -c 'echo ${x#$(sudo id)}'`, `bash -c '<<<$ sudo true'`, `bash -c 'echo ${y#$(sudo id)}; sudo -S $x'`

A rule that rejects all unparseable typed input would wrongly change the second group.

## Why only these two

0.3.0 has three more new findings: `reserved word the parser took for a command name`, `command name the parser took from the word before it` and `assignment after a descriptor the parser took for the command`. In the forms tried at Plan, the gate still shows and classes the real command, as the second group above pins. So they do not meet the reason for the typed rule.

The issue names only the first of the two findings. The lone `$` comes from the maintainer's comment of 2026-12-28 on the issue and is in scope here.

## Tests that must change

With the pin and the rule in a scratch copy, the suite gave 15 failures besides the hard-coded version in `tests/test_bashwalker_pin.py:34`. Change only these, keep what each test is for, and list each one with its reason in the build notes:

- `test_policy_gate.py`: ``echo `id` `sudo id` `` (2 cases, `:401-412`). #213 pinned it as confirmable when typed; it is now an accepted cost. It leaves `BACKTICK_UNCHANGED`, but keeps an exact check: see "The merged-backtick case".
- `test_policy_gate.py`: `echo ${| REPLY=x; }` typed (`U15`, `:106`; once in `test_rule1_untrusted_tree`, once in the regression table) and `cat <<-E⏎<tab>$(rm x)⏎E` typed (`:153`). All now carry the unread-expansion finding and are rejected. The other `UNTRUSTED` inputs stay confirmable.
- `test_gate_bash_command_string.py:184`: `read -p $p -p LD_PRELOAD answer` before the launcher (2 cases, proposal only). 0.3.0 reports unproven arithmetic, so the proposal is rejected; typed is unchanged.
- `test_gate_bash_stdin.py:406`, `:648`: `xargs <<<$ -a f sudo ls`, `man <<<$ -P sudo <&2` in a script (4 cases). Still rejected; the reasons change.
- `test_gate_partial_evidence.py:135`, `:745`: `printf %s $\ bash -c; …` and `bash -c <<<$ _ …` (4 cases). The tree is no longer trusted, so decision B′ adds nothing.

If another test fails, find out why before changing it, and say so in the build notes.

### The merged-backtick case

The rejected table (`:435-441`) checks only one finding, so moving ``echo `id` `sudo id` `` there would lose #213's check that the inner command is shown. Give it its own test, for both origins: `privileged`, `rejected=True`, and `reasons` equal to this tuple, in this order (for a proposal the first two start with `unparseable proposal: `):

1. `unparseable: backtick substitutions the parser merged into one`
2. `unparseable: expansion in text the parser did not read` (new)
3. ``command word is not a literal: id` `sudo``
4. `unreadable command word`
5. `requests elevation`
6. `not allowlisted`

## Verdict diff (ADR-0029)

**Corpus.** Every string literal in `tests/`, every command the gate, REPL and turn tests pass to the classifier (many are built at run time, so literals alone miss them), and the Rule 4 operator × descriptor × target combinations. Take the tests of the patched tree and of the base, write the corpus to one file, and use that same file in every run.

**Three runs**, each for both origins with `target_id="ubuntu-26.04"`:

- A: unpatched base, 0.2.1 (`/home/eddie/development/nl-shell/nl-shell-pdca/.venv/bin/python3`)
- B: unpatched base, 0.3.0 (`/home/eddie/development/nl-shell/nl-shell-pdca/.venv-bashwalker-0.3.0/bin/python3`)
- C: patched tree, 0.3.0 (the same interpreter as B)

A → B is what the pin does, B → C is what the typed rule does. Report the two steps separately. A comparison of A with C alone hides a change that the second step undoes, such as input 1 below.

**What to report**, in the build notes, ready for the PR text:

- For each step, the counts: same, stricter, looser, reasons only. Looser means that `rejected` goes from true to false or the class drops, even if the other gets stricter.
- For each step, **every** changed input, with its origin and the class, `rejected` and reasons before and after. Include changes to the reasons only. Inputs with the same change may share one heading that gives the before and after, but each input is written out under it; a count or an example does not replace the list.
- A reason for every looser one.

ADR-0029 requires the PR to "list every verdict that changed". For scale: on the 6,033 string literals in the base's `tests/` alone, A → B changes 216 results and B → C 77, from 108 inputs. If the whole list does not fit in a GitHub PR description (65,536 characters), say so in the build notes for the human; do not shorten it silently. The one exception is a form that hides a command and is not public yet: leave it out as "Limits" says, and state how many entries were left out.

Plan ran this on about 21,800 strings and found two looser inputs. Do must confirm them and look for more:

1. `x=1; printf %s $\ bash -c; bash -c 'sudo -S $x'`: `privileged` → `destructive` in A → B, both origins. The line is now untrusted, so decision B′ no longer adds the `sudo -S` facts. Typed, it also goes from rejected to confirmable in A → B, and B → C rejects it again. The proposal is rejected in all three runs.
2. A **proposal** where a word only spells one of bash's code variables, such as `echo PS4` or `grep BASH_ENV f`: rejected → `mutating`, confirmable, in A → B. 0.3.0 flags such a variable only where the line may write it, and these lines write nothing. `read PS4`, `PS4=x`, `declare PS4=x`, `printf -v PS4 x`, `unset PS4`, `env BASH_ENV=x bash` and `x=PS4; read "$x"` stay rejected as proposals. The issue does not mention this one. Pin `echo PS4` and `read PS4` as proposals.

## Documents

- policy-gate v1: §1 step 2 (`v1.md:67-68`, "Two of bashwalker's findings, both about backticks") and §5 (`:724-749`): the four findings, "covers these … only", and the cost below. `:156` names bashwalker 0.2.0; the fact still holds with 0.3.0, so correct the version or drop it.
- `.oss-scanner/threat_model.md:239-249`: what the pinned walker treats as untrusted, and the typed rule.
- `docs/design/architecture/08-crosscutting-concepts.md:74-78`: "Two kinds of unparseable input".
- `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61-62`: one sentence for the move to 0.3.0, like the ones for #280 and #289. The ADR is still Proposed, so it may be edited.
- The comment at `src/nl_shell/gate/__init__.py:72-74`, which speaks of #213 only.

**Accepted cost**, for §5. Typed lines that are harmless, or whose command is already shown, are rejected too:

- a harmless command in a pattern or default word: `basename "${x%$(basename y)}"`;
- two backtick substitutions in one command: ``cp `which a` `which b` ``, ``echo `id` `sudo id` ``. This is ordinary use, so name it clearly. `$(…)` works instead;
- `$(…)` in the body of a `<<-` here-document. `<<` with an unindented body works instead;
- quoted text in a pattern, which bash does not expand: `echo ${x#a'$(id)'}`;
- an unfinished `echo $(`;
- a lone `$` before a blank, as in a pasted prompt `$ ls`, or `cat <<<$ x`. Quote it (`'$'`) where it is meant as text.

Check each way out you write down with the classifier, and check against real bash (harmless commands only) any claim about what bash runs. In #213, wrong claims in this text caused both rebuilds.

## Limits

- bashwalker's finding names are its own text. The new tests must fail if a later version renames one.
- Do not claim anywhere that every hidden command is caught. The rule covers the named findings.
- The samples here are already public in getwyrd/bashwalker#143, #165, #167 and in the issue, or are variants of them. If you find another form that hides a command, do not describe it in the patch, tests, build notes or PR text; `SECURITY.md` asks for private reports. Write only "another form was found, details for the maintainer".

## For the human at sign-off

- ADR-0029 says a bashwalker upgrade "is its own change". The issue asks for the typed rule in the same change, because the bump alone leaves the hidden forms confirmable when typed. This brief follows the issue.
- policy-gate v1 §Versioning does not name new rejections as a compatible change. As in #213, this one stays in v1.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — `docs/design/specs/policy-gate/v1.md:754-768`: the new cost list is wrong in one place and incomplete in two (P3, text only). `.oss-scanner/threat_model.md:255` points to it as the list of that cost. All of these are `rejected=False` with 0.2.1 and `rejected=True` on the patched tree, when typed:. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — T5 Judgment — P3 — Narrow the here-document workaround in `docs/design/specs/policy-gate/v1.md:760-765`. “The same expansions” includes backticks. Both origins still reject an unindented backtick body, so advise switching those to `$(…)` too (`tests/test_policy_gate.py:369`, `tests/test_policy_gate.py:399`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
