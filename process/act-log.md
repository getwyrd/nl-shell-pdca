# Act log — nl-shell-pdca

> Append-only, cross-cycle (docs 02 §ACT). Each entry records which frozen
> bundles an Act review considered, what their records exposed, the concrete
> process deltas applied (each located by a path / rule ID / template field), and
> how the next review will judge whether the delta worked. Act never re-decides a
> contribution's disposition. New entries are appended at the end of this file —
> never prepended, never inserted between existing entries.

<!-- Template for a new entry:

# Act review — <date> — cycles considered: <issue_ids>

## What the cycles' records exposed
- <pattern across one or more cycles, citing SUMMARY §6/§7/§10>

## Process deltas
- Spec template: <field added/clarified/removed>            (path)
- Ruleset: <rule added/retired/relaxed/tightened>           (path:line)
- Gates: <check added/promoted/moved>                       (path:line)
- Agent role prompts: <agents/*.md / skill adjustment>      (path:line)

## Follow-ups routed (not process deltas — work handed to an owner)
- Another bug (project/component): filed <tracker> #NNNN    (link)
- Design issue: <name> → dedicated design phase, owner <who>
- Harness/driver issue: this repo's tracker | template feedback upstream  (link)
- Other open Act item: <item> → owner <who>, next step <…>

## How effectiveness will be judged
- The next Do phases should not recreate <specific issue>. Watch the next K cycles.
-->

(no Act reviews yet)

# Act review — 2026-10-15 — cycles considered: issue_7, issue_10, issue_14, issue_15, issue_16, issue_62, issue_77, issue_92, issue_97, issue_98, issue_101, issue_102, issue_140, issue_141, issue_143, issue_144, issue_151, issue_152, issue_155, issue_156

## What the cycles' records exposed
- The T2 security-path gate reported "no security-relevant path touched" on files that decide trust: `targets/*/allowlist.toml` (issue_92 §6), `targets/*/target.toml` (issue_62 §6), `teacher_client.py` and the endpoint selection in `cli.py` (issue_151 §6, issue_152 §10). Reviewers caught each one by hand.
- Briefs pointed Do at artifacts in other bundles by absolute path (`results/issue_7/iteration-v3/patch.diff`, `results/issue_77/…`, `results/issue_101/…`). The plan advisory could not check them. Seen in issue_97, 98, 140, 141, 151 (§6).
- Briefs edited one normative doc and left a sibling doc stating the opposite: issue_101, 102, 140, 141, 152 (§6, plan advisory).
- Success criteria had wall-clock bounds with thin headroom, flagged as flaky: issue_101, 102, 141, 151 (§6).
- Split children had no `notes.json`/`sources/`, so the plan advisory reported "tracker record missing". This hit issue_102, 143, 151, 152, 156, 97, 98 (recurring class, 8×).
- Already owned upstream, so no new delta: T5 prior-art NEEDS-HUMAN on every bundle (pdca-harness#575), size backstop 8× (#719, #556), `Depends on` a PLANNED prereq (#644, #738), unchecked settled decisions (#641). The 6× "confirm the close disposition 'split'" is the intended human confirmation, so no change.

## Process deltas
None were applied in this session. With the human's agreement, each delta was filed as an issue in the repo that owns the file:
- Gates: widen the T2 security path list to `targets/*/*.toml`, `src/nl_shell/*teacher*`, `src/nl_shell/cli.py`, `src/nl_shell/*failure_class*`, `src/nl_shell/render.py`, `src/nl_shell/*charsafety*`   (`engine/scripts/check-threat-model-touch.sh:19-23`, tests `engine/tests/test_threat_model_touch.py`) → https://github.com/eduralph/nl-shell-pdca/issues/23
- Agent role prompts: no cross-bundle absolute paths in a brief; quote the excerpt or copy it into `sources/`   (`agents/planner.md`, `agents/plan-reviewer.md`) → https://github.com/eduralph/pdca-harness/issues/758
- Agent role prompts: a brief that changes normative text must find and edit (or name) every sibling statement of the same rule   (`agents/planner.md`) → https://github.com/eduralph/pdca-harness/issues/759
- Agent role prompts: timing bounds in a criterion need ≥4× headroom or must be labelled test timeouts   (`agents/planner.md`, `agents/plan-reviewer.md`) → https://github.com/eduralph/pdca-harness/issues/760

## Follow-ups routed (not process deltas — work handed to an owner)
- Harness/driver issue (upstream template): split children get no `notes.json`/`sources/` → https://github.com/eduralph/pdca-harness/issues/761
- Another bug (nl-shell): filter mirrored output (OSC 52, concealed text), blocks #78 (issue_10 §10) → https://github.com/eduralph/nl-shell/issues/163
- Another bug (nl-shell): lone 0x9b read as 8-bit CSI resumes alt-screen capture (issue_102 §10) → https://github.com/eduralph/nl-shell/issues/164
- Another bug (nl-shell): `_fds_match` puts a raw file name into the degrade reason (issue_141 §10) → https://github.com/eduralph/nl-shell/issues/165
- Another bug (nl-shell): `test_disabling_any_hook_builtin_degrades` red leg fails on AttributeError (issue_141 §10) → https://github.com/eduralph/nl-shell/issues/166
- Another bug (nl-shell): `HIDDEN` vectors U+E0000 / U+009F (issue_143 §10) → https://github.com/eduralph/nl-shell/issues/167
- Another bug (nl-shell): empty word in `command_provider` (issue_156 §10) → https://github.com/eduralph/nl-shell/issues/168
- Another bug (nl-shell): ADR-0018 §5 vs ADR-0020 §3 (issue_152 §10) → https://github.com/eduralph/nl-shell/issues/169
- Other open Act item: record the mixed-script descope and Unicode 16.0.0 pin on nl-shell #144 (issue_144 §10) → owner: human. Next step: post the comment on #144. Not posted here because the decision text should come from the human.
- Other open Act item: post the 2026-10-21 P1–P5 privilege-rule decision on nl-shell #155 (issue_155 §10) → owner: human. Next step: post the comment on #155.
- Another bug (nl-shell): Ctrl-C during a model request ends the REPL (issue_151 §10, "left for #152"). #152's brief put `repl.py` out of scope, so it was never picked up → https://github.com/eduralph/nl-shell/issues/170
- Another bug (nl-shell): threat model doesn't cover the teacher client / endpoint selection (issue_151 §6 T2, issue_152 §10). Neither patch touched the threat model → https://github.com/eduralph/nl-shell/issues/171
- Added to an existing nl-shell issue: plain `set -a` degrades the session (issue_140 §10, "revisit in #145"). #145 did not list it → https://github.com/eduralph/nl-shell/issues/145#issuecomment-6316414311
- Checked and already tracked: `less +!`/`LESS`/`MANOPT` (issue_92 §6) in nl-shell #139; sudo behind a wrapper (issue_62 §6) in #155; background-job and PTY-reader races (issue_141 §6) in #147 and #148; command substitution and the prompt rule (issue_101 §6) handled by #136's `/proc` rule. Upstream pdca-harness#742 and #743 were already filed (issue_141 §10).
- Process-delta ledger (`process/act-ledger.json`): all 11 signals stay `open`, because no delta was applied in this session. T5 maps to pdca-harness#575, the size backstop to #719/#556, "no tracker record" to #761. Mark each with `resolve` once its fix lands.

## How effectiveness will be judged
- After nl-shell-pdca#23 lands, the next cycle that touches `targets/` or the teacher client should show T2 as UNVERIFIABLE (or EVIDENCE), not "no security-relevant path touched".
- After #758–#760 land upstream and are re-rendered, watch the next 5 plan advisories. There should be no findings about cross-bundle paths, contradicting sibling docs, or flaky timing bounds.
- After #761, the "No tracker record to check the brief against" class should drop to 0 for split children.

# Act review — 2026-10-26 — cycles considered: issue_61, issue_108, issue_120, issue_196, issue_197

## What the cycles' records exposed
- Every recurring class in these cycles was already owned after the 2026-10-15 review. None of those fixes has landed, so these cycles show the problems still happen. They can't yet show whether the deltas work:
  - T5 prior-art NEEDS-HUMAN (issue_61, 108, 120, 196) → pdca-harness#575
  - size backstop (issue_61, 108, 120) → #719, #556
  - split child with no tracker record (issue_61, 196 §6) → #761
  - brief cites files outside the bundle: `results/issue_196/iteration-v*`, `results/issue_189/…`, `engine/scripts/run-verify.sh` (issue_196 §6) → #758
  - wall-clock criterion "classify in under 1 s" (issue_196 §6) → #760
  - a ruling or brief that contradicts a sibling spec: Rule 1 vs policy-gate §1.2 (issue_196), plus issue_120 → #759
  - T2 flagged the threat model as not updated (issue_196). The gate worked as intended.
- issue_196 took 8 rounds, because each review found a new place where tree-sitter-bash and real bash disagree (§10). This was seen in one cycle only, and the differential parser test it asks for is already a planned slice (nl-shell#191). So it is recorded as an open item, not a delta.
- issue_197 closed as a split (children #204–#206). The 7× "confirm the close disposition 'split'" stays the intended human confirmation.

## Process deltas
No delta warranted. Each recurring class maps to an open upstream issue (above) or to nl-shell-pdca#23. Adding deltas before those land would be forcing it.

## Follow-ups routed (not process deltas — work handed to an owner)
Before filing, each §10 follow-up was checked against nl-shell `main` (1a1e980), running the gate inputs through `classify` / `shell_layer`. Parts already fixed were left out.
- Another bug (nl-shell): `run()` calls `_stop_background()` before the `try` (`session.py:939`). A Ctrl-C there leaves no reader and leaks the wake pipe (issue_120 §10) → https://github.com/getwyrd/nl-shell/issues/209
- Another bug (nl-shell): `forkpty()` runs a Python `preexec_fn` (`session.py:736`) while a reader thread is alive. Should land before #78 (issue_120 §10) → https://github.com/getwyrd/nl-shell/issues/210
- Another bug (nl-shell): `diagnose` lets exceptions from the injected lookups escape (issue_61 §10). The `_exists` half is already fixed on `main` (`reader.py:322-326`) → https://github.com/getwyrd/nl-shell/issues/211
- Another bug (nl-shell): wrong stdin/prefix facts for `PATH=… $(true)`, `coproc`, and `</dev/stdin` (issue_196 §10). The `trap` part is already fixed (`parse.py:1177`) → https://github.com/getwyrd/nl-shell/issues/212
- Another bug (nl-shell, security): nested backticks and backticks in an unquoted here-doc hide commands and fd-3 redirects (issue_196 §10). Already fixed, so not filed: quoted `export 'SUDO_PROMPT=x'`, fd 3 via `~/3` or `cd /dev/fd`, `[ x > f ]`, non-literal redirect targets → https://github.com/getwyrd/nl-shell/issues/213
- Checked and already tracked: "English that still reaches the shell" (issue_108 §10) is nl-shell#40.
- Other open Act item: router test gaps, where rule 4's `.lower()` is untested and 16 of 18 `SHELL_METACHARACTERS` aren't pinned (issue_108 §10). Not filed, because #40 replaces the router. Owner: human. Next step: decide whether to file it or drop it.
- Other open Act item: record the proposal-rejection ruling (Rule 1 vs policy-gate §1.2) on nl-shell#196 or as a spec edit (issue_196 §10). Owner: human, since the ruling text should be the human's.
- Other open Act item: nl-shell#198 says "Depends on: child-1, child-2". Since #197 split into #204–#206, that label is ambiguous. Point it at #204 (issue_197 §10). Owner: human.
- Other open Act item: build nl-shell#191 (the differential parser test) before #204–#206? A scheduling call (issue_196 §10). Owner: human. At the next review, check how many rounds #204–#206 needed. If it was many again, consider a planner delta: a slice whose correctness means "agrees with bash" names a differential test in its success criterion.
- Carried over from 2026-10-15, still open: the comments for nl-shell#144 (mixed-script descope, Unicode 16.0.0 pin) and #155 (2026-10-21 P1–P5 decision) haven't been posted. Owner: human.

## How effectiveness will be judged
- The 2026-10-15 criteria still apply, unchanged. Judge them once nl-shell-pdca#23 and pdca-harness#758–#761 land and are re-rendered.
- The next review should find #209–#213 closed or scheduled, and should not see these defects again in the gate children (#204–#206).

# Act review — 2026-12-06 — cycles considered: issue_80, issue_94, issue_139, issue_191, issue_20, issue_76, issue_78

## What the cycles' records exposed
- **Leaf sandbox denies loopback sockets.** This hit all 7 cycles: the §6 "external dependency: loopback/ipv4/local-sockets" entry. There was never an automated whole-suite T3 green, and issue_80's C4 positive control couldn't be proved. It started when Do moved to Codex. Already owned by pdca-harness#973, which is still open.
- **Size backstop misfires.** issue_20 is a docs-only 313-line ADR that took 5 rounds. In issue_76, the rounds were directed by the human for security. issue_94 is docs-only and took 4 rounds. Owned by #719 and #556. The new data points went on #719.
- **The brief contradicts a cited ADR, or its Scope excludes what the criterion needs.** issue_76 (ADR-0015 `keep_credentials`), issue_191 (ADR-0029 word lexing) and issue_78 (a gate API change excluded by Scope). The plan advisory caught all three before Do (6–8 findings, brief revised), so the gate works, but each cost a revision. This is close to #759, so the pattern and a proposed planner self-check went there as a comment.
- **C4 unverifiable on docs-only slices** (issue_20, issue_94). This is the intended human confirmation. #691 is related upstream.
- **T5 prior art in a one-commit target.** Still in every cycle. Owned by #575.
- **Fitness-to-purpose: slices proven only on fixtures and unreachable from the shipped CLI** (issue_76, issue_78). This isn't a process gap. Live execution is a planned piece of work, already scheduled as nl-shell#266.

## Process deltas
No delta warranted. Each recurring class maps to an open upstream issue (#973, #719/#556, #759, #575, #691). None has landed, so an instance-side workaround now would be forced.
- Comment on pdca-harness#719 (size backstop: docs-only and human-directed rounds) → https://github.com/eduralph/pdca-harness/issues/719#issuecomment-7491000159
- Comment on pdca-harness#759 (criterion vs. cited ADR / Scope self-check) → https://github.com/eduralph/pdca-harness/issues/759#issuecomment-7491000678

## Follow-ups routed (not process deltas — work handed to an owner)
- Another bug (nl-shell): the allowlist's network rule defers `df` but not path readers on NFS/autofs paths (issue_139 §10). Cross-linked on #198 → https://github.com/getwyrd/nl-shell/issues/271
- Another bug (nl-shell): the mixed-script gate rejects ordinary multilingual text in quoted arguments (issue_191 §10). Cross-linked on #191 → https://github.com/getwyrd/nl-shell/issues/272
- Another bug (bashwalker): `сurl=1 ls` is reported as a prefix assignment, but bash runs `сurl=1` as the command, exit 127, checked locally (issue_191 §10) → https://github.com/getwyrd/bashwalker/issues/57
- Another bug (bashwalker): literal words in `for…in`, `case` patterns, `[[ ]]`, `a=(…)` and here-doc bodies aren't published (issue_191 §10) → https://github.com/getwyrd/bashwalker/issues/58
- Another bug (nl-shell): 8 known ADR-0030 gaps to settle with test vectors (issue_20 §10). Cross-linked on #11 and #18 → https://github.com/getwyrd/nl-shell/issues/273
- Checked and already tracked: issue_78's live execution, output mirroring and `sudo -k` are in nl-shell#266. issue_94's architecture wording is in nl-shell#253.
- Added to an existing nl-shell issue: issue_76's live `@@`-loop cleanup adapter and its test clean-up (private attributes → constructor). The human decided #266 covers it → https://github.com/getwyrd/nl-shell/issues/266#issuecomment-7491119314
- Closed carry-over from 2026-10-15: posted the mixed-script descope and the Unicode 16.0.0 pin on nl-shell#144 → https://github.com/getwyrd/nl-shell/issues/144#issuecomment-7491118130
- Closed carry-over from 2026-10-15: posted the 2026-10-21 P1–P5 privilege-rule decision on nl-shell#155 → https://github.com/getwyrd/nl-shell/issues/155#issuecomment-7491118762
- Carried over, still open: on #198, "child-1, child-2" should point to #204 (since 2026-10-26). Owner: human.
- Process-delta ledger (`process/act-ledger.json`): every signal stays `open`. The new loopback signal maps to pdca-harness#973. The new docs-only C4 signal maps to #691.

## How effectiveness will be judged
- After #973 lands and the instance is re-rendered, the "external dependency: loopback" class should drop to 0 for Codex-built bundles.
- After #719 lands, docs-only slices (like issue_20 and issue_94) shouldn't get split advice on round count alone.
- At the next review, check that #271–#273 and bashwalker#57/#58 are scheduled or closed. The issue_191 word gaps shouldn't recur in #191's next slice.

# Act review — 2026-12-11 — cycles considered: issue_182, issue_278, issue_280, issue_204, issue_205

## What the cycles' records exposed
- **C4 doesn't count the triage-bot tests as tests** (issue_182 and issue_278, 2 of 2 triage cycles). Both patches shipped `.github/triage/test_triage_priority.py`, but `engine/scripts/run-verify.sh:136-141` only counts `tests/test_*.py` and treats `.github/*` as non-behavioral. So C4 said "patch ships no test", and both times the maintainer reproduced red→green by hand (§6).
- **Open-ended security slices don't converge.** issue_204 ran about 25 iterations, compared with issue_196's 8. Each adversary round found a new bypass spelling (the `/usr/bin/X11` alias, `kill -9 " -1"`), and a human finally signed off with accepted gaps (§6, §10). This meets the trigger the 2026-10-26 entry set for #204–#206.
- **Still recurring, already owned upstream (none landed):**
  - loopback sockets in every Codex-built bundle (204, 205, 280) → pdca-harness#973
  - size backstop on 6 KB / 2 rounds (issue_280) → #719, #556
  - T5 prior art → #575
  - a brief contradicting the tracker or a sibling spec (204, 205; the plan advisory caught both before Do) → #759
  - the split confirmation on issue_205 is the intended human confirmation
- **nl-shell-pdca#23 (T2 path list) has landed and works.** On issue_280, T2 correctly reported the parser swap (`pyproject.toml`) as unverifiable.
- **Seen once, so no delta yet:** the ADR-required 0.1.5→0.2.0 verdict diff existed only in `build-notes.md`, which the reviewer never sees, so the reviewer couldn't check it (issue_280 §6).

## Process deltas
Filed with the human's agreement, not applied in this session:
- Gates: C4 counts `.github/triage/test_*.py` as tests and `.github/triage/*` as production. It also keeps those tests in place on the red leg, and adds a case in `engine/tests/test_run_verify.py`   (`engine/scripts/run-verify.sh:136-141`, `:186`) → https://github.com/getwyrd/nl-shell-pdca/issues/67
- Agent role prompts: a slice whose correctness means "agrees with bash" or "rejects every spelling" names a bounded adversarial corpus or a differential oracle in its criterion. Findings outside that corpus become follow-up issues, not another Do round   (`agents/planner.md`, `agents/plan-reviewer.md`) → https://github.com/eduralph/pdca-harness/issues/1155. Cross-linked on #719 → https://github.com/eduralph/pdca-harness/issues/719#issuecomment-7661065100

## Follow-ups routed (not process deltas — work handed to an owner)
- Another bug (nl-shell, security): the `/usr/bin/X11` and `/bin/X11` directory aliases bypass the elevation rules behind unknown wrappers (issue_204 §6/§10) → https://github.com/getwyrd/nl-shell/issues/286
- Another bug (nl-shell): `kill -9 " -1"` is classed mutating, not destructive (issue_204 §6/§10) → https://github.com/getwyrd/nl-shell/issues/287
- Another bug (nl-shell): `test_reference_live_usage` fails instead of skipping under no_new_privs / no-audit sandboxes (issue_204 and issue_205 §6) → https://github.com/getwyrd/nl-shell/issues/288
- Added to an existing nl-shell issue: `trap` and `BASH_ENV` code runs immediately in a child `bash -c`, so #206 should own that case too (issue_205 §10) → https://github.com/getwyrd/nl-shell/issues/206#issuecomment-7661068645
- Checked and already tracked: issue_182's uncovered modules (nl-shell#275) and untested guards (#276), and issue_278's `security` flag wording and tie-break (#279).
- Other open Act item: evidence a criterion requires must land in a reviewer-visible artifact (patch, test or PR description), never only in `build-notes.md` (issue_280). Owner: Act. Next step: if it recurs at the next review, file a planner delta upstream.
- Carried over, still open: on #198, "child-1, child-2" should point to #204 (since 2026-10-26). Owner: human.
- Process-delta ledger (`process/act-ledger.json`): every signal stays `open`. The new `ipv4-loopback-listener` signal maps to pdca-harness#973.

## How effectiveness will be judged
- After nl-shell-pdca#67 lands, the next triage-bot bundle should get a C4 PASS/FAIL, not "patch ships no test", with no manual reproduction at sign-off.
- After pdca-harness#1155 lands and is re-rendered, #205/#206-style gate slices should name a corpus in their criterion and converge in far fewer rounds. Out-of-corpus findings should show up as filed follow-ups.
- Still open from earlier reviews: #973 (loopback → 0) and #719 (no split advice on round count alone).

# Act review — 2026-12-13 — cycles considered: issue_284, issue_285, issue_289, issue_291, issue_292

Reviewed the five December 13 freezes against the 43-cycle Act index and the earlier reviews above.

## What the cycles' records exposed

- All five bundles carry socket restrictions in §6. The final T3 gate records passes for #289, #291 and #292 in §4. In #291 and #292, the advisory reviewers explicitly cite the separate gate log in §5. The two split parents record T3 as N/A for the close disposition. The remaining runner limitation is already tracked in [pdca-harness#973](https://github.com/eduralph/pdca-harness/issues/973).
- The size backstop advised splitting after 2 rounds on #289 and #291 and 5 on #292. #289 was a 6 KB dependency update with a test-oracle repair. The batch also shows why bounded acceptance cases matter. The earlier parent briefs used open-ended criteria, while #291 and #292 record specific public-classifier cases and red-to-green results in §§1 and 3. Sizing and bounded criteria already have upstream owners. [pdca-harness#719](https://github.com/eduralph/pdca-harness/issues/719), [#556](https://github.com/eduralph/pdca-harness/issues/556), [#1155](https://github.com/eduralph/pdca-harness/issues/1155)
- Plan advisories for #284, #285, #291 and #292 report missing tracker material in §6. That blocked checking the prerequisites and the rationale for putting shared work limits in #291. Tracker inputs for split children and independently verifiable prior-art evidence have existing upstream reports. [pdca-harness#761](https://github.com/eduralph/pdca-harness/issues/761), [#575](https://github.com/eduralph/pdca-harness/issues/575)
- #291 and #292 both declare the data surface alongside implementation and normative documentation changes (`results/issue_291/brief.md:13`, `results/issue_292/brief.md:14`). Both summaries include code, conformance and security review in §5. These sibling bundles establish a declaration mismatch. They supply no evidence that a required review was missed.

## Process deltas

No delta warranted. The recurring runner, sizing, criteria and evidence gaps already have open upstream owners. Carry the surface declaration forward to check against actual review routing in an unrelated mixed-surface bundle.

## Follow-ups routed

- Another bug (nl-shell). The confirmation can imply the interactive shell will change when the state change is confined to a child Bash process (#291 §§6 and 10). Filed [nl-shell#303](https://github.com/getwyrd/nl-shell/issues/303).
- Another bug (nl-shell test coverage). Add defensive regression coverage for launcher context and stdin policy loading (#291 and #292 §10). Filed [nl-shell#304](https://github.com/getwyrd/nl-shell/issues/304).
- Design issue for the maintainer to schedule. Decide whether to separate the top-level work limits from recursive assessment limits. The decision changes the supported length and complexity of direct commands and the limits inherited by the stdin classifier (#291 §10).
- Existing nl-shell owners. Live command lookup and protected variables belong with [nl-shell#192](https://github.com/getwyrd/nl-shell/issues/192) and [#206](https://github.com/getwyrd/nl-shell/issues/206). The launcher rollout decision belongs with the maintainer, informed by the environment and working-directory issues [#295](https://github.com/getwyrd/nl-shell/issues/295) and [#296](https://github.com/getwyrd/nl-shell/issues/296).
- Tracker lineage verified. GitHub lists #291 as a child of [nl-shell#284](https://github.com/getwyrd/nl-shell/issues/284). [nl-shell#301](https://github.com/getwyrd/nl-shell/issues/301) is available and belongs to [#285](https://github.com/getwyrd/nl-shell/issues/285). Use #284 and #291 for the command-string lineage.
- Open Act item. Review advisory carry-forward on the next gate slice. The final #291 summary cites public-classifier parity tests, the pinned walker API exercised in T3, and the C4 red leg in §5. The #291 Plan questions remain visible in §6. The maintainer can use the current brief and linked controls to resolve any remaining coverage question through [nl-shell#304](https://github.com/getwyrd/nl-shell/issues/304). Act owns checking whether later summaries make the status of earlier findings clear.
- Open Act item. Verify that a mixed code, policy and spec brief reaches its required reviewers, using the next unrelated mixed-surface bundle. Act owns the comparison.
- Carry-over. The #280 evidence issue did not recur in the same form. In #289, independent Rule 2 red-to-green evidence sits in the frozen §5 even though the automated C4 red leg covers the pin. The maintainer still owns updating the dependency wording in [nl-shell#198](https://github.com/getwyrd/nl-shell/issues/198), carried forward from the December 11 review.

## How effectiveness will be judged

- On the next split family, check that each advisory receives the relevant tracker record and each acceptance criterion names concrete public-interface cases.
- After the runner and sizing fixes land, check whether advisory socket-limit reports drop and small slices stop receiving split advice based on round count alone.
- At the next review, check the status of #303 and #304 and whether an unrelated mixed-surface bundle confirms a reviewer-routing gap.

# Act review — 2026-12-25 — cycles considered: issue_295, issue_298, issue_300, issue_301, issue_305

Reviewed the five cycles frozen since the 2026-12-13 review. issue_299 was closed `wontfix` during Plan and has no completed cycle to learn from. nl-shell#299 itself is still open.

## What the cycles' records exposed

- **The provider's safety filter blocked 12 Codex reviews** in 4 of the 5 bundles: 11 of 30 security-review runs (298: v1, v2, final; 300: v2, v3; 301: v3, v6, v7; 305: v6, v8, v9) and 1 of 30 reviewer runs (301: final). Each matches a Codex session that ended with `cyber_policy`. The sessions opened say the account is approved but the session was not authenticated with an authorized hardware key. The bundles show only a failed leaf, and §6 calls it "substantive — needs a human". Already owned: [pdca-harness#1105](https://github.com/eduralph/pdca-harness/issues/1105) (classify the refusal) and [#1126](https://github.com/eduralph/pdca-harness/issues/1126) (the error log omits the cause).
- **Record gap.** The frozen final artifacts say NOT COMPLETED for issue_298's security review and issue_301's reviewer, with §6 ticked. A Codex re-run for 301 seems to have finished outside the bundle; its result was not recorded there. This is a note on the record, not on the disposition.
- **The plan reviewer took the harness's own feature number for the issue under review.** On 295, 298 and 300 it reported that its instructions named #301. The heading at `agents/plan-reviewer.md:1` says "issue #301". issue_284's advisory shows the same misreading.
- **Gate slices still converge slowly.** The five took 3, 5, 4, 8 and 10 review rounds, with later rounds finding new spellings of the same class. issue_305 gained a stopping rule only in its last brief (`results/issue_305/brief.md:244`). This is further evidence for [pdca-harness#1155](https://github.com/eduralph/pdca-harness/issues/1155), still open.
- **Still recurring, already owned upstream:** the size backstop on all five ([#719](https://github.com/eduralph/pdca-harness/issues/719), [#556](https://github.com/eduralph/pdca-harness/issues/556)); split children without tracker inputs on 298, 300 and 301 ([#761](https://github.com/eduralph/pdca-harness/issues/761)); T5 prior art ([#575](https://github.com/eduralph/pdca-harness/issues/575), closed 2026-12-25 for 0.61.0, not available here while the instance is on v0.60.0).
- **Earlier deltas.** T2 was correct on all five after nl-shell-pdca#23. nl-shell-pdca#67 is closed, but no triage-bot bundle has tested it yet. No loopback item appears in §6; the builder was Claude, so that does not show pdca-harness#973 is fixed.

## Process deltas

Filed with the human's agreement, not applied in this session:

- Agent role prompts: drop the harness issue number from the headings of the plan-reviewer, adversary, code-review, sizer and splitter prompts (`agents/plan-reviewer.md:1`, `agents/adversary.md:1`, `agents/code-review.md:1`, `agents/sizer.md:1`, `agents/splitter.md:1`; upstream `template/agents/*.md.jinja:1`). Filed [pdca-harness#1306](https://github.com/eduralph/pdca-harness/issues/1306).

## Follow-ups routed (not process deltas — work handed to an owner)

- Another bug (nl-shell). The loader-variable check misses two forms and over-warns on two others (issue_295 §10). Filed [nl-shell#317](https://github.com/getwyrd/nl-shell/issues/317).
- Another bug (nl-shell). A typed here-string script with a root check hides the elevation after it (issue_305 §10). Filed [nl-shell#318](https://github.com/getwyrd/nl-shell/issues/318).
- Another bug (nl-shell, PRs #315 and #316). A `--` in one `find -exec` child drops the later children from partial evidence (issue_301 §10). Filed [nl-shell#319](https://github.com/getwyrd/nl-shell/issues/319).
- Another bug (nl-shell test coverage, PRs #313 and #315). Two real-shell tests check less than they appear to (issue_300 and issue_301 §10). Filed [nl-shell#320](https://github.com/getwyrd/nl-shell/issues/320).
- Added to existing pdca-harness issues: the blocked-review counts on [#1105](https://github.com/eduralph/pdca-harness/issues/1105#issuecomment-8126888180) and the round counts on [#1155](https://github.com/eduralph/pdca-harness/issues/1155#issuecomment-8126888494).
- Another bug (bashwalker). A redirect to a lone `$` hides the command after it in a trusted tree, so nl-shell classes `<<<$ sudo true` as `mutating` with no elevation reason, on `main` too (found through issue_301). Filed publicly at the human's decision: [bashwalker#143](https://github.com/getwyrd/bashwalker/issues/143).
- Open Act item. nl-shell has no issue of its own for that bug. Owner: human. Next step: once bashwalker#143 is fixed and released, move nl-shell's pin and add a regression test.
- Open Act item. Re-authenticate Codex with the hardware key before the next batch. Owner: human. Whether this clears headless runs is untested.
- Open Act item. A review re-run outside the bundle should be recorded in the bundle. Owner: Act. Next step: if it recurs at the next review, file it upstream.
- Open Act item, carried over. All five briefs again declare only the data surface while changing code and spec. No missed review was seen. Owner: Act. Next step: compare with the next unrelated mixed-surface bundle.
- Open Act item, carried over. Old plan-advisory questions still sit in §6 beside the final findings. Owner: Act. Next step: check again at the next review.
- Carried over, still open. nl-shell#198 should point to #204, not "child-1, child-2" (owner: human). Separating top-level from recursive work limits remains a design decision for the maintainer to schedule. nl-shell#303 and #304 are still open.

## How effectiveness will be judged

- After pdca-harness#1306 lands and is re-rendered, plan advisories stop reporting a mismatch with an issue number that comes from the prompt.
- After Codex is re-authenticated, `cyber_policy` failures should drop to 0. If they don't, reconsider which provider runs the security review.
- After pdca-harness#1155 lands, gate slices name a corpus and need fewer rounds, and later spellings appear as filed follow-ups.

# Act review — 2026-12-28 — cycles considered: issue_163, issue_164, issue_165, issue_170, issue_172, issue_173, issue_212, issue_213

Reviewed the eight cycles completed since the 2026-12-25 review. issue_176 is planned but not built, so it is only used below as the first test of a delta.

## What the cycles' records exposed

- **A brief that doesn't name the threat model costs a rebuild.** Four briefs put a threat-model update in Scope (163, 173, 212, 213) and passed T2 in round 1. The other four (164, 165, 170, 172) got T2 `unverifiable` in round 1, and the auto-iterate rebuild was for that finding (§9 of each `iteration-v1/SUMMARY.md`). For 164, 170 and 172 it was the only reason; 165 also lacked an architecture update. In issue_170 the text added to the threat model was itself wrong, which cost a third build.
- **Briefs for spec changes missed the architecture docs.** The plan advisory caught this on 164, 172 and 173, and Check caught it on 165. nl-shell `AGENTS.md` ("Docs currency") requires the update. Related upstream: [pdca-harness#1227](https://github.com/eduralph/pdca-harness/issues/1227), [#759](https://github.com/eduralph/pdca-harness/issues/759).
- **The plan reviewer questioned a correct milestone** on 164, 165, 170 and 173. The maintainer had assigned M0 on 2026-12-09, but `notes.json` had no milestone field.
- **Whether a new outright refusal fits within policy-gate v1** came up in §6 of both gate cycles (212, 213). The spec doesn't say. Routed below.
- **Still recurring, already owned upstream (this instance is on v0.60.0):** slow convergence, with 5 builds for issue_212 and 4 for issue_163 ([#1155](https://github.com/eduralph/pdca-harness/issues/1155)); split advice from the round count alone, on a 6.6 KB patch in issue_170 ([#719](https://github.com/eduralph/pdca-harness/issues/719)); prior-art questions in every bundle ([#575](https://github.com/eduralph/pdca-harness/issues/575), closed for 0.61.0); items from earlier rounds repeated in §6 ([#642](https://github.com/eduralph/pdca-harness/issues/642), closed for 0.61.0).
- **Earlier criteria.** All 24 reviewer runs and 24 security-review runs completed, with no provider refusal (12 last time). The records don't show why: the reviewer model changed on 2026-12-25, and whether Codex was re-authenticated is not recorded. pdca-harness#1306 is still open, so its effect can't be judged.

## Process deltas

Applied in this session with the human's agreement (working tree, not yet committed):

- Ruleset: a brief that touches a path T2 watches says in Scope which threat-model lines the patch updates, or "threat model: no change, because …". A brief that changes a spec does the same for the architecture docs. (`docs/INTEGRATION.md` §6, "Required project-specific frontmatter/sections")
- Plan source: fetch `milestone` with the tracker issue. (`pdca.toml`, `fields` of the `github` `[[plan.source]]`) Suggested upstream as the default: [pdca-harness#1309](https://github.com/eduralph/pdca-harness/issues/1309).

## Follow-ups routed (not process deltas — work handed to an owner)

- Another bug (nl-shell). Ctrl-C just after the model answers still ends the REPL (issue_170 §10). Filed [nl-shell#330](https://github.com/getwyrd/nl-shell/issues/330).
- Another bug (nl-shell docs). Two pty-protocol v1 statements don't match the code (issue_163 and issue_173 §10). Filed [nl-shell#331](https://github.com/getwyrd/nl-shell/issues/331).
- Design issue. Is a new outright refusal compatible within policy-gate v1? (issue_212 §10, issue_213 §6) Owner: human. Filed [nl-shell#332](https://github.com/getwyrd/nl-shell/issues/332).
- Design issue. Is the wider `sudo` feed refusal worth its cost? (issue_212 §10) Owner: human. Filed [nl-shell#333](https://github.com/getwyrd/nl-shell/issues/333).
- Another component (bashwalker), then nl-shell. bashwalker reports each command's stdin on lines with `exec`, and the gate then drops its own `exec` logic (issue_212 §10, the route the human chose). Filed [bashwalker#202](https://github.com/getwyrd/bashwalker/issues/202) and [nl-shell#334](https://github.com/getwyrd/nl-shell/issues/334).
- Added to existing nl-shell issues: the `CHLD` trap variant on [#150](https://github.com/getwyrd/nl-shell/issues/150#issuecomment-8162074737) (issue_173 §10), and "#121 before live execution" on [#266](https://github.com/getwyrd/nl-shell/issues/266#issuecomment-8162075249) (issue_172 §10).
- Added to existing pdca-harness issues: convergence counts on [#1155](https://github.com/eduralph/pdca-harness/issues/1155#issuecomment-8162073969) and split-advice cases on [#719](https://github.com/eduralph/pdca-harness/issues/719#issuecomment-8162074349).
- Checked and already tracked: the issue_213 §10 follow-up is covered on [nl-shell#321](https://github.com/getwyrd/nl-shell/issues/321).
- Open Act item. The issue_213 reviews mention further forms and withhold the details. Owner: human. Next step: check whether nl-shell#321 covers them all; if not, report privately under nl-shell `SECURITY.md`. Keep details out of this log.
- Open Act item. issue_176's Scope names no threat-model change, although it touches a T2 path. Owner: human. Next step: settle that line in the brief before Do.
- Open Act item, updated. bashwalker#143 is fixed and 0.3.0 is released. Owner: human. Next step: add a regression test for it with the pin move in nl-shell#321.
- Open Act item. Record whether Codex was re-authenticated with the hardware key. Owner: human.
- Carried over. No review re-run outside a bundle was needed this time, so nothing to file; keep watching. The briefs again declare one surface (`cli` or `data`) while changing code and spec, and no missed review was seen. Owner: Act.
- Carried over, still open. nl-shell#198 should point to #204, not "child-1, child-2" (owner: human). Separating top-level from recursive work limits remains a design decision for the maintainer. nl-shell#303 and #304 are open.
- Process-delta ledger (`process/act-ledger.json`): signals stay `open`. The architecture-update signal maps to the `docs/INTEGRATION.md` delta; mark it resolved once new briefs show it works. The two new-refusal and plan-advisory signals need no process delta.

## How effectiveness will be judged

- In the next 5 cycles whose brief is written after today, no round-1 rebuild should be caused only by a missing threat-model or architecture update. If a brief says "no change, because …" and Check still rebuilds for it, look at how the reviewer tags that finding.
- Plan advisories on newly fetched issues should no longer report an assigned milestone as unconfirmed.

# Act review — 2026-12-29 — cycles considered: issue_321, issue_171, issue_176, issue_198, issue_24, issue_338, issue_339

Reviewed the seven cycles completed since the 2026-12-28 review.

## What the cycles' records exposed

- **A dependency can be present on the host and out of reach for Do.** issue_24 needed captures from the reference VM. The doctor row (`pdca.toml:936`) passes on the host, but the builder reported in rounds 1 to 3 that its sandbox could not reach libvirt. Both auto-iterate rebuilds still ran, and round 2's patch was empty. The bundle was finished once the captures were put in it. issue_80 had a similar mismatch with GitHub access. `dependency_halt` would not have helped: it runs the same host check and would have refuted the builder's correct claim.
- **Two overlapping pairs were not declared.** issue_24 and issue_198 both changed `docs/design/architecture/05-building-block-view.md`; issue_339 and issue_198 both changed `src/nl_shell/gate/rules.py`. Owned by [pdca-harness#869](https://github.com/eduralph/pdca-harness/issues/869).
- **Reviewer C4 rows that ask for a human decision went to the builder** in rounds 1 and 2 of issue_171 and issue_338, never as the only reason. Owned by [#691](https://github.com/eduralph/pdca-harness/issues/691).
- **Slow convergence.** The seven took 3 to 5 builds each. issue_176 took 5, because its brief promised something the protocol can't deliver, until a re-plan narrowed it. Owned by [#1155](https://github.com/eduralph/pdca-harness/issues/1155).
- **Still recurring, already owned upstream:** the size backstop (six of the seven final summaries, [#719](https://github.com/eduralph/pdca-harness/issues/719)) and prior-art questions ([#575](https://github.com/eduralph/pdca-harness/issues/575), closed for 0.61.0; this instance is on v0.60.0).
- **The 2026-12-28 deltas.** No round-1 rebuild was caused only by a missing threat-model or architecture update. Only three of these briefs (171, 338, 339) were newly written after that review, so the 5-cycle criterion stays open. The milestone is now fetched. The advisory on issue_339 questioned M0 correctly, because that issue had no milestone.

## Process deltas

Applied in this session with the human's agreement:

- Ruleset: if Do needs output from the VM, GPU or network, the operator captures it into the bundle before Do starts, and the brief names those files. A passing doctor row only shows that the host has the environment. (`docs/INTEGRATION.md:249-252`, rule nl-shell-pdca-C7, step 1)

No delta or follow-up for auto-iterate: the human is already reworking it.

## Follow-ups routed (not process deltas — work handed to an owner)

- Added to existing nl-shell issues: what issue_198 leaves for the installed policy, on [#12](https://github.com/getwyrd/nl-shell/issues/12#issuecomment-8213899788); the sudo-rs prompt wrapping and erase sequences from issue_24, on [#13](https://github.com/getwyrd/nl-shell/issues/13#issuecomment-8213900223).
- Added to existing pdca-harness issues: the two undeclared overlaps on [#869](https://github.com/eduralph/pdca-harness/issues/869#issuecomment-8213900638) and the build counts on [#1155](https://github.com/eduralph/pdca-harness/issues/1155#issuecomment-8213900985).
- Filed on 2026-12-30, with the human's agreement:
  - [nl-shell#350](https://github.com/getwyrd/nl-shell/issues/350), bug: the teacher client accepts a negative chunk size, so one read can exceed its byte limit (`src/nl_shell/teacher_client.py:639`; issue_171 §10; reproduced on `main` at 2ea4d5e: a read of 800 returned 32,718 bytes).
  - [nl-shell#351](https://github.com/getwyrd/nl-shell/issues/351), bug: an over-limit `Content-Length` is shown uncut in the error (`src/nl_shell/teacher_client.py:616-620`; issue_171 §10; reproduced on `main`: a 4,349-character message).
  - [nl-shell#352](https://github.com/getwyrd/nl-shell/issues/352), enhancement: `rules.load` reads `target.toml` and `commands.toml` with no size limit on every `classify` call (issue_198 §10; read in the code on `main`).
  - [nl-shell#353](https://github.com/getwyrd/nl-shell/issues/353), bug, PR #345: an unfinished record on fd 3 shows the prompt hook's text (issue_176 §10; 3 of 3 runs at sign-off, not repeated here).
  - [nl-shell#355](https://github.com/getwyrd/nl-shell/issues/355), bug, PR #349: a literal `@` in a quoted substitution causes a false refusal (`_one_argument` in `rules.py`; issue_339 §10; reproduced on the PR branch at 56f06f5 with bashwalker 0.3.0).
  - [nl-shell#354](https://github.com/getwyrd/nl-shell/issues/354), bug, PR #349: a directory change by `env -C` or `find -execdir` in front of a shell opener is not seen (issue_339 §10; reproduced on the PR branch; not a regression). The human agreed to file it publicly.
  - [pdca-harness#1321](https://github.com/eduralph/pdca-harness/issues/1321): dependency probes, and `dependency_halt`, check the host and not the sandbox of the leaf that needs the dependency.
- Checked and already tracked: the issue_321 §10 follow-ups are [bashwalker#203](https://github.com/getwyrd/bashwalker/issues/203), [nl-shell#335](https://github.com/getwyrd/nl-shell/issues/335) and [#336](https://github.com/getwyrd/nl-shell/issues/336).
- Corrected on the draft PRs on 2026-12-30, at the human's request: [#344](https://github.com/getwyrd/nl-shell/pull/344) links nl-shell#350 and #351 in the threat model (1759aca); [#346](https://github.com/getwyrd/nl-shell/pull/346) says that only the allowlist step skips `target.toml`, in policy-gate v1 §6 and the test comment (8af221c); [#347](https://github.com/getwyrd/nl-shell/pull/347) notes the colour codes left out of the `pkexec` quote (ce8ca24). These commits came after sign-off, so the bundles' `patch.diff` files don't contain them.
- Open Act item. Owner: human. PRs #346 and #349 conflict, so whichever merges second needs a rebase and a new test run.
- Closed carry-over: which parent nl-shell#198 depends on no longer matters. #204 is merged, and issue_198 was built on it.
- Carried over, not re-examined unless noted: the withheld gate forms (now nl-shell#336), whether Codex was re-authenticated, separating top-level from recursive work limits, the single declared surface, and nl-shell#303 and #304 (both still open).
- Process-delta ledger (`process/act-ledger.json`): every signal stays `open`. The reference-VM signal maps to the C7 delta above; mark it resolved once a VM slice shows that it works.

## How effectiveness will be judged

- The next slice that needs the VM, GPU or network should have its captures in the bundle before Do, and no round should end on "the sandbox can't reach it".
- The 2026-12-28 criteria still apply. Judge the threat-model and architecture one after two more newly written briefs.

## Addendum — 2026-12-30 — issue_11 (not a completed cycle)

Raised by the human after the review. issue_11 was in the same flow run but never completed, so the entry above does not mention it.

- **What happened.** The driver started the builder 25 times on issue_11 (`results/issue_11/loop-telemetry.json`), between 2026-12-29 and 2026-12-30. No attempt left a patch in the bundle. The brief opens with a hold: "Do not start Do until #20's approved filtering rules are on the build base and a maintainer resolves the conflicting cwd trust rules" (`results/issue_11/brief.md:3`).
- **Why it repeated.** The hold is prose, and the driver acts only on fields such as `Depends on`. The PR for #20's rules (getwyrd/nl-shell#269, ADR-0030) merged on 2026-12-07 and its bundle is COMPLETE, so the dependency edge no longer held issue_11, although the #20 issue itself is still open. The builder stopped at the hold, the bundle stayed PLANNED, and the next pass started it again. Several of the builder's closing messages said that a rerun would stop at the same point.
- **What it exposed.** A brief can wait for a human decision in a way the driver cannot see, and a build that stops without a patch is retried with nothing changed.

Open items (no process delta decided yet):

- Owner: human. Decide which cwd trust rule holds, ADR-0016's or issue #11's, and settle the ADR-0030 gaps in [nl-shell#273](https://github.com/getwyrd/nl-shell/issues/273). Then re-plan issue_11 and remove the hold. Consider a separate issue for the ADR-0030 secret filter. Leave issue_11 out of flow runs until then.
- Next Act review: decide whether pdca-harness needs an issue for a hold the driver can read, and for not restarting a builder that stopped without a patch on an unchanged brief. No such issue was found in a brief title search on 2026-12-30.

Judge it by this: no later flow run starts a builder on a brief that is waiting for a human decision.
