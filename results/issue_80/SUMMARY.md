# Result — issue 80 / vendor-tldr-snapshot

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Give the local-reference harvest in #23 a pinned, attributed tldr corpus it can read from a clean checkout while offline.
- Success criterion: A clean checkout supplies #23 with an offline, standard-library-readable `vendor/tldr/pages.tar.gz`, and `tests/test_tldr_snapshot.py` asserts 4,834 `pages/common/` and 2,129 `pages/linux/` English Markdown members, all regular files at unique paths directly under those two directories, exact corpus SHA-256 `9533ad67fed189481470458f88ab3f481367d02cdf36ddddc30ce4df9f1cdf71`, exact upstream license SHA-256 `826498c9793c53709035760c33bd6681e48380d34031320447febe675420ef4d`, and the pinned source and attribution strings below in both `vendor/tldr/README.md` and root `NOTICE`, with the same archive validation rejecting a changed page byte and a member outside the allowed paths.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Vendor the English common and Linux pages from one upstream revision, retain their license and attribution, and document the local archive as a data input for #23. Out of scope are the rest of #23's reference-system harvest, other platform and language corpora, REPL or installer integration, model training, and #34's dataset and weights licensing policy.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (3 of 3 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — no security-relevant path touched
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** issue #80 (M1.4). Vendor a pinned, attributed, offline-readable English tldr corpus (`pages/common` + `pages/linux` at upstream `5219611e`) as `vendor/tldr/pages.tar.gz`, with its license, README/NOTICE provenance and `tests/test_tldr_snapshot.py`, as input for the #23 local-reference harvest.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable success criterion: exact counts 4834/2129, corpus SHA `9533ad67…`, license SHA `826498c9…`, five literal credit strings, and two negative cases. Scope is bounded, with #23 and #34 out of scope. The cited grounding holds at `docs/design/adr/0003-locally-complete.md:22`, `docs/design/adr/0016-taint-model-v2.md:43` and `.oss-scanner/threat_model.md:102`. One brief citation drifts: `scripts/harvest_inventory.py:121` is a `print("version =", …)` line, not obviously "separate output". This is cosmetic. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran this myself in `$PDCA_TARGET`: `git stash` on NOTICE plus moving `vendor/` aside, keeping the test. Result: 3 failed, each `AssertionError: missing archive: …/vendor/tldr/pages.tar.gz` (`tests/test_tldr_snapshot.py:29`). This matches the brief's expected missing-archive red and `gate-logs/C4-verify.log` (FFF). |
| C3 Change | PASS | `patch.diff` touches only the five planned paths: `NOTICE` (appended attribution block, `NOTICE:8-14`), `vendor/tldr/{LICENSE.md,README.md,pages.tar.gz}` and `tests/test_tldr_snapshot.py`. There is no code or runtime surface and no scope creep. The archive ships as a Git binary patch, as the brief requires. |
| C4 Verification (red→green) | PASS | My independent re-run went 3 failed (red) → 3 passed (green) in about 1 s, matching `gate-logs/C4-verify.log` ("3 passed", then "FFF" on the reverted leg). Both legs are unmarked offline pytest using only the standard library. |
| C5 Causal adequacy | PASS | The test checks content, not presence. I fetched the pinned upstream tarball and found all 6,963 selected pages byte-identical to the archive members. Running the README's regeneration recipe in scratch reproduced `pages.tar.gz` and `LICENSE.md` **byte-for-byte** (`cmp` identical; gzip mtime=0; members mode 0644, uid/gid 0, mtime 0). Both negative cases fail at the intended assertion: digest at `tests/test_tldr_snapshot.py:51`, path at `:39`. No capability probe or symptom guard was added. |
| T1 Structure | PASS | Third-party data sits under a new `vendor/tldr/` with its own LICENSE and README, and the test lives under `tests/`. That is consistent with ADR-0016's "vendored tldr snapshot" placement (`docs/design/adr/0016-taint-model-v2.md:43`). No gate is configured, so this verdict comes from my own review. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: "no security-relevant path touched". The snapshot is the `local-reference` input the threat model already lists (`.oss-scanner/threat_model.md:102`). The README read example uses `extractfile` only and never extracts to the filesystem. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 2305 passed, 2 skipped (marker-gated) for the full suite on the patched worktree. The new test runs in about 1 s and needs no network. |
| T4 Contribution | PASS | `host-docs` passed (`gate-logs/host-docs.log`: docs-immutability OK, 0 broken links, 30 ADRs, 0 problems). `T4-contribution` is `deferred` and so N/A here: `pr-description.md` is not drafted yet, and that substantive audit re-runs at publish. |
| T5 Judgment | NEEDS-HUMAN | Owed: confirm it is acceptable to (a) commit about 1.3 MB of CC-BY-4.0 data permanently into the Apache-2.0 repo's git history, given ADR-0012's separate data licensing (`docs/design/adr/0012-apache-2-and-dco.md:18`), and (b) accept the brief's prior-art account. The sandbox target is a single squashed commit, so I could not mechanically check merged path history or the unmerged branch `58ee4834…` (JSONL under `data/tldr/`, different pin). That is a competing design someone should retire explicitly. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Owed: confirm this archive shape fits what #23's harvest will consume: tar.gz of raw Markdown pages keyed by upstream path, English common+linux only, pinned to `5219611e`. #23 is outside this batch and nothing here exercises a real consumer. The fidelity I verified (byte-identical to upstream, reproducible build) does not by itself establish that the shape is useful to #23. |

Notes:
- External dependency (one-time GitHub source access) is **discharged**: this sandbox had network access, I fetched the pinned codeload tarball myself, and the corpus and regeneration were confirmed against it. No shim, curated fixture or code-read stands in for it.
- No `$PDCA_TARGET` staleness: the patch applies at the base `cc2c0972…`, as recorded in the target's single commit.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue #80, vendor-tldr-snapshot

I tried to refute the fix and could not. Each attempt is listed below with what I ran against `$PDCA_TARGET`.

- **Green leg reproduced.** `tests/test_tldr_snapshot.py` passes 3 of 3 at `$PDCA_TARGET`. The test reads the shipped `vendor/tldr/pages.tar.gz` directly (`tests/test_tldr_snapshot.py:13-15`). It does not use a copy or a re-implementation. The archive at the target has git blob `0d275202…`, which matches the `index` line for that file in patch.diff.
- **Red leg holds up.** `gate-logs/C4-verify.log` shows all 3 tests failing at `tests/test_tldr_snapshot.py:29` with `missing archive`. That is the failure the brief asks for. The archive is checked inside the test functions, so the failure comes after collection and is not a collection error.
- **The digest test cannot pass by agreeing with itself.** `CORPUS_SHA256` (`tests/test_tldr_snapshot.py:17`) and `LICENSE_SHA256` (`:18`) are the literal values the brief fixed at Plan, derived from the upstream tarball. They were not computed from the builder's archive. The LICENSE.md git blob in the diff (`9b4ebcb9…`) also matches the upstream blob SHA named in the brief.
- **Negative tests catch weakened checks.** I copied the test and loosened `MEMBER_PATH` (`tests/test_tldr_snapshot.py:16`) to `pages/(\w+)/[^/]+\.md`. `test_rejects_member_outside_allowed_paths` then failed: the extra `pages/windows/` member hit the count assertion, and its message did not match the expected `match=`. `test_rejects_changed_page_byte` flips 1 byte and keeps names, sizes and counts the same (`:59-60`), so only the digest assertion at `:51` can reject it.
- **Archive contents checked directly.** The archive has 6,963 members, all regular files (`REGTYPE`), with mode 0644, mtime 0, uid/gid 0 and no owner names. There are no pax or longname members and no non-ASCII names. No two names differ only by case, so extraction on a case-insensitive filesystem is safe. No page contains CRLF. The page bytes total 4,142,037, which matches the brief. `pages/common/tar.md`, used in the README read example, exists.
- **Regeneration is reproducible here.** I ran the packing half of the README recipe (`vendor/tldr/README.md:77-86`: gzip with `mtime=0`, PAX tar, paths sorted by UTF-8 bytes) over the archive's own pages. It rebuilt `pages.tar.gz` byte for byte. One limit: the compressed bytes may still vary with the zlib version. The README makes the manifest digest the identity, not the gzip bytes, so this does not count against the fix.
- **A clean checkout includes the files.** Neither `.gitignore` nor `.gitattributes` affects `vendor/tldr/*`, and `git check-ignore` returns nothing. The archive is a plain git binary patch, not LFS.
- **Small gap, not a defect.** No negative test feeds a duplicate member or a non-regular member (symlink or hardlink) into the checks at `tests/test_tldr_snapshot.py:40-41`. The brief requires negative cases only for a changed byte and an outside path, so these assertions are covered by the positive test alone. I don't count this as a refutation.
- **Not verified offline.** I could not confirm that the pages match upstream commit `5219611e…` byte for byte, because there is no network access. That match depends on Plan's literal digest. This does not refute the fix. A human can confirm it by running the derivation in the README once with network access.

I tried to refute the red→green evidence, the strength of the negative tests, the archive's metadata and reproducibility, and its presence in a clean checkout. I found nothing to refute and have no NEEDS-HUMAN findings.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — issue #80 (vendor-tldr-snapshot)

**Attacker-reachable inputs touched by this diff: none.** The patch adds project-controlled data (`vendor/tldr/pages.tar.gz`, `LICENSE.md`, `README.md`), a `NOTICE` attribution and an offline test. No runtime code changes. The threat model already lists "the vendored tldr snapshot" as **trusted / local-reference** (`.oss-scanner/threat_model.md:101-102`, ADR-0016 `docs/design/adr/0016-taint-model-v2.md:43`). None of the 11 untrusted entry points (`threat_model.md:61-92`) is reached. Nothing in `src/` reads the archive yet; #23 owns that.

## What I checked (no finding)

- **Supply-chain integrity of the data that will later be trusted.** I read the shipped archive with `tarfile` and did not extract it to disk. It holds 6,963 members, all regular files (type `0`), mode 0644, uid/gid 0 and blank owner names, 4,142,037 page bytes in total. Every name is ASCII. No page contains C0 control or DEL bytes (so no ESC/OSC terminal sequences), and none contains bidi-override or zero-width characters (U+202A–202E, U+2066–2069, U+200B–200F). Nothing in the content could become a hidden injection when #23 later feeds these pages to the model labelled as local-reference. The content is pinned by the corpus SHA-256 that `tests/test_tldr_snapshot.py:17` and `:51` assert. C4 passed (`gate-logs/C4-verify.log`).
- **Path traversal / link members.** `tests/test_tldr_snapshot.py:38-41` uses `fullmatch` against `pages/(common|linux)/[^/\\]+\.md` and requires `isfile()`. That rejects `..`, absolute paths, deeper nesting, symlinks and hardlinks. The README read example (`vendor/tldr/README.md:27-31`) uses `extractfile` and never `extract`/`extractall`, so nothing is written to the filesystem.
- **Regeneration script** (`vendor/tldr/README.md:42-89`). It fetches over HTTPS from a pinned commit. Before it writes anything it asserts the page counts, the corpus digest and the license digest, so a tampered download cannot replace the archive without failing. It is a maintainer step and never runs at runtime or install time.
- **Test coverage of the integrity property.** The negative tests cover a changed page byte (`tests/test_tldr_snapshot.py:80-84`) and a member outside the allowed paths (`:87-92`). They do not cover a symlink member or a duplicate member. Both checks exist (`:40-41`), and the archive is project-controlled rather than attacker-supplied. This is advisory only, not a finding against this threat model.
- **Threat-model touch.** T2 reports no security-relevant path touched (`gate-logs/T2-threat-model.log`). That is consistent, because the threat model already names this snapshot as local-reference.

## Findings

None. The diff adds pinned, digest-checked, project-controlled data. The threat model already classes it as local-reference, and the diff adds no new trust boundary or runtime path. When #23 starts reading this archive into model context, that change is the one to review. It must keep the local-reference label and must never mark these pages trusted (`threat_model.md:182-183`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Owed: confirm it is acceptable to (a) commit about 1.3 MB of CC-BY-4.0 data permanently into the Apache-2.0 repo's git history, given ADR-0012's separate data licensing (`docs/design/adr/0012-apache-2-and-dco.md:18`), and (b) accept the brief's prior-art account. The sandbox target is a single squashed commit, so I could not mechanically check merged path history or the unmerged branch `58ee4834…` (JSONL under `data/tldr/`, different pin). That is a competing design someone should retire explicitly.
- [x] Validation — fitness-to-purpose — Owed: confirm this archive shape fits what #23's harvest will consume: tar.gz of raw Markdown pages keyed by upstream path, English common+linux only, pinned to `5219611e`. #23 is outside this batch and nothing here exercises a real consumer. The fidelity I verified (byte-identical to upstream, reproducible build) does not by itself establish that the shape is useful to #23.
- [x] **The red→green pair does not prove the content claim.** Brief line 8: "With the production patch reversed, the archive does not exist and the test fails at its presence assertion." A test that only asserts `pages.tar.gz` exists would give the same C4 result. The digest, member-type, path and provenance assertions (line 31) are never shown to fail. Require, in the success criterion, that the test assert these items by name: the full digest literal, the 4,834 and 2,129 counts (line 27 states them, but line 31 does not ask for them to be asserted), regular files only, unique paths, and nothing outside the two directories. Require a reviewer to check each assertion, or require a negative case, such as running the same checker on an in-memory archive with one altered byte or one extra member.
- [x] **"Match the verified pin" rests on a digest with no stated origin.** Lines 7 and 31 call `9533ad67…cf71` "the upstream content digest". The algorithm described (sorted `sha256  path` lines) is the brief's own construction, and the brief shows no upstream publication of it and no command that produced it. `sources/` holds only design docs, so no offline gate or reviewer can tell whether the constant came from commit `5219611e…`. A test comparing the archive with it proves only that the archive matches the brief. Either record the exact derivation command in the brief and in `vendor/tldr/README.md`, or also pin the upstream git tree ids of `pages/common` and `pages/linux` at that commit. The test can recompute blob and tree SHA-1 ids from the member bytes with `hashlib`, and anyone can compare them with `git ls-tree` upstream. Also fix the sort rule (for example, byte order of the UTF-8 relative path) and say what "relative path" is relative to (`pages/common/x.md` or `common/x.md`).
- [x] **The license and attribution half of the criterion has no expected value.** Line 7 says the "CC BY 4.0 license and contributor attribution match the verified pin below", but the design below gives neither the attribution text nor a hash of `LICENSE.md`. It says only "Record … contributor attribution" and "Add a path-specific tldr attribution to the root `NOTICE`" (line 29). "License information agree across the accompanying records" (line 31) would pass with a paraphrased or wrong credit in all three files. State the required attribution strings (creator credit, source URL, license name and URL, the note that the bytes are unchanged and were repackaged), which files must contain them, and the SHA-256 of the pinned upstream `LICENSE.md`. The test can then assert exact values.
- [x] **The network need is declared as no dependency.** Line 14 says "External dependencies: none", then says creating the artifact "requires one-time access to the pinned public upstream archive with the existing GitHub tooling". The build step (Do) cannot make this artifact without fetching it. The brief does not say that Do's environment has network access or GitHub tooling, or what to do if it does not. Declare the fetch as an external dependency, name the command or URL, and say that Do must stop and report if the fetch fails, not substitute another revision or a partial corpus.
- [x] size backstop — this slice is behaving oversized: patch is 1656 KB (threshold 300 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] external dependency: github-https — DNS/HTTPS acquisition unavailable; blocks the real 6,837-page corpus, original license, and actual inventory comparison
- [x] external dependency: audit-socket-runtime — sandbox rejects socket creation with PermissionError before connect_ex reaches socket.connect; blocks the required network audit positive control
- [x] external dependency: pre-commit — configured commit-hook runner is not installed; complete target hooks could not be exercised
- [x] **The main success clause can't be checked offline, so a fake corpus would pass it.** The brief says the test "verifies a nonempty vendored … snapshot against its recorded immutable upstream revision and content hashes". The patch writes both the revision and the hashes. An offline test can therefore only check that the corpus agrees with its own manifest. It can't check that the content really is tldr-pages@`eacda70…`. A made-up or locally edited corpus with hashes recomputed to match would turn green. The only real check against upstream is moved to "record a real upstream acquisition/integrity comparison in Do's evidence" (Design ¶3), and no gate runs that. Fix: say plainly that the gated check is self-consistency only. Then either pin an external anchor the test can check offline and that Do cannot choose, such as the upstream git tree/blob SHA-1s for `pages/common/tar.md` and `pages/linux/apt.md` (and ideally the `pages/` tree hash) written into the brief now from the Plan-time API check, or name the reviewer step that re-runs the refresh/verify command against GitHub.
- [x] **No mechanism is given to prove the code "neither accesses the network nor executes page examples".** The brief requires this in the success criterion and the repro, but never says how a test would show it. Nothing in `pyproject.toml:34-44` blocks network access (no plugin, no marker). If no mechanism is named, Do can write an assertion that passes no matter what the code does. Name one, for example: run the subprocess with a `sitecustomize`/`sys.addaudithook` that fails on `socket.connect`, `subprocess.Popen` and `os.system`/`exec*`, and add a positive control showing the hook trips.
- [x] **The brief says "never trusted", but the threat model lists the snapshot under "Trusted:".** Brief line 8 says "vendored tldr is local-reference, never trusted". The target's `.oss-scanner/threat_model.md:97-102` puts "the vendored tldr snapshot (local-reference, ADR-0016)" under the **Trusted:** heading. ADR-0016:43 labels it `local-reference`, which is a separate class from `trusted` (:41). Design ¶4 says the brief will "Update the threat model to describe … reference text is data, not executable code or trusted instructions". That edit either reclassifies the snapshot in a security document or contradicts its current wording. That is a security-model decision hidden inside a data-vendoring slice. The brief should either quote the current lines and say exactly what changes (for example, moving it out of "Trusted:" or adding a "local-reference" heading), or leave that edit out.
- [x] **The scope covers four deliverables, not one.** The thread asks only for a pinned snapshot plus license/attribution that #23 "can include". The brief also commits Do to (1) the corpus and metadata, (2) a reader/export CLI with an acquisition/refresh command (`scripts/tldr_snapshot.py`, Design ¶3), (3) a new design proposal `docs/design/proposals/draft/0002-pinned-tldr-snapshot.md` with an index row, and (4) the threat-model edit above. `docs/design/proposals/README.md:9` reserves proposals for "larger changes and milestone plans". A proposal shipped together with its own implementation is a second deliverable, and it adds `docs_checks.py` immutability/status surface. The refresh/acquisition code path is network code, and no gated test can run it offline. Consider dropping the proposal, or making it the only deliverable, and splitting refresh tooling from the read/export path.
- [x] **The brief cites a frozen document as its invariant.** "Invariant to restore" and "Citations expected" rely on `docs/plan.md:21–27,94–99,268`. But `docs/plan.md:3-8` says: "**Historical — frozen on 2026-10-14.** … no longer maintained and already differs from the decisions … The live design is in design/". The live statement of the same invariant is ADR-0003 (`docs/design/adr/0003-locally-complete.md:22-23`), and the brief never cites it. That ADR also says local reference is "harvested at install time", and `docs/plan.md:99` says harvested reference docs "need not be redistributed". So the brief should say why redistributing tldr in-repo (rather than fetching it reproducibly, which the thread also allows) is consistent with ADR-0003, instead of resting on the frozen plan.
- [x] **The patch would be too large to review, and that clashes with the contribution gate.** All English `pages/common` + `pages/linux` pages is several thousand pages, roughly megabytes of text, in one JSONL file plus per-page hashes. The brief notes T4 contribution is gating ("Verification contract") but never sizes the diff or says how a reviewer or the reverted C4 leg handles a multi-MB hunk. State the expected page count and byte size, and say whether `.gitattributes` (absent in the target) should mark the file `-diff`/`linguist-vendored`, so the review surface is a known quantity and not a surprise at Check.
- [x] **The milestone citation doesn't resolve in the target.** The brief says "issue slice M1.4; proposal 0001 §M1". `docs/design/proposals/draft/0001-implementation-arc.md:62-72` (§M1) never mentions tldr or an M1.4 slice. M1's "Done when" covers the VM, harvest and sudo-rs. Training-data license checks belong to M2 (:78-79). "M1.4" exists only in the issue title. This is minor, but don't cite it as proposal authority. Also, `pdca.toml` and `engine/scripts/run-verify.sh` (cited under "Verification contract") don't exist in the target, so those claims can't be checked from here.
- [x] external dependency: github-https — DNS/network access to GitHub blocks acquisition of the pinned source and therefore production implementation and green verification.
- [x] external dependency: pre-commit — missing executable blocks running the target's configured commit hooks; committability is unverified.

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
- By / date: Eduard Ralph / 2026-12-17

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
