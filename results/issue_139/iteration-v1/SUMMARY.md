# Result — issue 139 / ubuntu-read-only-allowlist

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Deliver reviewable Ubuntu 26.04 read-only policy data and record the conditions for trusting it before any runtime consumer enables it.
- Success criterion: The shipped Ubuntu TOML parses using only policy-gate/v1 §6.2 entry fields; an independent fixture pins the reviewed command words and exact option/operand constraints and excludes prohibited shapes. The spec or adjacent comments record the decisions affecting the data and whole-folder trust for #12; the T2 finding is resolved separately in this brief.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: `targets/ubuntu-26.04/allowlist.toml`, its test-only parse and conformance fixture, §6 or adjacent policy comments recording the tracker decisions, and a threat-model entry for the whole target folder. Out of scope: a production parser/loader or integrity enforcement, enabling live read-only decisions, changing §§2–5 or §7, implementing environment isolation, or modifying the PDCA render.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (1 of 1 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: targets/ubuntu-26.04/allowlist.toml
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 29 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** issue #139 (ubuntu-read-only-allowlist). Ship reviewable policy-gate/v1 §6.2 read-only allowlist data for `targets/ubuntu-26.04/allowlist.toml`, plus a literal conformance fixture. Record the trust boundary a future consumer (#12/#198) must enforce, both next to the data and in the threat model's Trusted list. No runtime consumer is enabled.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | brief.md gives a falsifiable success criterion: the TOML parses using only §6.2 fields, and a literal fixture pins the reviewed words, the forbidden shapes and the omissions. Its scope and out-of-scope list are explicit. Every cited anchor grounds at $PDCA_TARGET: `docs/design/specs/policy-gate/v1.md:140`–185 (§6) and 239–244 (Versioning), `src/nl_shell/targets.py:1`–12 and 27, `src/nl_shell/gate/rules.py:26`–28, `src/nl_shell/gate/live.py:12`–19, and `.oss-scanner/threat_model.md:97`–109. |
| C2 Reproduction (red pre-fix) | PASS | No C2 gate is configured. I reproduced the red leg myself: with only `targets/ubuntu-26.04/allowlist.toml` stashed and the test kept, `tests/test_target_allowlist.py:102` fails with "missing Ubuntu policy data". That matches the brief's red-on-main premise, since the base target folder has only target.toml, sensitive.toml, gate-vectors.toml and prompts. |
| C3 Change | PASS | patch.diff touches exactly the three in-scope paths: the new allowlist, the new test and the threat model's Trusted list. It does not touch spec §§2–5 or §7, the loader or the gate floors. Merge note for the human: #17, #20 and #76 also edit `.oss-scanner/threat_model.md`, so serialize on that file only. |
| C4 Verification (red→green) | PASS | gate-logs/C4-verify.log shows green 1/1 and red 1/1 (exit 0). My own re-run at $PDCA_TARGET agrees: red with only the data removed (AssertionError at test:102), green with the patch (1 passed, Python 3.14.4). |
| C5 Causal adequacy | PASS | This is a data-only slice. It adds no capability probe or runtime guard, so the symptom-guard smell-test does not fire. The fail-closed floors at `src/nl_shell/gate/rules.py:26`–28 (everything `mutating`) and `src/nl_shell/gate/live.py:12`–19 are unchanged, so no command becomes read-only today. The test compares against literal expected entries (`tests/test_target_allowlist.py:124`), not values derived from the TOML. |
| T1 Structure | PASS | No T1 gate is configured. The file sits at the path §6.1 requires, `targets/<id>/allowlist.toml`. The test lives in `tests/` and runs under unmarked host pytest. Every entry is checked against the §6.2 key set (`tests/test_target_allowlist.py:117`–118). |
| T2 Shape | PASS | gate-logs/T2-threat-model.log: "security-relevant paths touched and the threat model updated". The Trusted-list addition sits at `.oss-scanner/threat_model.md:110`–119 and covers the whole target folder: target.toml with its package-owner query, allowlist.toml, sensitive.toml, prompts and conformance inputs. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: 1411 passed, 1 skipped (exit 0) on the patched worktree. The only warnings are the existing forkpty DeprecationWarnings in test_session, which are unrelated to this patch. |
| T4 Contribution | PASS | gate-logs/host-docs.log is green: docs immutability OK, 0 broken links, 0 ADR-index problems. The T4-contribution row is `deferred`, recorded as N/A: pr-description.md is drafted after Check, and that audit re-runs at publish. The brief records the prior-art check by affected path (#142, #203/#255, and no open or closed-unmerged PRs touching these paths). I cannot re-run it here, because the target is a single-commit copy with no history or network access. |
| T5 Judgment | NEEDS-HUMAN [impl] | Missed case against the data's own rule: `allowlist.toml` excludes bare `ls -l`, `id`, `whoami` and `groups` because they can trigger network-backed user/group name lookups (NSS), yet `[stat]` is admitted. Bare `stat`, and `stat -c '%U'/'%G'`, do the same lookup. Verified here with uutils 0.10.0, the Resolute version: `stat README.md` prints "Uid: ( 1000/   eddie)". Fix: omit `stat` or record why it is exempt. Related: `ps` honours `PS_FORMAT`, which can select user-name columns and is outside the §7.5 baseline. Either note this next to `[ps]` or defer `ps` too. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Two decisions are owed before any of this data is consumed. (1) The v1 Versioning section (`docs/design/specs/policy-gate/v1.md:239`–244) requires a human security review of every entry, checking how each manual page was translated into data, not just that it matches the fixture. That covers the deliberate narrowing against the §6.4 table: cd/pushd/popd, strings, sort, jq, printf, id/whoami/groups, ss, ip, command, which, apt*, dpkg*, man/less/more, systemctl, journalctl and the GPU tools are all omitted. (2) The brief proposes, for human Check, a root-owned installed-package trust anchor (`.oss-scanner/threat_model.md:110`). It binds #12/#198 and departs from today's checkout-relative `TARGETS_ROOT` (`src/nl_shell/targets.py:27`). Approving it fixes the deployment model live read-only classification will depend on. |
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 139 / ubuntu-read-only-allowlist

Evidence re-run: `tests/test_target_allowlist.py` passes on the patched target (1 passed). The C4 log
(`gate-logs/C4-verify.log`) shows it fails before the fix only because the file is missing
(`ALLOWLIST.is_file()`). The brief asked for exactly that RED, so the red→green proof holds. But it
only proves that the file matches a literal copy of itself (`assert entries == EXPECTED`). It says
nothing about whether the data is fit for the spec it serves. The findings below come from that gap.

- NEEDS-HUMAN [human] — **The data cannot pass policy-gate/v1's own normative conformance vectors.**
  `docs/design/specs/policy-gate/v1.md:248` says each target MUST have its own vectors, run by #12.
  The vectors expect these results:
  - row 1 `ls -la` ⇒ read-only (`v1.md:256`);
  - row 28 `systemctl status ssh` ⇒ read-only (`v1.md:283`);
  - row 41 `grep -r token ~/src` ⇒ read-only (`v1.md:297`);
  - row 52 `ls /dev` ⇒ read-only (`v1.md:308`).

  With this data each of these is `mutating`:
  - `-l` is deliberately absent at `targets/ubuntu-26.04/allowlist.toml:37` (the NSS rationale);
  - `systemctl` is omitted (`allowlist.toml:319`);
  - `-r` is not among the grep flags (`allowlist.toml:160`–163).

  Each narrowing may be defensible under §6.3, but together they make the v1 Conformance table
  unsatisfiable. #12/#198 will inherit a contradiction between the spec's vectors and the reviewed
  data. A human must decide which yields: change the vectors (a spec/versioning decision) or the data.
  The brief and check-gates never mention the Conformance table, and the fixture never cross-checks
  it, so the reviewer could not have caught this.
- NEEDS-HUMAN [impl] — **Under the Ubuntu default aliases, no `ls` or `grep` invocation can ever be read-only.**
  Ubuntu's default `~/.bashrc` sets `alias ls='ls --color=auto'` and `alias grep='grep --color=auto'`.
  §7.1 expands aliases before classing (`v1.md` §7.1), and ADR-0013 says the expansion exists for
  exactly this case (`docs/design/adr/0013-policy-gate-v2.md:65`–66: "without expansion, `ls` would
  always ask").

  Neither `[ls]` (`allowlist.toml:36`–37) nor `[grep]` (`allowlist.toml:160`–163) lists `--color`. So
  a bare `ls`, `ls /dev` or `grep foo f` in the snapshot session classes as `mutating`
  ("option not listed"). The data silently cancels the ADR's stated reason for alias expansion.

  Concrete failing case: the default session plus `ls` ⇒ mutating. Fix: admit `--color` for ls and
  grep (it only changes display), and pin it in the fixture. The fixture should also include the
  default-alias expansions.
- NEEDS-HUMAN [impl] — **`stdin = true` is wrong for commands whose operands are not files, which re-opens the keyboard-sink vector.**
  §6.2 defines `stdin = true` as reading standard input "when given no file operand" (`v1.md:151`).
  Three entries break that assumption:
  - `tr` has no file operands at all (`allowlist.toml:183`–186, `max_operands = 2`, and its own
    comment says "only up to two sets");
  - grep's first operand is the pattern (`allowlist.toml:160`);
  - `cmp` with a single operand reads stdin as its second input (`allowlist.toml:146`–149).

  A consumer that follows §6.2 literally sees `tr a a` or `grep x` as having file operands, so it
  will not apply the terminal-read rule. Concrete failing case:
  `echo -n '[sudo] password for x: '; tr a a`. Both words are allowlisted with in-range operand
  counts, and `tr` reads the terminal. That is the row-20 keyboard sink (`v1.md:275`), which must be
  `mutating`.

  §8.1 would also `realpath` tr's SET operands as if they were paths. By the brief's own rule ("omit
  any form whose … operand … is not representable"), omit `tr`. For grep and cmp, record next to the
  data that the consumer must treat the non-file operand specially. The fixture should pin that
  decision.
- NEEDS-HUMAN [human] — **`history` is admitted without labelling its output as secret.**
  `[history]` (`allowlist.toml:314`–315) makes `history` / `history N` read-only. It echoes earlier
  typed lines such as `export GITHUB_TOKEN=…`, but `env_dumpers` (`targets/ubuntu-26.04/sensitive.toml:15`)
  covers only env/printenv/set/declare/export. So that output would not be labelled `secret`
  (§8.4), unlike `printenv` (row 43).

  `sensitive.toml` is outside the brief's scope. The human must decide whether to add `history` to
  `env_dumpers` in this change, defer `history`, or accept the gap.
- Attempted to refute and could not:
  - The forbidden-shape pins hold: `xxd -r`, `file -C/-z/-p`, `date -s`, `hostname -F/-b`,
    `history -a/-w/-c/-d`, `ss -K/-D`, `sort -T`, `--pre`, `diff -l/--to-file`, `tree -o`.
  - Commands with output files are capped at `max_operands = 1` (`uniq`, `xxd`, and others).
  - `env`/`printenv`/`date`/`hostname` are limited to `max_operands = 0`.
  - The field schema is restricted to §6.2 keys.
  - The classifier floors are untouched (`src/nl_shell/gate/rules.py:27`–28, `src/nl_shell/gate/live.py:15`–19).
  - T3 is green in `gate-logs/T3-suite.log`: 1411 passed.

  Nothing becomes executable or read-only on the shipping base, so the patch carries no live risk
  today. The risks above all land when #12/#198 consume the data.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 139 / ubuntu-read-only-allowlist

**Attacker-reachable inputs this diff touches: none.** The patch adds data (`targets/ubuntu-26.04/allowlist.toml`), a test that only parses that data, and a threat-model entry that applies to future work. No runtime code reads `allowlist.toml`. `src/nl_shell/targets.py:4-6` reads only `target.toml`. The command layer is still the fail-closed stub: `src/nl_shell/gate/rules.py:26-28` returns `mutating`/"not allowlisted" for every simple command. So none of the threat model's untrusted inputs (items 1–11) can make an entry in this file classify a command as read-only today. The T3 log shows the full suite green (1411 passed), and the C4 log shows the new test red before the fix and green after it.

## What I checked

- **The "What must hold" invariant "Nothing that isn't read-only runs without a confirm"**: not reachable. No consumer exists, and the patch does not change the gate floor.
- **The threat-model edit** (`.oss-scanner/threat_model.md:110-119`): it narrows trust, not widens it. Trust is limited to the installed, root-owned `targets/` root. CWD, user configuration and the checkout are excluded. If trust cannot be verified, live eligibility fails closed. The entry is labelled as future work (#12/#198), so it does not claim anything about today's code. That fits the file's rule at :7.
- **Each entry against §6.3** (no network, no running other programs, no writing files, no changes to system state): xxd allows at most one operand and has no `-r`. uniq/cut/column/base64 allow at most one operand. date/hostname/env/printenv allow no operands. There is no `--pre`, `-f`/`--files0-from`, `-c` check mode, `--to-file`, `-l`/`--paginate`, `ss -K`, or `history -a/-w/-c/-d`. printf, sort, strings, jq, apt\*, dpkg\*, pagers, systemctl, journalctl, ip, command and nvidia-smi are left out, with reasons given in comments. The test pins the complete data with a literal `EXPECTED`, so any later loosening turns it red.
- **echo `-e`** can emit escape sequences such as OSC 52. This is already allowed by the spec's `echo … any` row and depends on the rendering filter. The unfiltered §6 mirror is already listed under Known gaps (`.oss-scanner/threat_model.md:325-330`), so this is not a new finding.

## Findings

- NEEDS-HUMAN [impl] — Unrated (latent; no consumer yet. If #198 loads this file as it stands: **Low**, rising to the §6.3 "can open a network connection" class on hosts whose NSS uses the network). `targets/ubuntu-26.04/allowlist.toml:48` admits `[stat]` with no operand limit and allows `-c`/`--format` with any value. GNU stat's default output prints `Uid: ( 1000/ name)` and `Gid: (…/name)`, and the format directives `%U`/`%G` do the same. Both call getpwuid/getgrgid, which is the same NSS lookup the patch uses to exclude `ls -l` (comment at :33) and `id`/`whoami`/`groups` (:354, "can consult network-backed NSS"). The data contradicts its own exclusion rule. Who controls the input: the model's proposal (threat-model item 5). It could be steered by a file name or README (item 2), for example `stat README.md` or `stat -c %U .`. Once a consumer exists, either command would be classed read-only and run unconfirmed while triggering an LDAP/SSSD lookup. To reproduce: on a host with `passwd: files sss`, run `strace -f -e trace=connect stat /etc/hostname` and watch for a connect to the sssd socket. Fix in the data: remove `stat`, or keep it only with `-f`, and record the reason. Either way, add `stat` to the test's `OMITTED` or `FORBIDDEN_OPTIONS`. Alternatively, write down why NSS lookups are acceptable for `stat` but not for `id`. Choosing that alternative needs a human. Toolchain note: I did not run the strace reproducer here; the claim rests on GNU stat's documented default format.
- No other finding. The patch's test covers the friendly path only in the sense that it pins data. There is no attacker-reachable code path that the test could cover, and testing the consumer belongs to #12/#198 as the brief states.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Missed case against the data's own rule: `allowlist.toml` excludes bare `ls -l`, `id`, `whoami` and `groups` because they can trigger network-backed user/group name lookups (NSS), yet `[stat]` is admitted. Bare `stat`, and `stat -c '%U'/'%G'`, do the same lookup. Verified here with uutils 0.10.0, the Resolute version: `stat README.md` prints "Uid: ( 1000/   eddie)". Fix: omit `stat` or record why it is exempt. Related: `ps` honours `PS_FORMAT`, which can select user-name columns and is outside the §7.5 baseline. Either note this next to `[ps]` or defer `ps` too.
- [ ] Validation — fitness-to-purpose — Two decisions are owed before any of this data is consumed. (1) The v1 Versioning section (`docs/design/specs/policy-gate/v1.md:239`–244) requires a human security review of every entry, checking how each manual page was translated into data, not just that it matches the fixture. That covers the deliberate narrowing against the §6.4 table: cd/pushd/popd, strings, sort, jq, printf, id/whoami/groups, ss, ip, command, which, apt*, dpkg*, man/less/more, systemctl, journalctl and the GPU tools are all omitted. (2) The brief proposes, for human Check, a root-owned installed-package trust anchor (`.oss-scanner/threat_model.md:110`). It binds #12/#198 and departs from today's checkout-relative `TARGETS_ROOT` (`src/nl_shell/targets.py:27`). Approving it fixes the deployment model live read-only classification will depend on.
- [ ] **The data cannot pass policy-gate/v1's own normative conformance vectors.** `docs/design/specs/policy-gate/v1.md:248` says each target MUST have its own vectors, run by #12. The vectors expect these results:
- [ ] **Under the Ubuntu default aliases, no `ls` or `grep` invocation can ever be read-only.** Ubuntu's default `~/.bashrc` sets `alias ls='ls --color=auto'` and `alias grep='grep --color=auto'`. §7.1 expands aliases before classing (`v1.md` §7.1), and ADR-0013 says the expansion exists for exactly this case (`docs/design/adr/0013-policy-gate-v2.md:65`–66: "without expansion, `ls` would always ask").
- [ ] **`stdin = true` is wrong for commands whose operands are not files, which re-opens the keyboard-sink vector.** §6.2 defines `stdin = true` as reading standard input "when given no file operand" (`v1.md:151`). Three entries break that assumption:
- [ ] **`history` is admitted without labelling its output as secret.** `[history]` (`allowlist.toml:314`–315) makes `history` / `history N` read-only. It echoes earlier typed lines such as `export GITHUB_TOKEN=…`, but `env_dumpers` (`targets/ubuntu-26.04/sensitive.toml:15`) covers only env/printenv/set/declare/export. So that output would not be labelled `secret` (§8.4), unlike `printenv` (row 43).
- [ ] Unrated (latent; no consumer yet. If #198 loads this file as it stands: **Low**, rising to the §6.3 "can open a network connection" class on hosts whose NSS uses the network). `targets/ubuntu-26.04/allowlist.toml:48` admits `[stat]` with no operand limit and allows `-c`/`--format` with any value. GNU stat's default output prints `Uid: ( 1000/ name)` and `Gid: (…/name)`, and the format directives `%U`/`%G` do the same. Both call getpwuid/getgrgid, which is the same NSS lookup the patch uses to exclude `ls -l` (comment at :33) and `id`/`whoami`/`groups` (:354, "can consult network-backed NSS"). The data contradicts its own exclusion rule. Who controls the input: the model's proposal (threat-model item 5). It could be steered by a file name or README (item 2), for example `stat README.md` or `stat -c %U .`. Once a consumer exists, either command would be classed read-only and run unconfirmed while triggering an LDAP/SSSD lookup. To reproduce: on a host with `passwd: files sss`, run `strace -f -e trace=connect stat /etc/hostname` and watch for a connect to the sssd socket. Fix in the data: remove `stat`, or keep it only with `-f`, and record the reason. Either way, add `stat` to the test's `OMITTED` or `FORBIDDEN_OPTIONS`. Alternatively, write down why NSS lookups are acceptable for `stat` but not for `id`. Choosing that alternative needs a human. Toolchain note: I did not run the strace reproducer here; the claim rests on GNU stat's documented default format.
- [ ] external dependency: local-test-sockets — sandbox denies the IPv4 and Unix-domain listener operations needed by the existing reader and teacher integration tests, so T3 cannot establish a full-suite pass here
- [ ] **Hidden second change: a production loader and trust module.** The brief's scope adds "an independent loader/trust check for future consumption" (brief:12), with anchor, ownership, mode and symlink checks and verification of the opened object (brief:28). Its prior-art line names a new `src/nl_shell/allowlist.py` (brief:17). The issue asks for a data file plus decisions. Its "Done when" items are all about the parse, the tests that pin entries, and decisions written "into the spec or the file". For item 5 it only asks to *decide* the integrity mechanism "before #12 reads the allowlist". Loading belongs to #12: "Blocks the allowlist loading in #12" (notes.json body). The module would also be dead code, because nothing consumes it (`src/nl_shell/gate/rules.py:26-28` ignores all data). Recommend splitting it out, or limiting it to a test-only parse of the TOML plus a written §Trusted decision.
- [ ] **The trust boundary is undefined against the real layout, so the "untrusted ownership" tests have no oracle.** `TARGETS_ROOT` is the repository checkout next to `src/` ("Not packaged yet (#48, #50)", `src/nl_shell/targets.py:27-28`), so it is owned by the user. The brief requires "an explicit trusted deployment anchor" and refuses "untrusted ownership" (brief:28) without saying which owner is trusted (root? the current uid?) or where the anchor is before packaging exists. Requiring root ownership would refuse every dev checkout. Accepting the current uid makes the check weaker than the existing threat model already assumes for user-owned config (`.oss-scanner/threat_model.md:103-104`). The brief must name the trusted owner and the anchor; otherwise Do invents the policy and the tests pin whatever Do invented.
- [ ] **The boundary covers only one file in the folder.** The trust check is scoped to `allowlist.toml`. But `targets.load` already reads `target.toml` with no integrity check (`src/nl_shell/targets.py:156-158`), and `target.toml` names the package-owner query that §7.4 relies on (`docs/design/specs/policy-gate/v1.md:197-199`). `sensitive.toml` and `gate-vectors.toml` sit in the same folder. Issue item 5 is about "Integrity of target **folders**" (`targets/<id>/`), not one file. A threat-model §Trusted entry that covers only the allowlist leaves a sibling file in the same folder as a bypass. The brief should say whether the decision covers the whole folder, and if not, record why.
- [ ] **The item-2 decision is inconsistent: `systemctl` and `journalctl` are kept, but `less` is dropped for env-var reasons.** The thread lists `LESS` among the env vars §7.5 does not check that "make an allowlisted command run another program" (notes.json body, item 2). The brief drops `less`/`more`/`man` (brief:27) but keeps `systemctl` and `journalctl`. On a terminal those spawn `less` as their pager, and §7.5 checks only `SYSTEMD_PAGER`/`PAGER`, not `LESS` or `SYSTEMD_LESS` (`v1.md:201-205`). The brief's own caveat ("A baseline environment match is not a general safety guarantee", brief:27) acknowledges this class without applying it. Either justify keeping them (for example, `--no-pager` required), or drop them under the same rule and record it.
- [ ] **The success criterion is circular for the many "flags" rows.** §6.4 gives only "flags" for `ls`, `ss`, `history`, `hostname`, `date`, `file`, `ps` and others (`v1.md:160-171`), so the "exact reviewed" flag sets will be authored by Do, and the tests then pin Do's own output (brief:6, 26). Nothing independent checks them. Concrete §6.3 violations in those rows that a self-pinning test would not catch: `history -w/-a/-c/-d` (writes or changes state), `ss -K` (kills sockets), `file -C` (writes a compiled magic file), `hostname -F`/`-b` and `date -s`/`--set` (change system state), `sort -T` (writes temp files). The brief should either list negative families for these rows or require that each flag set be derived from a stated source, such as the manual page. "Human review" alone (brief:37) is not a gate.
- [ ] **"Shipped gate still fails closed" cannot fail as scoped.** `rules.classify` returns `mutating` unconditionally (`src/nl_shell/gate/rules.py:26-28`), and `live.resolve` downgrades any `read-only` (`src/nl_shell/gate/live.py:15-19`). The scope does not touch either file. So the before/after classifier test (brief:7) passes trivially and adds no evidence for this change. It only means something as a regression tripwire. Say so, rather than counting it as proof that "no authority is enabled".
- [ ] **The T2 claim cannot be verified on the target, and the brief asks Do to record it.** The brief says "The current advisory T2 script already includes `targets/*/*.toml`" and asks Do to "Record that T2 covers the target TOML already" (brief:17, 29). No T2 or threat-model-gate script exists in the target repo: Grep for `targets/` in `scripts/`, `.github/` and `.oss-scanner/` finds only `threat_model.md:40`, and Grep for `security-relevant path` finds nothing. If T2 lives in the PDCA harness, writing that claim into the repo's spec or threat model records a fact about an external tool that a reviewer of this repo cannot check. Cite the harness file, or drop the item from the repo change.
- [ ] **The conflict ids are not grounded.** "Conflicts with: 20, 76 … Serialize … on the shared threat model only" (brief:10-11). There is no dependency-state.json or source here showing that #20 or #76 touch `.oss-scanner/threat_model.md`, so the planner or the human should confirm the serialization claim. Smaller point: the brief lists §6.4 `date +FORMAT` as "deferred" (brief:27). That is a narrowing of a v1 entry, which is fine (narrowing raises the class), but it should be recorded next to the entry as issue item "Done when" bullet 3 requires.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Missed case against the data's own rule: `allowlist.toml` excludes bare `ls -l`, `id`, `whoami` and `groups` because they can trigger network-backed user/group name lookups (NSS), yet `[stat]` is admitted. Bare `stat`, and `stat -c '%U'/'%G'`, do the same lookup. Verified here with uutils 0.10.0, the Resolute version: `stat README.md` prints "Uid: ( 1000/ eddie)". Fix: omit `stat` or record why it is exempt. Related: `ps` honours `PS_FORMAT`, which can select user-name columns and is outside the §7.5 baseline. Either note this next to `[ps]` or defer `ps` too.; **Under the Ubuntu default aliases, no `ls` or `grep` invocation can ever be read-only.** Ubuntu's default `~/.bashrc` sets `alias ls='ls --color=auto'` and `alias grep='grep --color=auto'`. §7.1 expands aliases before classing (`v1.md` §7.1), and ADR-0013 says the expansion exists for exactly this case (`docs/design/adr/0013-policy-gate-v2.md:65`–66: "without expansion, `ls` would always ask").; **`stdin = true` is wrong for commands whose operands are not files, which re-opens the keyboard-sink vector.** §6.2 defines `stdin = true` as reading standard input "when given no file operand" (`v1.md:151`). Three entries break that assumption:; Unrated (latent; no consumer yet. If #198 loads this file as it stands: **Low**, rising to the §6.3 "can open a network connection" class on hosts whose NSS uses the network). `targets/ubuntu-26.04/allowlist.toml:48` admits `[stat]` with no operand limit and allows `-c`/`--format` with any value. GNU stat's default output prints `Uid: ( 1000/ name)` and `Gid: (…/name)`, and the format directives `%U`/`%G` do the same. Both call getpwuid/getgrgid, which is the same NSS lookup the patch uses to exclude `ls -l` (comment at :33) and `id`/`whoami`/`groups` (:354, "can consult network-backed NSS"). The data contradicts its own exclusion rule. Who controls the input: the model's proposal (threat-model item 5). It could be steered by a file name or README (item 2), for example `stat README.md` or `stat -c %U .`. Once a consumer exists, either command would be classed read-only and run unconfirmed while triggering an LDAP/SSSD lookup. To reproduce: on a host with `passwd: files sss`, run `strace -f -e trace=connect stat /etc/hostname` and watch for a connect to the sssd socket. Fix in the data: remove `stat`, or keep it only with `-f`, and record the reason. Either way, add `stat` to the test's `OMITTED` or `FORBIDDEN_OPTIONS`. Alternatively, write down why NSS lookups are acceptable for `stat` but not for `id`. Choosing that alternative needs a human. Toolchain note: I did not run the strace reproducer here; the claim rests on GNU stat's documented default format.. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-06

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
