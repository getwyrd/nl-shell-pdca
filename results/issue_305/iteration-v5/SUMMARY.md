# Result — issue 305 / gate-inherit-stdin-feed-in-nested-script

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: When the gate reads a script that a shell gets on its stdin, the commands in that script inherit the same feed, but the nested walk starts afresh and does not know about it. The §5 rejection of a feed into an elevating command therefore never fires: `L <<< 'sudo ls'` is `privileged` but not rejected, while `sudo ls <<< x` is rejected with `FEED`. The same happens for a feed into `bash -c TEXT` when decision B′ reads the text. This is a missed hard rejection, not a regression. [Issue #305](https://github.com/getwyrd/nl-shell/issues/305).
- Success criterion: New cases in `tests/test_gate_bash_stdin.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both the `typed` and `proposal` origin. Every input under "Must be refused" gives `privileged`, `rejected=True`, with `FEED` and `requests elevation` among its reasons (for the two end-of-options cases, `FEED` and `OPAQUE`). Every input under "Must not gain the refusal" has no `FEED` reason and keeps the class and rejection it has on the base. Every input under "Already refused" stays so. On all of them, every reason the input has on the base is still present.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Apply the invariant to scripts read from a here-string or here-document by `L`, to further `-c` strings and stdin scripts inside them, to the split strings and forwarding scripts read there, and to a feed into `bash -c TEXT` whose complete text decision B′ reads. For the last one, a pipe and an expanding here-string or here-document count as well as a literal one, and the end-of-options cutoff of B′ does not hold the feed refusal back. Update in the same patch: policy-gate v1 §4.1 and §5, the matching paragraphs of `.oss-scanner/threat_model.md`, and architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md:70`), as `AGENTS.md` (Docs currency) requires. / out of scope: what the direct form of a command does today, including `sudo ls &`, `which sudo <<< y` and `L -c 'sudo ls' <<< x` in the root input; which scripts count as stream-preserving (#306); reading any text the gate does not read today; the expanding-text form of B′ (`bash -c "sudo ls $x" <<< y`), where only completed options count; changing or re-implementing the pinned walker; ADR edits; the wider test backlog (#304).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (335 of 632 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review of issue #305, which makes the Ubuntu policy gate refuse inherited stdin feeds to elevating commands in readable nested shell text.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both input origins have testable rules for hard refusal, proven stdin replacement, and retention of folded-base verdict reasons. The brief records Plan approval for the complete-text scope. (`brief.md:11`, `brief.md:19`, `brief.md:177`) |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the public classifier returned `privileged` without hard refusal for the original nested-script case in both origins. The tests failed on the refusal assertion. (`tests/test_gate_bash_stdin.py:19`, `tests/test_gate_bash_stdin.py:570`, `gate-logs/C4-verify.log:4044`) |
| C3 Change | PASS | The change covers the scoped nested-text paths and preserves the clean launcher's recognition boundary. The policy specification, architecture, and threat model cover the new refusal. (`src/nl_shell/gate/rules.py:1313`, `docs/design/specs/policy-gate/v1.md:396`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `.oss-scanner/threat_model.md:283`) |
| C4 Verification (red→green) | PASS | The independent run produced 335 failures and 297 passes with production reverted, then 632 passes after restoration. The Bashwalker and tree-sitter pin test passed, and all 500 folded-base verdict snapshots matched actual base results. (`tests/test_gate_bash_stdin.py:237`, `tests/test_gate_bash_stdin.py:280`, `tests/test_bashwalker_pin.py:10`, `gate-logs/C4-verify.log:9678`) |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the verdict for a long benign `find -exec` action. A second assessment exhausts the shared command budget, hard-rejects an input the folded base classified as destructive and confirmable, and drops its original reasons in both origins. (`src/nl_shell/gate/rules.py:722`, `src/nl_shell/gate/rules.py:1321`, `brief.md:13`) |
| T1 Structure | PASS | Keeping inherited feed separate from the walker's local stdin classification lets the new refusal compose with existing shell-opening and launcher verdicts. (`src/nl_shell/gate/rules.py:494`, `src/nl_shell/gate/rules.py:1149`, `src/nl_shell/gate/rules.py:1313`) |
| T2 Shape | NEEDS-HUMAN | Sign off on the changed threat boundary for typed input and proposals, including the remaining trust in program lookup and redirect targets. The required threat-model update is present and the frozen touch check passed. (`brief.md:27`, `.oss-scanner/threat_model.md:283`, `.oss-scanner/threat_model.md:301`, `gate-logs/T2-threat-model.log:10`) |
| T3 Runtime | PASS | The frozen full suite reports 7,432 passes and two skips. The local rerun passed 7,379 tests, with 52 failures attributable to sandbox socket denials and three skips. (`gate-logs/T3-suite.log:125`, `tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:186`) |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and audited at publish. The separate host docs gate passed, and the independent rerun passed all six checker tests, immutability, link, and ADR index checks. (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`) |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected work across all eight changed paths before sign-off. Plan records a path search for six, with no recorded search for the redirect parser or architecture file, and the supplied target history contains only the synthetic folded-base commit. (`brief.md:24`, `src/nl_shell/gate/parse.py:162`, `docs/design/architecture/08-crosscutting-concepts.md:74`) |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented false positives and wrapper assumptions are acceptable on the Ubuntu reference system. The rerun exercised the pinned parser and classifier, while target wrapper behavior rests on the reference-host observations reported in Plan. (`brief.md:75`, `targets/ubuntu-26.04/commands.toml:212`, `docs/design/specs/policy-gate/v1.md:290`) |

The C5 comparison passed inert text to the public classifier for both origins. The clean launcher's here-string held one `find -exec` action ending in `;`, with 128 `/usr/bin/env -i` prefixes before `/usr/bin/true`. Folded base `4786094` returned `destructive`, unrejected, with `find executes a command` and the existing opaque-code and allowlist reasons. The patch returned `privileged`, rejected, with only `could not class` and `command work budget exhausted`. The two assessments share the budget even when the action has no `{} +` terminator. (`src/nl_shell/gate/rules.py:722`, `src/nl_shell/gate/rules.py:1316`, `src/nl_shell/gate/__init__.py:145`)

The local suite's TCP loopback and Unix-domain socket failures each reported `Operation not permitted`. The escalation request to rerun the loopback test returned `approval request failed`. The T3 verdict uses the frozen gate result for those tests. (`reviewer-suite.log:2319`, `gate-logs/T3-suite.log:125`)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305

`L` is `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`, `FEED` is `forbidden stdin feed`.
The gate ran in a scratch venv with the pinned bashwalker and tree-sitter versions. The bash and dpkg checks
ran on Ubuntu 26.04.1 (bash 5.3.9, dpkg 1.23.7) with harmless stand-ins for `sudo` and `su`.

**Result: one confirmed break, in proof rule 4 (`dpkg`).** The red→green evidence holds.

## Findings

- NEEDS-HUMAN [human] — `targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:748`: **`dpkg` is
  listed as a command to which a name is only data, but it can run that name and pass the feed on.** dpkg takes
  a long option's value as a separate word, so `--pre-invoke su` runs `su` as a hook.
  - *Failing case:* typed `L <<< 'dpkg --configure -a --pre-invoke su'` gives `privileged`, `rejected=False`, no
    `FEED`. The same holds for `--pre-invoke sudo`, `--pre-invoke pkexec` and `dpkg --pre-invoke sudo -i x.deb`.
    A proposal is still rejected, but for the possible elevation, without `FEED`.
  - *Real behaviour:* I ran `dpkg --force-not-root --admindir=<scratch> --configure -a --pre-invoke su` from a
    script on stdin. The `su` stand-in reported the script file itself as its stdin. `--post-invoke` does the
    same. Real `su` or `sudo` was not run.
  - *Why it matters:* a typed script can offer text to an elevating command's stdin after an ordinary
    confirmation. That is the case the brief's invariant refuses. The direct form
    `dpkg --configure -a --pre-invoke su <<< y` is refused with `FEED`.
  - *Why [human]:* the brief itself lists `dpkg` without a condition, and `docs/design/specs/policy-gate/v1.md:250`
    repeats that as reviewed policy. The threat model's residual gaps do not mention it. Moving `dpkg` to
    `data_without_options` would break the pinned `dpkg -l sudo`. A narrower condition would keep that case, for
    example no rule 4 for `dpkg` when a word starts with `--` or is not literal. Add the failing case as a test.

- `docs/design/specs/policy-gate/v1.md:267` (minor, documentation): the examples of what ends trust in a script
  omit a backslash-newline, which the pinned walker also marks untrusted. So a script that only wraps a line,
  such as `which \⏎ sudo`, `apt install -y vim \⏎ sudo` or `xargs \⏎ sudo ls`, is now refused with `FEED`; on the
  base, typed input was not rejected. This fails closed and follows the brief's rule, but it is a common script
  shape and the accepted false positives at line 290 do not mention it.

- `.oss-scanner/threat_model.md:307` (pre-existing, for a tracking issue, not this diff): typed
  `L <<< 'PS4=x; sudo ls'` stays `destructive`, not rejected, and shows no elevation, although bash gives `sudo`
  the feed. The outer walk becomes untrusted, so the script is not read. With a leading space or as a `<<'EOF'`
  here-document the same script is read and refused. The base gives the same verdict, and the brief excludes text
  the gate does not read today.

## Attempted, could not refute

- **Red→green evidence.** Reproduced: 632 pass with the fix, 335 fail and 297 pass with the production files at
  the base. The tests call the public `classify`. The recorded "before" verdicts of all refused cases also match
  the base (328 checks), so the carried-forward finding about lost reasons is answered.
- **Full gate tests.** `pytest -k gate` passes here (6140). I did not re-run the whole suite; its log shows 7432 passed.
- **Feed escapes in nested scripts.** 10,000 random scripts combined wrappers, `find` actions, redirects and
  compound commands, and were also run in real bash. The feed reached the `sudo` stand-in in 2,065 of them, and
  the gate rejected every one. None got a lower class or lost a reason or rejection compared with the base. The
  data commands were in this mix, but not `dpkg --pre-invoke`.
- **B′ text.** 2,000 random texts gave 54 unrejected deliveries. The 39 printed all had a second expansion
  before the last word (`$E sudo ls $x`), a form that B′ does not read.
- **Carried-forward findings.** `find … {} + -exec sudo`, systemd `Environment=` properties and relative names for
  descriptors 0 to 2 are refused. Descriptor 4 (`cd /dev/fd; sudo ls 4<&0 <4`) is rejected by the redirect rules.
- **Name tricks.** `BASH_CMDS`, `hash -p`, `enable -f`, `set -a`, `set -k` and built-up variable names gave no
  usable proof. `exec -a env ls sudo ls` is not refused, but uutils ignores the changed name, so `sudo` does not
  start. `apt-get -o KEY= su` does not run `su`.
- **Not tested live:** `systemd-run`, `run0`, `machinectl` and `snap-confine`. I checked only their gate verdicts.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: untrusted model proposals, including nested shell text, wrapper arguments, and stdin feeds. Shell expansions can depend on attacker-influenced environment values and session state. The same classifier handles typed input.

- NEEDS-HUMAN [impl] — **High** `src/nl_shell/gate/rules.py:1381` and `src/nl_shell/gate/rules.py:681`. A steered proposal controls the words in a nested `find` expression. If expansion makes an apparent option value become an execution action, the new fallback looks for named elevation programs in the remaining words. It misses an unreadable command word at that action boundary, so the possible child retains the inherited feed without the §5 refusal. A synthetic command-layer test confirmed the difference: with the same ambiguous action and inherited stdin, a known feed recipient gets `forbidden stdin feed` and an opaque command candidate gets no feed refusal. Add the opaque case for both origins beside `tests/test_gate_bash_stdin.py:414` and assert the hard refusal.

The frozen C4 run passed all 632 focused cases with the fix and failed 335 with the production change reverted. The frozen T3 run passed 7,432 tests with two skips. The supplemental check isolated the command layer using synthetic walker facts.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve the verdict for a long benign `find -exec` action. A second assessment exhausts the shared command budget, hard-rejects an input the folded base classified as destructive and confirmable, and drops its original reasons in both origins. (`src/nl_shell/gate/rules.py:722`, `src/nl_shell/gate/rules.py:1321`, `brief.md:13`)
- [ ] T2 Shape — Sign off on the changed threat boundary for typed input and proposals, including the remaining trust in program lookup and redirect targets. The required threat-model update is present and the frozen touch check passed. (`brief.md:27`, `.oss-scanner/threat_model.md:283`, `.oss-scanner/threat_model.md:301`, `gate-logs/T2-threat-model.log:10`)
- [x] T5 Judgment — Confirm merged and closed or rejected work across all eight changed paths before sign-off. Plan records a path search for six, with no recorded search for the redirect parser or architecture file, and the supplied target history contains only the synthetic folded-base commit. (`brief.md:24`, `src/nl_shell/gate/parse.py:162`, `docs/design/architecture/08-crosscutting-concepts.md:74`)
- [ ] Validation — fitness-to-purpose — Decide whether the documented false positives and wrapper assumptions are acceptable on the Ubuntu reference system. The rerun exercised the pinned parser and classifier, while target wrapper behavior rests on the reference-host observations reported in Plan. (`brief.md:75`, `targets/ubuntu-26.04/commands.toml:212`, `docs/design/specs/policy-gate/v1.md:290`)
- [ ] `targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:748`: **`dpkg` is listed as a command to which a name is only data, but it can run that name and pass the feed on.** dpkg takes a long option's value as a separate word, so `--pre-invoke su` runs `su` as a hook.
- [ ] **High** `src/nl_shell/gate/rules.py:1381` and `src/nl_shell/gate/rules.py:681`. A steered proposal controls the words in a nested `find` expression. If expansion makes an apparent option value become an execution action, the new fallback looks for named elevation programs in the remaining words. It misses an unreadable command word at that action boundary, so the possible child retains the inherited feed without the §5 refusal. A synthetic command-layer test confirmed the difference: with the same ambiguous action and inherited stdin, a known feed recipient gets `forbidden stdin feed` and an opaque command candidate gets no feed refusal. Add the opaque case for both origins beside `tests/test_gate_bash_stdin.py:414` and assert the hard refusal.
- [x] `brief.md:10,19` treats B′ as another instance of the tracker defect. `notes.json:1` describes “the first command of a proven literal stdin script” and a nested `_assess` that starts with terminal stdin. That diagnosis fits `src/nl_shell/gate/__init__.py:197-213,252-262`. B′ runs separately on the outer input (`src/nl_shell/gate/__init__.py:268-285`), explicitly discards the feed (`src/nl_shell/gate/rules.py:742-743`), and is specified to do so (`docs/design/specs/policy-gate/v1.md:302-305`). Give the B′ policy change its own tracker scope or remove it from this fix.
- [x] The invariant and the acceptance cases give opposite answers about `systemd-run sudo ls` inside the stdin script. `brief.md:13` requires refusal of any elevating command that receives the feed, while `brief.md:102-104` requires no `FEED` for this case. `systemd-run` itself has a `privileged` floor and receives the feed before it starts a child, but its target row has no `feed` flag (`targets/ubuntu-26.04/commands.toml:185-194`). The existing refusal checks that flag (`src/nl_shell/gate/rules.py:821-825`). State which recipients trigger §5 and pin the wrapper’s own verdict separately from its child’s stdin.
- [x] The proposed B′ tests leave a decision open. `brief.md:19,85-86` covers expanding here-documents in scope but exercises only a pipe and here-strings. It also gives no expected result for a complete literal `TEXT` that hits B′’s end-of-options cutoff. The cutoff suppresses ordinary verdict additions, including `FEED` (`src/nl_shell/gate/rules.py:571-573,745-762,824-825`), and the base pins `sudo -- -S $x` to the opaque floor without a feed (`tests/test_gate_partial_evidence.py:357,381-382`). If B′ stays, pin an expanding here-document and say whether the existing cutoff still governs feed evidence.
- [x] `brief.md:38,49-52,103,131` treats a wrapper-shaped word behind an unclassified command as proof of the child’s stdin, then acknowledges that the word can be a filename in `flock xargs sudo ls` and leaves that case unpinned. The base scans recognizable words for independent raises and has no proof that an unclassified command runs the argv suffix (`src/nl_shell/gate/rules.py:585-616,671-679`). The `setsid` exceptions require a separate wrapper-recognition decision. Require a reviewed command boundary for those exceptions or defer them, and pin the admitted ambiguous case if this behavior is retained.
- [x] The review request names #301, while `brief.md:1,15` and `notes.json:1` identify #305 as the work and #301 as a prerequisite. Reconcile the issue label before handoff. `getwyrd/nl-shell @ main` resolves, `dependency-state.json:2-15` records all three prerequisites as `COMPLETE`, and the resolved HEAD `4786094` contains #298, #300 and #301. Use that folded base for the acceptance run, since `origin/main` resolves to `fb482a4`.
- [x] The name-as-data exemption drops a constraint from the tracker’s #294 predecessor. `brief.md:53-61,105-108` uses `L` clearing inherited functions to trust bare program names, including behind `env`. The resolved spec says “A cleared environment gives no guarantee about default PATH lookup” (`docs/design/specs/policy-gate/v1.md:208-214`), and the `env` row explicitly recognizes options that change the child environment (`targets/ubuntu-26.04/commands.toml:233-249`). Require a reviewed command identity and a child environment that preserves it before suppressing `FEED`, or narrow the exemptions to identities the gate can establish.
- [x] T5 Judgment — Confirm scope and prior art before sign-off — the #301 pipe and expanding-feed variants also newly reject typed input, and the one-commit target cannot corroborate the brief’s affected-path search of merged and closed/rejected work (`tests/test_gate_bash_stdin.py:282`, `brief.md:23`, `brief.md:66`).
- [x] **An unreadable command word in a fed script still escapes the §5 rejection.** Typed `L <<< '$x ls'` is `privileged` but not rejected, while direct `$x ls <<< y` is rejected with `forbidden stdin feed`. Spec §5 (`docs/design/specs/policy-gate/v1.md:488-489`) covers "a possibly elevating unreadable command". In real bash, a nonliteral command word in such a script does read the feed. The walker reports `unknown` there, so `_stdin` (`src/nl_shell/gate/rules.py:463-484`) adds nothing. The brief deliberately excludes this ("Every other `unknown` is unproven and gains nothing"), so the builder followed instructions. Decide whether to accept it as a documented residual gap or open a follow-up issue.
- [x] external dependency: permission to edit the docs — the required updates to policy-gate v1 §4.1/§5, architecture §8.3 and `.oss-scanner/threat_model.md` are NOT in `patch.diff`
- [x] Limit the inheritance guarantee to invocations with a proven inherited fd 0. `brief.md:9,12` says every statement that does not replace fd 0 inherits the feed, but `brief.md:45,52` excludes unresolved cases, and `.oss-scanner/threat_model.md:219-222` says changes to the shell's own stdin can make other invocations `unknown`. The tracker asks to carry the established feed while honoring replacements (`notes.json:1`). State which walker facts qualify, including how the required fd 0 self-copy differs from an unresolved copy inside a redirected group.
- [x] Make verdict preservation part of the pass criteria. `brief.md:10` checks two reasons on the new rejections and only class and rejection status on most controls, while `brief.md:12` promises to preserve every existing reason and rejection. This matters for operand-free `su`. Its terminal path contributes `opens a shell`, while the nonterminal path takes `code()` (`targets/ubuntu-26.04/commands.toml:120-132`, `src/nl_shell/gate/rules.py:448-456,594-598`). Require baseline reasons to survive on the affected cases and explicitly include the existing rejections listed at `brief.md:50`.
- [x] Specify the narrow change to `-c` launcher eligibility and require the matching §4.1 revision. `brief.md:38-40` requires an already-reviewed inner `-c` launcher to stay readable with inherited stdin, yet `brief.md:18` allows a §5-only spec edit. §4.1 still specifies ordinary stdin (`docs/design/specs/policy-gate/v1.md:156-163`), and the eligibility check uses `terminal` (`src/nl_shell/gate/rules.py:765-773`). Document the inherited-stdin exception in §4.1 and bound it to the nested context so the plan leaves no ambiguity about widening standalone launcher recognition.
- [x] Separate the acceptance cases required on the resolved base from the integration cases that depend on the fold. `main`, `origin/main`, and the target HEAD all resolve to `931247c`. `brief.md:11,14-15` declares no build-on dependency but relies on #295 landing first and conditionally requires behavior from #298 and #301. The bundle has no dependency-state record to confirm those placements. The claim that #295 leaves the red result intact also needs verification on the folded head, since launcher recognition matches the environment prefix exactly (`src/nl_shell/gate/rules.py:558-567`). Tie each conditional case to the actual presence of its prerequisite change and specify the required result when a conflict has yet to land.
- [x] Identify `bashwalker-work-count` in the external dependencies at `brief.md:20`. The target pins `bashwalker==0.2.1` and `tree-sitter-bash==0.25.1` (`pyproject.toml:17-22`), and the gate already accounts for `walked.work` (`src/nl_shell/gate/parse.py:221-232`). Name the existing pinned dependency if that is what the entry refers to, or give the separate prerequisite a resolvable identifier.
- [x] T5 Judgment — Confirm the recorded path-based prior-art search still covers the folded base before relying on its merged and closed-unmerged results. The review copy contains one base commit and no remote history (`brief.md:23`).
- [x] C1 Spec — Complete the prior-art search for `src/nl_shell/gate/parse.py` and architecture §8.3 so a previously rejected redirect or parser approach can inform sign-off. The brief records path-based merged and closed-work results for six of the eight changed files, and the supplied target has only the folded base commit (brief.md:24).
- [ ] C3 Change — Decide whether to accept the extra refusal for ordinary relative files named `stdin` or `0` because those names can also resolve to descriptor paths. Bash opened the ordinary file for `./stdin` in the local check, while the gate excludes the name from its redirect proof (brief.md:40, src/nl_shell/gate/parse.py:162, docs/design/specs/policy-gate/v1.md:228).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the iteration 5 design and tests; change only the following. 1. `find` (`src/nl_shell/gate/rules.py:1381`, `:681`): where an expansion may turn an option value into an action, an unreadable command word must also get `forbidden stdin feed`, as a written-out `sudo` already does. Today a fed script `x="! -name"; y=sudo; find . $x -name -exec $y ls \;` is only `destructive` and not refused, although bash passes the feed on. Test it for both origins. 2. `dpkg` (`targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:748`; AI-decided, overrides proof rule 4 of the brief): no data-name exemption when a `dpkg` word starts with `--` or is not literal, because `--pre-invoke su` runs `su` with the feed. Refuse `dpkg --configure -a --pre-invoke su` with `FEED`; `dpkg -l sudo` must still not gain it. Update `docs/design/specs/policy-gate/v1.md:250`. 3. Work limit (`src/nl_shell/gate/rules.py:722`, `:1321`): do the second `find` reading only when an action contains a `+`. In a fed script, a `find -exec` with 128 `/usr/bin/env -i` prefixes before `/usr/bin/true` must keep its base verdict and reasons; today it exhausts the command budget, is refused and loses them. 4. Docs: list scripts with a backslash-newline as an accepted false positive (`docs/design/specs/policy-gate/v1.md:267`, `:290`), e.g. a line-wrapped `apt install -y vim \⏎ sudo`.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
