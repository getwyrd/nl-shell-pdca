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
