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

Task under review: issue #139. Ship reviewed Ubuntu 26.04 read-only policy data (`targets/ubuntu-26.04/allowlist.toml`) with a pinning test, and record in the TOML comments and the threat model the whole-folder trust conditions that #12/#198 must enforce before any live consumer uses it. Iteration 4 addresses the Group B sign-off items 1–4.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable criterion: the TOML exists, parses with only the §6.2 fields, and is pinned by literal expectations. Scope is bounded: data, comments, fixture and the threat-model entry, with no loader. The iteration-3 sign-off items 1–4 are concrete and checkable (brief.md:58–64). |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it in `$PDCA_TARGET` on the stashed base (af1b9f8 = da545f6) with only the new test present. It failed at `ALLOWLIST.is_file()` (tests/test_target_allowlist.py:126), which matches gate-logs/C4-verify.log's red leg. This red only shows the file is missing on main, which the brief explicitly accepts. |
| C3 Change | PASS | The patch adds `targets/ubuntu-26.04/allowlist.toml` (240 lines, comments plus 21 entries), adds `tests/test_target_allowlist.py`, and appends one Trusted bullet to `.oss-scanner/threat_model.md:109`. Spec §§2–5/§7, the Conformance table and src/ are untouched, as the sign-off required. |
| C4 Verification (red→green) | PASS | I re-ran it independently: 1 passed with the patch applied, and 1 failed after stashing the data. This agrees with gate-logs/C4-verify.log ("red without the fix (1 of 1 failed), green with it"). Green also asserts `entries == EXPECTED` against literals, plus the OMITTED and FORBIDDEN sets (test:400–429). |
| C5 Causal adequacy | PASS | The change is data only, with no capability probe or runtime guard. The classifier floors stay intact: `src/nl_shell/gate/rules.py:26–28` always returns mutating/"not allowlisted", and `src/nl_shell/gate/live.py:15–19` raises any read-only verdict to mutating. Nothing in src/ loads allowlist.toml (src/nl_shell/targets.py:4–6), so no command becomes read-only on this base. |
| T1 Structure | PASS | The file sits at the spec-mandated path `targets/<id>/allowlist.toml` (v1.md:142). The test follows the repo's tests/ layout and uses stdlib `tomllib` only. The deferral and conformance-debt block is kept next to the data, as design step 4 asks. |
| T2 Shape | PASS | gate-logs/T2-threat-model.log: the security-relevant path `targets/ubuntu-26.04/allowlist.toml` was touched and the threat model updated. The new Trusted bullet at threat_model.md:109–119 covers the whole target folder (target.toml, allowlist, sensitive, prompts, conformance inputs) and the installed-package anchor. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: 1411 passed, 1 skipped, exit 0 on the patched worktree. My own partial run of the wider suite here hit 8 collection errors. That is a sandbox environment gap (missing project deps), not a patch fault; the new test passes on its own. |
| T4 Contribution | N/A | T4-contribution is `deferred`: pr-description.md and commit-msg.txt are drafted after Check, and the publish gate re-runs the row (gate-logs/T4-contribution.log). The separate host-docs row passed: docs immutability OK, 0 broken links, 29 ADRs with 0 problems (gate-logs/host-docs.log). |
| T5 Judgment | NEEDS-HUMAN | Approve the deliberate narrowing against spec §6.4 (v1.md:158ff names `tree`, `stat`, `file`, `du`, `grep`, `systemctl` etc. as initial entries), which leaves Conformance rows 1, 2, 3, 5, 6, 28, 41, 52 and the cd note (v1.md:256–261, 283, 297, 308, 365–366) unmet until #12/#198 amend the spec (allowlist.toml:254–269). This also needs the outstanding entry-by-entry manual review (sign-off item 5). It matters because the target's gate-vectors cannot pass with this data, and each retained entry (e.g. `echo -e` and `base64 -d` emitting raw escapes, relying on the §8 render filter; Debian `hostname -s` doing no resolver lookup) is a security-review claim that only the cited manuals settle. Prior-art: I could not check path history here (the target is a single-commit copy), so I rely on the brief's path-history claim (brief.md:17). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this data plus the trust-anchor decision is the right input for #12/#198. The anchor is root-owned and located from the installed package's `targets/`, with no cwd, user-config or checkout fallback (allowlist.toml:35–44, threat_model.md:110–119). Approving it commits the future loader to that deployment model, and to an initial allowlist narrower than v1 §6.4 promises users (e.g. `ls -la` and `grep -r` keep asking for confirmation). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 139 / ubuntu-read-only-allowlist (iteration 4)

I tried to refute the evidence, the data and the verdict, and found no implementation defect to send back to Do. The bullets below are what I tried, the one scope question I found, and the claims I accept.

## Evidence (red→green)

- `tests/test_target_allowlist.py:126`: I re-ran the test on `$PDCA_TARGET` and it passed (`1 passed`). `gate-logs/C4-verify.log` shows the red leg failing at this line because the file was missing. This is the falsifiability the brief asked for (brief.md:7), so the C4 claim stands. The limitation is that red proves only that the file is absent. No mutation of the data was shown to turn the fixture red.
- `tests/test_target_allowlist.py:154`: once `entries == EXPECTED` holds, the checks at `:143` (OMITTED) and `:144`–150 (FORBIDDEN_*) cannot fail on their own. Every forbidden shape is already absent from the literal `EXPECTED`. So the only real oracle is a literal copy of the TOML, written in the same change. A wrong entry would be pinned faithfully, for example a flag misread from its manual. This is the design the brief accepted ("Human review checks the source-to-data translation", brief.md:26), so it is not a refutation. It does mean the passing gate says nothing about whether each entry is correct. That check is still item 5 for the human, as the carry-forward at brief.md:65 says.
- T3 passes (1411 passed). No production consumer exists: `src/nl_shell/gate/rules.py:26`–28 still returns "not allowlisted" and `src/nl_shell/gate/live.py:12`–19 still downgrades read-only. Nothing in `src/` reads `allowlist.toml`. So the "no new command becomes read-only today" claim (brief.md:37) holds.

## Fix: attempts to break the admitted shapes

- Attempted: NSS, network or exec side effects for every admitted shape, run on a real Ubuntu 26.04.1 host (uutils 0.10.0, Debian hostname 3.25build1). I traced each shape with `strace -e connect,openat,execve`. The shapes were `ls -a -1 -d`, `ls -A`, `realpath -e`, `readlink -f`, `date -R`, `uname -a`, `nproc --all`, `pwd`, `env`, `printenv`, `cat -n`, `head -n`, `wc -l`, `cut -d -f`, `base64`, `md5sum`, `sha256sum` and `hostname -s`. None opened `nsswitch.conf` or `/etc/passwd`, connected a socket, or exec'd a helper. The round-1 `stat` problem has no counterpart in the kept entries. I could not refute this.
- Attempted: `hostname -s` doing a DNS lookup, as net-tools `hostname` does. Debian hostname 3.25 does not: the trace shows only the libc load. `targets/ubuntu-26.04/allowlist.toml:140`–142 is correct.
- Attempted: env/printenv secret output (`allowlist.toml:155`–161). `targets/ubuntu-26.04/sensitive.toml` `env_dumpers` lists both, so the "output remains secret" claim is backed by data. Unlike `history`, no deferral is needed.
- Attempted: an unlabeled citation, i.e. the unprefixed `head.1`/`cut.1`/`base64.1`/`date.1`/`printenv.1` URLs against the "rust-coreutils manuals" claim at `allowlist.toml:22`. On Resolute those pages ship in `coreutils-from-uutils`, the uutils front-end. The claim holds.
- Attempted: a listed long option being a prefix of a dangerous one, since uutils clap infers long-option abbreviations. The listed words match exactly (`--number` vs `--number-nonblank`, `--all`, `--short`), and an abbreviation is not a listed word, so it is denied under §6.2's "any option not listed". I could not refute this.
- NEEDS-HUMAN [human] — `targets/ubuntu-26.04/allowlist.toml:198` defers `df` because "default filesystem set can include network mounts", under the §6.3 "can open a network connection" bar. But `[ls]` (`:56`), `[realpath]` (`:61`), `[readlink]` (`:66`) and `[cat]` (`:36`) accept arbitrary path operands. Each can force a network connection when the path sits on an NFS/SMB mount or an autofs trigger. A concrete case: `ls /net/fileserver` on a host with the autofs `-hosts` map mounts the server over the network. A stale NFS mount can also hang `realpath -e`. Stock Ubuntu does not ship autofs, and v1 §6.4 lists these readers itself, so this is not an implementation slip. The human needs to decide one of two things. Either §6.3's network rule covers only network-capable commands, not reads of network-backed paths, and the `df` rationale should say that. Or path readers need a remote-mount rule in #198/§8. As it stands, the data applies its own rule unevenly.

## Verdict: claims I checked

- `check-gates.json` T2 "threat model updated": `.oss-scanner/threat_model.md` adds a Trusted-list entry that is explicitly "for future live policy consumption only". It does not claim today's checkout is trusted, so it is not overstated.
- The conformance-debt block at `allowlist.toml:225`–240 lists rows 1, 2, 3, 5, 6, 28, 41 and 52, plus the line-366 `cd` note. I checked these against `docs/design/specs/policy-gate/v1.md:256`–308. Row 6 was added beyond the human's list, and the rationale is plausible: the stock alias raises `ls` first. Rows 37–40, 42–51 and 32/43 still match: `cat`/`head`/`env`/`printenv` are admitted, and §8 applies independently of the allowlist. I found no missed read-only row.
- I found no claim where the reviewer rationalized beyond the brief. The only open fitness questions are the human's entry-by-entry review and trust-anchor approval (brief.md:65) and the network-mount question above.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 139 / ubuntu-read-only-allowlist

**Attacker-reachable inputs this diff touches:** none. Nothing reads `targets/ubuntu-26.04/allowlist.toml` at runtime yet. The command layer is a stub that returns `mutating` / "not allowlisted" for every simple command (`src/nl_shell/gate/rules.py:26`–28). §7 also lowers any `read-only` result to `mutating` (`src/nl_shell/gate/live.py:15`–19). The only module that names the file is the docstring at `src/nl_shell/targets.py:5`, and the new test reads it with `tomllib` only. The model's proposal (threat-model item 5), file names and contents (item 2) and environment (item 3) therefore cannot reach this data. No command gets a lower class on the shipping base.

## What I checked

- **Threat-model "Trusted" entry** (`.oss-scanner/threat_model.md:110`–119). The entry is marked as applying only to future consumption. It says the current checkout is not trusted ("Current checkout selection and assessment do not establish or require this trust"). It requires root ownership of the root, the selected directory and every member, including ancestors and symlinks. It requires no fallback and denial when verification fails. This adds no trust for today's code, and it is consistent with "What must hold" (`:123`–126). Approval of the trust anchor is already with the human (carry-forward item 5), so I do not raise it again.
- **Entries against the "What must hold" properties, assuming a future #198 consumer.**
  - `env` and `printenv` (`allowlist.toml:184`–190): `max_operands = 0` and no flags or options, so `env -S`, `env -i`, assignments and command operands all fall outside the entry. Their output is already labelled secret by the threat model (`:142`–144).
  - `hostname` and `date` (`:169`–179): no operands, and setter options are absent (`-F`, `-b`, `-s`, `--set`, `-f`, `-r`). These are pinned in `FORBIDDEN_OPTIONS` (`tests/test_target_allowlist.py:378`–379).
  - `wc`, `md5sum` and `sha256sum`: `--files0-from` and `--check` are absent, so these commands cannot be pointed at extra files through their input.
  - Entries removed in earlier rounds (`stat`, `file`, `ls -l`/`--color`, `history`, `tail`, `sort`, the pager commands): each is listed in `OMITTED` or `FORBIDDEN_OPTIONS`.
  - Keyboard-sink operands (`-`, `/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0`): recorded for #198 at `allowlist.toml:56`–61.
- **Test coverage.** No consumer exists, so the only attacker-relevant property this slice can check is that the data does not admit a forbidden shape. The test does this with literals kept separate from the TOML (`EXPECTED` equality at `tests/test_target_allowlist.py:429`, plus `OMITTED` and `FORBIDDEN_*`). It goes red on main (C4 log). No friendly-path-only gap applies to this slice.
- **Gates.** C4 (red before the fix, green after) and T3 (full suite) pass. T2 passes because the threat model was updated.

## Findings

- No finding is rated on the threat-model scale: no attacker-reachable input is touched.
- Informational, latent, for the human's entry-by-entry review (item 5). This is not a NEEDS-HUMAN item because the data comment already records the dependency. `allowlist.toml:143`–144 admits `echo -e`. The proposal parser rejects literal control characters (threat model `:151`–152). With `-e`, though, a command made only of printable characters can produce them. Example: `echo -e '\e]52;c;cHduZWQ=\a'` emits an OSC 52 clipboard write, and `echo -e '\e[6n'` sends a terminal query. A proposal steered by attacker text (item 5) could do this without any attacker-controlled file. Once a consumer exists, this command would be read-only and run without a confirm. Its only remaining protection would then be "Output rendering is filtered everywhere" (`:164`–166), which the known gap at `:325`–330 says is not yet applied to the §6 mirror. If live read-only eligibility were turned on before that filter is applied, this would be **High** ("output writes the clipboard"). The comment at `:141`–142 ("output still needs the rendering filter") records this dependency. When the human reviews the entries, they may prefer to remove `-e` and keep only `-n` and `-E`, so that `echo` cannot produce escape sequences the parser never saw. The same reasoning was used to defer `printf` (`:225`). I did not run a reproducer because there is no consumer to run it against.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Approve the deliberate narrowing against spec §6.4 (v1.md:158ff names `tree`, `stat`, `file`, `du`, `grep`, `systemctl` etc. as initial entries), which leaves Conformance rows 1, 2, 3, 5, 6, 28, 41, 52 and the cd note (v1.md:256–261, 283, 297, 308, 365–366) unmet until #12/#198 amend the spec (allowlist.toml:254–269). This also needs the outstanding entry-by-entry manual review (sign-off item 5). It matters because the target's gate-vectors cannot pass with this data, and each retained entry (e.g. `echo -e` and `base64 -d` emitting raw escapes, relying on the §8 render filter; Debian `hostname -s` doing no resolver lookup) is a security-review claim that only the cited manuals settle. Prior-art: I could not check path history here (the target is a single-commit copy), so I rely on the brief's path-history claim (brief.md:17).
- [x] Validation — fitness-to-purpose — Decide whether this data plus the trust-anchor decision is the right input for #12/#198. The anchor is root-owned and located from the installed package's `targets/`, with no cwd, user-config or checkout fallback (allowlist.toml:35–44, threat_model.md:110–119). Approving it commits the future loader to that deployment model, and to an initial allowlist narrower than v1 §6.4 promises users (e.g. `ls -la` and `grep -r` keep asking for confirmation).
- [x] `targets/ubuntu-26.04/allowlist.toml:198` defers `df` because "default filesystem set can include network mounts", under the §6.3 "can open a network connection" bar. But `[ls]` (`:56`), `[realpath]` (`:61`), `[readlink]` (`:66`) and `[cat]` (`:36`) accept arbitrary path operands. Each can force a network connection when the path sits on an NFS/SMB mount or an autofs trigger. A concrete case: `ls /net/fileserver` on a host with the autofs `-hosts` map mounts the server over the network. A stale NFS mount can also hang `realpath -e`. Stock Ubuntu does not ship autofs, and v1 §6.4 lists these readers itself, so this is not an implementation slip. The human needs to decide one of two things. Either §6.3's network rule covers only network-capable commands, not reads of network-backed paths, and the `df` rationale should say that. Or path readers need a remote-mount rule in #198/§8. As it stands, the data applies its own rule unevenly.
- [x] external dependency: loopback-ipv4 — sandbox denies AF_INET sockets, blocking full-suite evidence for the existing Reader HTTP test; the patch's C4 data criterion is verified
- [x] **Hidden second change: a production loader and trust module.** The brief's scope adds "an independent loader/trust check for future consumption" (brief:12), with anchor, ownership, mode and symlink checks and verification of the opened object (brief:28). Its prior-art line names a new `src/nl_shell/allowlist.py` (brief:17). The issue asks for a data file plus decisions. Its "Done when" items are all about the parse, the tests that pin entries, and decisions written "into the spec or the file". For item 5 it only asks to *decide* the integrity mechanism "before #12 reads the allowlist". Loading belongs to #12: "Blocks the allowlist loading in #12" (notes.json body). The module would also be dead code, because nothing consumes it (`src/nl_shell/gate/rules.py:26-28` ignores all data). Recommend splitting it out, or limiting it to a test-only parse of the TOML plus a written §Trusted decision.
- [x] **The trust boundary is undefined against the real layout, so the "untrusted ownership" tests have no oracle.** `TARGETS_ROOT` is the repository checkout next to `src/` ("Not packaged yet (#48, #50)", `src/nl_shell/targets.py:27-28`), so it is owned by the user. The brief requires "an explicit trusted deployment anchor" and refuses "untrusted ownership" (brief:28) without saying which owner is trusted (root? the current uid?) or where the anchor is before packaging exists. Requiring root ownership would refuse every dev checkout. Accepting the current uid makes the check weaker than the existing threat model already assumes for user-owned config (`.oss-scanner/threat_model.md:103-104`). The brief must name the trusted owner and the anchor; otherwise Do invents the policy and the tests pin whatever Do invented.
- [x] **The boundary covers only one file in the folder.** The trust check is scoped to `allowlist.toml`. But `targets.load` already reads `target.toml` with no integrity check (`src/nl_shell/targets.py:156-158`), and `target.toml` names the package-owner query that §7.4 relies on (`docs/design/specs/policy-gate/v1.md:197-199`). `sensitive.toml` and `gate-vectors.toml` sit in the same folder. Issue item 5 is about "Integrity of target **folders**" (`targets/<id>/`), not one file. A threat-model §Trusted entry that covers only the allowlist leaves a sibling file in the same folder as a bypass. The brief should say whether the decision covers the whole folder, and if not, record why.
- [x] **The item-2 decision is inconsistent: `systemctl` and `journalctl` are kept, but `less` is dropped for env-var reasons.** The thread lists `LESS` among the env vars §7.5 does not check that "make an allowlisted command run another program" (notes.json body, item 2). The brief drops `less`/`more`/`man` (brief:27) but keeps `systemctl` and `journalctl`. On a terminal those spawn `less` as their pager, and §7.5 checks only `SYSTEMD_PAGER`/`PAGER`, not `LESS` or `SYSTEMD_LESS` (`v1.md:201-205`). The brief's own caveat ("A baseline environment match is not a general safety guarantee", brief:27) acknowledges this class without applying it. Either justify keeping them (for example, `--no-pager` required), or drop them under the same rule and record it.
- [x] **The success criterion is circular for the many "flags" rows.** §6.4 gives only "flags" for `ls`, `ss`, `history`, `hostname`, `date`, `file`, `ps` and others (`v1.md:160-171`), so the "exact reviewed" flag sets will be authored by Do, and the tests then pin Do's own output (brief:6, 26). Nothing independent checks them. Concrete §6.3 violations in those rows that a self-pinning test would not catch: `history -w/-a/-c/-d` (writes or changes state), `ss -K` (kills sockets), `file -C` (writes a compiled magic file), `hostname -F`/`-b` and `date -s`/`--set` (change system state), `sort -T` (writes temp files). The brief should either list negative families for these rows or require that each flag set be derived from a stated source, such as the manual page. "Human review" alone (brief:37) is not a gate.
- [x] **"Shipped gate still fails closed" cannot fail as scoped.** `rules.classify` returns `mutating` unconditionally (`src/nl_shell/gate/rules.py:26-28`), and `live.resolve` downgrades any `read-only` (`src/nl_shell/gate/live.py:15-19`). The scope does not touch either file. So the before/after classifier test (brief:7) passes trivially and adds no evidence for this change. It only means something as a regression tripwire. Say so, rather than counting it as proof that "no authority is enabled".
- [x] **The T2 claim cannot be verified on the target, and the brief asks Do to record it.** The brief says "The current advisory T2 script already includes `targets/*/*.toml`" and asks Do to "Record that T2 covers the target TOML already" (brief:17, 29). No T2 or threat-model-gate script exists in the target repo: Grep for `targets/` in `scripts/`, `.github/` and `.oss-scanner/` finds only `threat_model.md:40`, and Grep for `security-relevant path` finds nothing. If T2 lives in the PDCA harness, writing that claim into the repo's spec or threat model records a fact about an external tool that a reviewer of this repo cannot check. Cite the harness file, or drop the item from the repo change.
- [x] **The conflict ids are not grounded.** "Conflicts with: 20, 76 … Serialize … on the shared threat model only" (brief:10-11). There is no dependency-state.json or source here showing that #20 or #76 touch `.oss-scanner/threat_model.md`, so the planner or the human should confirm the serialization claim. Smaller point: the brief lists §6.4 `date +FORMAT` as "deferred" (brief:27). That is a narrowing of a v1 entry, which is fine (narrowing raises the class), but it should be recorded next to the entry as issue item "Done when" bullet 3 requires.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] **The data cannot pass policy-gate/v1's own normative conformance vectors.** `docs/design/specs/policy-gate/v1.md:248` says each target MUST have its own vectors, run by #12. The vectors expect these results:
- [x] **`history` is admitted without labelling its output as secret.** `[history]` (`allowlist.toml:314`–315) makes `history` / `history N` read-only. It echoes earlier typed lines such as `export GITHUB_TOKEN=…`, but `env_dumpers` (`targets/ubuntu-26.04/sensitive.toml:15`) covers only env/printenv/set/declare/export. So that output would not be labelled `secret` (§8.4), unlike `printenv` (row 43).
- [x] C5 Causal adequacy — Decision owed: are these narrowings the intended v1 Ubuntu policy, given that they make spec conformance rows unattainable? With this data, row 1 `ls -la` (-l is excluded), row 28 `systemctl status ssh` (omitted) and row 41 `grep -r token ~/src` (`-r` forbidden, `max_operands = 0`) all class as `mutating` (docs/design/specs/policy-gate/v1.md:256, 283, 297), although each row expects `read-only`. The data is safe because it errs closed. However, when #12/#198 run the normative Conformance table against this target, those rows will fail. Either the vectors need a spec amendment (raising a class is v1-compatible per v1.md:241–243, but the rows are normative), or the entries need re-review. The patch records the omissions but not this conflict.
- [x] T5 Judgment — Decision owed: does the human security reviewer accept the source-to-data translation entry by entry (Versioning v1.md:241 requires human review of every added entry)? The fixture shows only that the data matches itself. I could not check the rust-coreutils 0.10.0 / procps / util-linux flag semantics offline. Minor consistency points for that review: `df` is deferred for remote-mount probing (allowlist.toml:278–279), but `du` and `ls` can also walk into automounted network filesystems. Ubuntu's default `l`/`la`/`ll` aliases (`-CF`, `-A`, `-alF`) still class as mutating because `-C`/`-F` are not listed.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-06

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- #198 follow-up (issue_139 sign-off): `df` is excluded for possible network mounts, but `ls`/`cat`/`realpath`/`readlink` accept any path, which may also be on NFS/autofs. Decide whether the §6.3 network rule covers network-backed paths; if so, add a remote-mount rule in #198/§8, otherwise state that in the `df` comment.
