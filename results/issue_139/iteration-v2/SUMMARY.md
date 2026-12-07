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

Task under review: issue #139 — ship reviewable `targets/ubuntu-26.04/allowlist.toml` policy data (policy-gate/v1 §6.2 fields only), pinned by an independent literal fixture `tests/test_target_allowlist.py`, and record the whole-target-folder trust boundary for the future consumer (#12/#198) in the threat model. No runtime consumer is enabled.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief has a falsifiable criterion: the real TOML must exist, parse with `tomllib`, and match a literal fixture. Scope and out-of-scope are bounded (no loader, no §§2–5/§7 change). The prior-art check by affected path is recorded (brief.md:17). |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it in `$PDCA_TARGET` with the test kept and `allowlist.toml` removed: `1 failed` at the `ALLOWLIST.is_file()` assert (tests/test_target_allowlist.py:128). This matches gate-logs/C4-verify.log (red leg, 1 of 1 failed). |
| C3 Change | PASS | The change is limited to the brief's scope: a new data file (targets/ubuntu-26.04/allowlist.toml), a new test, and one bullet in the Trusted list (.oss-scanner/threat_model.md:110–119). There is no change to src/, §§2–5 or §7. `src/nl_shell/gate/rules.py:26`–28 still returns `mutating`/"not allowlisted", so no consumer exists. |
| C4 Verification (red→green) | PASS | My own re-run: red with the data removed (1 failed), green with the patch (1 passed in 0.04s). This agrees with gate-logs/C4-verify.log ("C4 PASS — red without the fix (1 of 1 failed), green with it"). The test pins literal `EXPECTED`/`OMITTED`/`FORBIDDEN_OPTIONS` sets and does not derive them from the TOML. |
| C5 Causal adequacy | NEEDS-HUMAN | Decision owed: are these narrowings the intended v1 Ubuntu policy, given that they make spec conformance rows unattainable? With this data, row 1 `ls -la` (-l is excluded), row 28 `systemctl status ssh` (omitted) and row 41 `grep -r token ~/src` (`-r` forbidden, `max_operands = 0`) all class as `mutating` (docs/design/specs/policy-gate/v1.md:256, 283, 297), although each row expects `read-only`. The data is safe because it errs closed. However, when #12/#198 run the normative Conformance table against this target, those rows will fail. Either the vectors need a spec amendment (raising a class is v1-compatible per v1.md:241–243, but the rows are normative), or the entries need re-review. The patch records the omissions but not this conflict. |
| T1 Structure | N/A | No structure gate is configured (check-gates.json). The new files follow the existing layout: `targets/<id>/allowlist.toml` per v1.md §6.1 and a test under tests/. |
| T2 Shape | PASS | gate-logs/T2-threat-model.log shows that security-relevant paths were touched and the threat model was updated. I read the new Trusted bullet (.oss-scanner/threat_model.md:110–119): it covers the whole folder, root ownership and the ancestor/symlink protection, and it states fail-closed behaviour if the boundary can't be verified, as the brief §Design 3 asks. The iteration-1 findings are addressed in the data: `stat` and `ps` are omitted with reasons (allowlist.toml:244–245, pinned in `OMITTED`); `--color` is allowed for the `ls`/`grep` aliases; `grep` has no positionals (`max_operands = 0`); `tr` and `jq` are deferred. |
| T3 Runtime | PASS | gate-logs/T3-suite.log shows the full suite green on the patched worktree: "1411 passed, 1 skipped". No production code changed, so there is no runtime surface beyond the new test. |
| T4 Contribution | PASS | The host-docs row passes: immutability OK, 0 broken links, 0 ADR problems (gate-logs/host-docs.log). The T4-contribution row is `deferred` (N/A here): pr-description.md isn't drafted yet, and its audit re-runs at publish. |
| T5 Judgment | NEEDS-HUMAN | Decision owed: does the human security reviewer accept the source-to-data translation entry by entry (Versioning v1.md:241 requires human review of every added entry)? The fixture shows only that the data matches itself. I could not check the rust-coreutils 0.10.0 / procps / util-linux flag semantics offline. Minor consistency points for that review: `df` is deferred for remote-mount probing (allowlist.toml:278–279), but `du` and `ls` can also walk into automounted network filesystems. Ubuntu's default `l`/`la`/`ll` aliases (`-CF`, `-A`, `-alF`) still class as mutating because `-C`/`-F` are not listed. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: does a deliberately narrow allowlist (about 33 entries, with about 46 §6.4 candidates omitted or deferred) serve the read-only goal, or does it put so much back behind the confirm prompt that the class is of little use? This is latent until #12/#198/#192 consume it. Also confirm the brief's proposed trust anchor (a root-owned installed `targets/` root, not the developer checkout) as the deployment decision. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 139 / ubuntu-read-only-allowlist

**Evidence.** I re-ran `tests/test_target_allowlist.py` on the patched target and it passes (1 passed). The frozen red in `gate-logs/C4-verify.log` fails on the `is_file()` assertion at `tests/test_target_allowlist.py:128`, which is what the brief asked for. The fixture uses literal values (`tests/test_target_allowlist.py:11`–92) and is not derived from the TOML, so it is not a tautology. The test only pins data. No production consumer exists, which the brief says. I could not refute the red→green evidence.

**Fix.** Attacks I tried that did **not** land:
- The iteration-1 carry-forward items are all handled. `stat`, `id`, `whoami`, `groups` and `ps` are omitted (`targets/ubuntu-26.04/allowlist.toml:244`–245), and `stat` is pinned in `OMITTED` (`tests/test_target_allowlist.py:98`). `tr` and `jq` are gone, and `grep` has `max_operands = 0` with `-e` only (`allowlist.toml:135`–139).
- Every forbidden-option family named in the brief is pinned (`tests/test_target_allowlist.py:104`–124).
- I found no `options` entry that takes a path value, so no path hides from §8 that way.

Findings:

- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/allowlist.toml:60` puts `--color` under `options`. §6.2 defines those as "allowed options with a value" (`docs/design/specs/policy-gate/v1.md:148`). But for `ls` (and `grep`), `--color` takes an *optional* value, which can only be attached as `--color=WHEN`. A bare `--color` never consumes the next word. I checked this here with uutils 0.10.0: `ls --color /etc/hostname /usr` lists `/usr`'s contents.
  - **Failing case:** the model proposes `ls --color ~/.ssh` (or `ls --color /etc/ssl/private`). A consumer that follows §6.2 as written takes `~/.ssh` as the value of `--color`. It then sees zero operands, so the §8 sensitive-path check never runs, and the command is classed read-only while it lists a sensitive directory. The same reading of `grep --color …` happens to fail closed, because the following word becomes a positional and `max_operands = 0` denies it. `ls` has no `max_operands`, so it fails open.
  - The test pins this shape (`tests/test_target_allowlist.py:17`).
  - **Fix:** either record next to `[ls]`/`[grep]` that `--color` is admissible only in the attached `--color=WHEN` form, and that a separate following word stays an operand (a #198 requirement), or omit `--color` and accept that the default aliases make `ls` and `grep` always ask. The comment at `allowlist.toml:54`–55 says only that "--color takes a value", which is the misleading part.
- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/allowlist.toml:62`–66 forbids `file -m/--magic-file` (pinned at `tests/test_target_allowlist.py:107`). But file 5.46 honours the `MAGIC` environment variable for the same purpose (file(1), "The environment variable MAGIC can be used to set the default magic file"). §7.5 does not bound `MAGIC` (`v1.md:199`–204). The data already applies this reasoning elsewhere: it defers `ps` over `PS_FORMAT` (`allowlist.toml:245`) and pagers over `LESS`/`SYSTEMD_LESS` (`allowlist.toml:44`, :246–247).
  - **Failing case:** after an earlier confirmed `export MAGIC=/tmp/x.mgc`, `file README.md` is the forbidden `-m` shape reached a different way.
  - **Impact is low:** a magic database cannot execute anything, so this mainly affects what is displayed. Still, name `MAGIC` in the comment's execution-environment prerequisite (`allowlist.toml:43`–45) or in the `[file]` note, so the forbidden-option list doesn't overstate what it guarantees.
- Not NEEDS-HUMAN, observation: Ubuntu's default `~/.bashrc` also defines `alias l='ls -CF'` and `la='ls -A'`. `-C` and `-F` are not admitted (`allowlist.toml:59`), so `l` always asks. The comment at :56 mentions only `ll`. This fails safe, so it is a coverage gap, not a defect.

**Verdict.** I found no unwarranted pass in `check-gates.json`. C4 and T3 are real (1411 passed), and T2 is advisory. The weakest claim is the Success criterion's "exact option/operand constraints". The fixture pins `--color` exactly, but §6.2 cannot express that constraint, as the first bullet shows.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 139 / ubuntu-read-only-allowlist

**Attacker-reachable inputs this diff touches: none.** No runtime code reads the new `targets/ubuntu-26.04/allowlist.toml`. The command layer still returns `mutating` / "not allowlisted" for every invocation (`src/nl_shell/gate/rules.py:25-27`). §7 still downgrades any `read-only` verdict to `mutating` (`src/nl_shell/gate/live.py:15-18`). `src/nl_shell/targets.py:1-6` reads only `target.toml`, and nothing under `src/` opens `allowlist.toml`. The patch adds three things: a data file, a host-only pytest fixture that parses it with `tomllib`, and a future-tense entry in the threat model's Trusted list. A model proposal, file name, command output or session state (threat model items 1–5) cannot change any classification on this base. Rated against the threat model's scale, the patch has **no finding**.

## What I checked

- **The floor is unchanged.** `git status` on the target shows only the threat model, the new TOML and the new test as changed. `rules.py` and `live.py` are untouched. In gate-logs/C4-verify.log the test is red before the fix and green after, and it touches no gate code.
- **Round-1 carry-forward items are fixed in the data:**
  - `stat`, `id`, `whoami`, `groups` and `ps` are left out because of NSS / `PS_FORMAT` (`targets/ubuntu-26.04/allowlist.toml:215-216` in the omissions comment). They are pinned in the test's `OMITTED` set (`tests/test_target_allowlist.py:94-101`).
  - `ls` admits no long-format modes. `--color` is now an `options` entry, so the `ls --color=auto` / `grep --color=auto` default aliases still match after §7.1 expansion (`allowlist.toml:29-31`, `:106-110`).
  - Commands whose positional operands are not files (`tr`, `jq`, `printf`, `od`, `cmp`, `diff`, `sort`) are left out. `grep` is limited to `-e/--regexp` with `max_operands = 0`, so a positional pattern cannot be mistaken for a file operand and hide a terminal read from §2 (`allowlist.toml:98-110`).
- **Each admitted entry against §6.3 (network, exec, write, state change).** I found no flag that takes an indirect path list or a program, or that writes a file:
  - `file` excludes `-C`/`-f`/`-m`/`-s`/`-z`.
  - `xxd` has no `-r`, and its second operand is blocked by `max_operands = 1`.
  - `uniq`, `cut`, `base64` and `column` have `max_operands = 1`.
  - `wc` has no `--files0-from`, and `du` has none either.
  - `env`, `printenv`, `hostname` and `date` take no operands and have no `-S`/`-s`/`-F`/`-b`.
  - `history` has no flags.
  - `pwd` and `dirs` take no operands and `dirs` has no `-c`.
  - The test pins these negatives with literal values, not values taken from the TOML under test (`tests/test_target_allowlist.py:104-124`).
- **The test covers the attacker-relevant case as far as this slice can.** No consumer exists, so there is no attacker path to test. The literal `EXPECTED` equality plus `OMITTED`/`FORBIDDEN_OPTIONS` fails on any widening of the data, and that is the right guard for a data-only change.
- **Threat-model edit** (`.oss-scanner/threat_model.md:110-119`). It narrows trust rather than widening it. Today's user-owned `TARGETS_ROOT` (`src/nl_shell/targets.py:28`, the repo checkout) is explicitly not an authorization source, and the entry fails closed ("no command is eligible") when the boundary cannot be verified. This matches the brief's Design §3. The future-tense wording in a file that "should describe what the code does today" (line 7) is a framing point for the human, not a security defect. The brief asks for exactly this record.

## Latent notes for #12/#198 (unrated, no consumer yet; not this diff's debt)

These are not findings and need no action here. They are things the future consumer must still enforce, and the file's header comment already assigns them to it (`allowlist.toml:1-18`):

- `env`/`printenv` output must be labelled secret by the consumer (threat model "Credentials stay on screen", ADR-0025). The data cannot express that.
- `tail -f` (`allowlist.toml:78-81`) and `grep -e …` with no pipe would read forever or read the terminal. Only the §2 stdin/file-type guard and the turn timeout bound them. §6.4 lists `tail -f` explicitly, so the data follows the spec.
- `echo -e` and `base64 -d` can emit raw escape bytes. Their safety depends on the output rendering filter, and the threat model's Known gaps already says that filter is missing on the §6 mirror (#102).
- `file` honours the `MAGIC` environment variable (an alternate magic database), and §7.5 does not bound it. The effect is limited to misreported output. It cannot execute anything, write, or reach the network, so it does not breach §6.3. It belongs to the same "reviewed execution environment" prerequisite that the header already records for `LESS`/`LD_AUDIT`.

No NEEDS-HUMAN items: I looked and found nothing that an attacker can reach through this diff.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Decision owed: are these narrowings the intended v1 Ubuntu policy, given that they make spec conformance rows unattainable? With this data, row 1 `ls -la` (-l is excluded), row 28 `systemctl status ssh` (omitted) and row 41 `grep -r token ~/src` (`-r` forbidden, `max_operands = 0`) all class as `mutating` (docs/design/specs/policy-gate/v1.md:256, 283, 297), although each row expects `read-only`. The data is safe because it errs closed. However, when #12/#198 run the normative Conformance table against this target, those rows will fail. Either the vectors need a spec amendment (raising a class is v1-compatible per v1.md:241–243, but the rows are normative), or the entries need re-review. The patch records the omissions but not this conflict.
- [ ] T5 Judgment — Decision owed: does the human security reviewer accept the source-to-data translation entry by entry (Versioning v1.md:241 requires human review of every added entry)? The fixture shows only that the data matches itself. I could not check the rust-coreutils 0.10.0 / procps / util-linux flag semantics offline. Minor consistency points for that review: `df` is deferred for remote-mount probing (allowlist.toml:278–279), but `du` and `ls` can also walk into automounted network filesystems. Ubuntu's default `l`/`la`/`ll` aliases (`-CF`, `-A`, `-alF`) still class as mutating because `-C`/`-F` are not listed.
- [ ] Validation — fitness-to-purpose — Decision owed: does a deliberately narrow allowlist (about 33 entries, with about 46 §6.4 candidates omitted or deferred) serve the read-only goal, or does it put so much back behind the confirm prompt that the class is of little use? This is latent until #12/#198/#192 consume it. Also confirm the brief's proposed trust anchor (a root-owned installed `targets/` root, not the developer checkout) as the deployment decision.
- [ ] `targets/ubuntu-26.04/allowlist.toml:60` puts `--color` under `options`. §6.2 defines those as "allowed options with a value" (`docs/design/specs/policy-gate/v1.md:148`). But for `ls` (and `grep`), `--color` takes an *optional* value, which can only be attached as `--color=WHEN`. A bare `--color` never consumes the next word. I checked this here with uutils 0.10.0: `ls --color /etc/hostname /usr` lists `/usr`'s contents.
- [ ] `targets/ubuntu-26.04/allowlist.toml:62`–66 forbids `file -m/--magic-file` (pinned at `tests/test_target_allowlist.py:107`). But file 5.46 honours the `MAGIC` environment variable for the same purpose (file(1), "The environment variable MAGIC can be used to set the default magic file"). §7.5 does not bound `MAGIC` (`v1.md:199`–204). The data already applies this reasoning elsewhere: it defers `ps` over `PS_FORMAT` (`allowlist.toml:245`) and pagers over `LESS`/`SYSTEMD_LESS` (`allowlist.toml:44`, :246–247).
- [ ] external dependency: ipv4-loopback-bind — the builder sandbox blocks TCP socket creation for tests/test_reader.py:291 on base and patch, so the full-suite T3 check could not go green
- [ ] **Hidden second change: a production loader and trust module.** The brief's scope adds "an independent loader/trust check for future consumption" (brief:12), with anchor, ownership, mode and symlink checks and verification of the opened object (brief:28). Its prior-art line names a new `src/nl_shell/allowlist.py` (brief:17). The issue asks for a data file plus decisions. Its "Done when" items are all about the parse, the tests that pin entries, and decisions written "into the spec or the file". For item 5 it only asks to *decide* the integrity mechanism "before #12 reads the allowlist". Loading belongs to #12: "Blocks the allowlist loading in #12" (notes.json body). The module would also be dead code, because nothing consumes it (`src/nl_shell/gate/rules.py:26-28` ignores all data). Recommend splitting it out, or limiting it to a test-only parse of the TOML plus a written §Trusted decision.
- [ ] **The trust boundary is undefined against the real layout, so the "untrusted ownership" tests have no oracle.** `TARGETS_ROOT` is the repository checkout next to `src/` ("Not packaged yet (#48, #50)", `src/nl_shell/targets.py:27-28`), so it is owned by the user. The brief requires "an explicit trusted deployment anchor" and refuses "untrusted ownership" (brief:28) without saying which owner is trusted (root? the current uid?) or where the anchor is before packaging exists. Requiring root ownership would refuse every dev checkout. Accepting the current uid makes the check weaker than the existing threat model already assumes for user-owned config (`.oss-scanner/threat_model.md:103-104`). The brief must name the trusted owner and the anchor; otherwise Do invents the policy and the tests pin whatever Do invented.
- [ ] **The boundary covers only one file in the folder.** The trust check is scoped to `allowlist.toml`. But `targets.load` already reads `target.toml` with no integrity check (`src/nl_shell/targets.py:156-158`), and `target.toml` names the package-owner query that §7.4 relies on (`docs/design/specs/policy-gate/v1.md:197-199`). `sensitive.toml` and `gate-vectors.toml` sit in the same folder. Issue item 5 is about "Integrity of target **folders**" (`targets/<id>/`), not one file. A threat-model §Trusted entry that covers only the allowlist leaves a sibling file in the same folder as a bypass. The brief should say whether the decision covers the whole folder, and if not, record why.
- [ ] **The item-2 decision is inconsistent: `systemctl` and `journalctl` are kept, but `less` is dropped for env-var reasons.** The thread lists `LESS` among the env vars §7.5 does not check that "make an allowlisted command run another program" (notes.json body, item 2). The brief drops `less`/`more`/`man` (brief:27) but keeps `systemctl` and `journalctl`. On a terminal those spawn `less` as their pager, and §7.5 checks only `SYSTEMD_PAGER`/`PAGER`, not `LESS` or `SYSTEMD_LESS` (`v1.md:201-205`). The brief's own caveat ("A baseline environment match is not a general safety guarantee", brief:27) acknowledges this class without applying it. Either justify keeping them (for example, `--no-pager` required), or drop them under the same rule and record it.
- [ ] **The success criterion is circular for the many "flags" rows.** §6.4 gives only "flags" for `ls`, `ss`, `history`, `hostname`, `date`, `file`, `ps` and others (`v1.md:160-171`), so the "exact reviewed" flag sets will be authored by Do, and the tests then pin Do's own output (brief:6, 26). Nothing independent checks them. Concrete §6.3 violations in those rows that a self-pinning test would not catch: `history -w/-a/-c/-d` (writes or changes state), `ss -K` (kills sockets), `file -C` (writes a compiled magic file), `hostname -F`/`-b` and `date -s`/`--set` (change system state), `sort -T` (writes temp files). The brief should either list negative families for these rows or require that each flag set be derived from a stated source, such as the manual page. "Human review" alone (brief:37) is not a gate.
- [ ] **"Shipped gate still fails closed" cannot fail as scoped.** `rules.classify` returns `mutating` unconditionally (`src/nl_shell/gate/rules.py:26-28`), and `live.resolve` downgrades any `read-only` (`src/nl_shell/gate/live.py:15-19`). The scope does not touch either file. So the before/after classifier test (brief:7) passes trivially and adds no evidence for this change. It only means something as a regression tripwire. Say so, rather than counting it as proof that "no authority is enabled".
- [ ] **The T2 claim cannot be verified on the target, and the brief asks Do to record it.** The brief says "The current advisory T2 script already includes `targets/*/*.toml`" and asks Do to "Record that T2 covers the target TOML already" (brief:17, 29). No T2 or threat-model-gate script exists in the target repo: Grep for `targets/` in `scripts/`, `.github/` and `.oss-scanner/` finds only `threat_model.md:40`, and Grep for `security-relevant path` finds nothing. If T2 lives in the PDCA harness, writing that claim into the repo's spec or threat model records a fact about an external tool that a reviewer of this repo cannot check. Cite the harness file, or drop the item from the repo change.
- [ ] **The conflict ids are not grounded.** "Conflicts with: 20, 76 … Serialize … on the shared threat model only" (brief:10-11). There is no dependency-state.json or source here showing that #20 or #76 touch `.oss-scanner/threat_model.md`, so the planner or the human should confirm the serialization claim. Smaller point: the brief lists §6.4 `date +FORMAT` as "deferred" (brief:27). That is a narrowing of a v1 entry, which is fine (narrowing raises the class), but it should be recorded next to the entry as issue item "Done when" bullet 3 requires.
- [ ] **The data cannot pass policy-gate/v1's own normative conformance vectors.** `docs/design/specs/policy-gate/v1.md:248` says each target MUST have its own vectors, run by #12. The vectors expect these results:
- [ ] **`history` is admitted without labelling its output as secret.** `[history]` (`allowlist.toml:314`–315) makes `history` / `history N` read-only. It echoes earlier typed lines such as `export GITHUB_TOKEN=…`, but `env_dumpers` (`targets/ubuntu-26.04/sensitive.toml:15`) covers only env/printenv/set/declare/export. So that output would not be labelled `secret` (§8.4), unlike `printenv` (row 43).
- [ ] external dependency: local-test-sockets — sandbox denies the IPv4 and Unix-domain listener operations needed by the existing reader and teacher integration tests, so T3 cannot establish a full-suite pass here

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `targets/ubuntu-26.04/allowlist.toml:60` puts `--color` under `options`. §6.2 defines those as "allowed options with a value" (`docs/design/specs/policy-gate/v1.md:148`). But for `ls` (and `grep`), `--color` takes an *optional* value, which can only be attached as `--color=WHEN`. A bare `--color` never consumes the next word. I checked this here with uutils 0.10.0: `ls --color /etc/hostname /usr` lists `/usr`'s contents.; `targets/ubuntu-26.04/allowlist.toml:62`–66 forbids `file -m/--magic-file` (pinned at `tests/test_target_allowlist.py:107`). But file 5.46 honours the `MAGIC` environment variable for the same purpose (file(1), "The environment variable MAGIC can be used to set the default magic file"). §7.5 does not bound `MAGIC` (`v1.md:199`–204). The data already applies this reasoning elsewhere: it defers `ps` over `PS_FORMAT` (`allowlist.toml:245`) and pagers over `LESS`/`SYSTEMD_LESS` (`allowlist.toml:44`, :246–247).. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-06

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
