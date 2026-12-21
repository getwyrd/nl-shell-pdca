# Design proposal for issue #80 · Pin the tldr snapshot

- **Slug:** vendor-tldr-snapshot
- **Kind:** enhancement (design proposal)
- **Milestone:** M1 — 26.04 reference system (#21), slice M1.4
- **Goal:** Give the local-reference harvest in #23 a pinned, attributed tldr corpus it can read from a clean checkout while offline.
- **Success criterion:** A clean checkout supplies #23 with an offline, standard-library-readable `vendor/tldr/pages.tar.gz`, and `tests/test_tldr_snapshot.py` asserts 4,834 `pages/common/` and 2,129 `pages/linux/` English Markdown members, all regular files at unique paths directly under those two directories, exact corpus SHA-256 `9533ad67fed189481470458f88ab3f481367d02cdf36ddddc30ce4df9f1cdf71`, exact upstream license SHA-256 `826498c9793c53709035760c33bd6681e48380d34031320447febe675420ef4d`, and the pinned source and attribution strings below in both `vendor/tldr/README.md` and root `NOTICE`, with the same archive validation rejecting a changed page byte and a member outside the allowed paths.
- **Falsifiability:** The driver reconstructs the ordinary `main` base and C4 runs `tests/test_tldr_snapshot.py` directly. The red leg reverses the archive and provenance additions while retaining the test, so an executed test fails at the missing archive assertion. In the green leg, the shipped archive and provenance must pass every assertion and the negative cases must reach their respective byte-integrity and path assertions. Both legs use unmarked pytest functions and local files with the Python standard library.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Difficulty:** medium
- **Surfaces:** data
- **Scope:** Vendor the English common and Linux pages from one upstream revision, retain their license and attribution, and document the local archive as a data input for #23. Out of scope are the rest of #23's reference-system harvest, other platform and language corpora, REPL or installer integration, model training, and #34's dataset and weights licensing policy.
- **Ordering note:** Issue #80 is the sole bundle in this wave. It supplies input for #23, which is outside this batch. The snapshot can be validated independently of #23 and #34.
- **External dependencies:** Creating the vendored artifact requires one-time access to the pinned public tldr source on GitHub. The acquisition section gives the archive URL and the GitHub API route for an environment with approved API access. The standard Python, pytest and Git toolchain suffices once the source is acquired. C4 and #23's archive read require no network.
- **Repro instruction:** At `origin/main` (`cc2c09722f648d21b517801638fe74678bd18833` at Plan), `git -C <target-checkout> ls-tree -r --name-only origin/main -- vendor/tldr tests/test_tldr_snapshot.py` returns nothing. C4 retains the new test while reversing the archive and exercises that same missing-archive assertion. The green leg must read the shipped archive, license and provenance records and exercise the corruption cases below.
- **Test file:** `tests/test_tldr_snapshot.py`
- **Citations expected:** Cite `docs/design/adr/0003-locally-complete.md:22` for offline use, `docs/design/adr/0016-taint-model-v2.md:43` and `.oss-scanner/threat_model.md:102` for the vendor-controlled local-reference input, `docs/design/adr/0010-generic-training-data-local-personalization.md:18` and `docs/design/adr/0022-english-input-first-replies-follow-locale.md:16` for the first-release corpus, `docs/design/adr/0012-apache-2-and-dco.md:18` and `NOTICE:4` for separate data licensing, and `scripts/harvest_inventory.py:121` for the existing inventory tool's separate output. Cite `pyproject.toml:36` and `tests/conftest.py:48` for pytest collection and the unmarked offline test.
- **Prior-art check (triage cycles):** Merged `origin/main` path history for `NOTICE`, `vendor/tldr/` and `tests/test_tldr_snapshot.py` contains only the existing project notice. The open PR #307 and the closed-unmerged PR #227 have no overlap with those paths. The prior issue branch contains `58ee48344ca54b08a1f8780dc737de5d9dcb015d`, which adds `tests/test_tldr_snapshot.py` and uses a JSONL corpus under `data/tldr/` from a different upstream commit. It is absent from `main` and has no GitHub PR under that head. Merged #282 added `scripts/harvest_inventory.py` for the command identity inventory. Issue #23 remains open and requests the #80 snapshot as an input.
- **Disposition hint:** new-feature

## Motivation

The design already assigns vendored tldr material to `local-reference` and includes tldr in the generic training source. The current checkout provides neither a tldr corpus nor its provenance. The Ubuntu 26.04 harvest needs an offline input with a reproducible identity. [Issue #80](https://github.com/getwyrd/nl-shell/issues/80) · [Issue #23](https://github.com/getwyrd/nl-shell/issues/23)

## Design

Vendor the unmodified English Markdown page bytes at upstream commit `5219611e1c9df115b63013f71a06e59dff5c6ff3`. The corpus consists of every regular Markdown file directly under `pages/common/` and `pages/linux/`, stored at those relative paths in `vendor/tldr/pages.tar.gz`. The pin contains 4,834 common and 2,129 Linux pages. Preserve both directory names so entries with the same basename remain distinct. The archive is data. The harvest can read the member names and bytes with `tarfile` without extracting to a privileged location or running any example commands. [Pinned upstream tree](https://github.com/tldr-pages/tldr/tree/5219611e1c9df115b63013f71a06e59dff5c6ff3)

Copy upstream `LICENSE.md` byte for byte to `vendor/tldr/LICENSE.md`. Its SHA-256 is `826498c9793c53709035760c33bd6681e48380d34031320447febe675420ef4d`. Require the following literal strings in `vendor/tldr/README.md` and in a new root `NOTICE` attribution labeled with `vendor/tldr/pages.tar.gz`. The README also documents regeneration and includes a standard-library read example. [Pinned upstream license](https://github.com/tldr-pages/tldr/blob/5219611e1c9df115b63013f71a06e59dff5c6ff3/LICENSE.md)

- `tldr-pages team and contributors`
- `https://github.com/tldr-pages/tldr/tree/5219611e1c9df115b63013f71a06e59dff5c6ff3`
- `Creative Commons Attribution 4.0 International License`
- `https://creativecommons.org/licenses/by/4.0/`
- `nl-shell selected and repackaged pages/common/ and pages/linux/. The page bytes are unchanged.`

Check the archive's exact files and bytes with the corpus digest derived below. In the same unmarked pytest file, use the validation that reads the real archive on two temporary variants. Change one byte of an existing page while preserving all names, sizes and counts, and assert rejection for the digest mismatch. Separately add a regular Markdown member outside the two allowed directories and assert rejection for its path. Require unique regular members, both directory counts, the literal digest, the license hash and each credit string in the positive test. Keep reads in test functions so a missing archive fails after collection. Include the archive as a Git binary patch. C4 classifies the archive as production, keeps `tests/test_tldr_snapshot.py` for the red leg, and reverses the non-test hunks including the provenance files.

### Acquisition and digest derivation

Use the [pinned source tarball](https://codeload.github.com/tldr-pages/tldr/tar.gz/5219611e1c9df115b63013f71a06e59dff5c6ff3). In a builder environment with approved GitHub API access, the alternative is to read `GET /repos/tldr-pages/tldr/git/trees/{sha}` for `pages/common` (`fdb8370b0037842eefeda71e257b05491ca82b00`) and `pages/linux` (`4803fe00b1cfe57ea258225323373e1f2f163e82`). Retrieve the listed blobs and `LICENSE.md` blob `9b4ebcb9a886af3506c5d42f1dcf1253a520efbe` with `GET /repos/tldr-pages/tldr/git/blobs/{sha}` and decode the REST response's base64 content to raw bytes. Package only the full selected corpus at this revision. If both acquisition routes fail, stop and report the unmet dependency in `build-notes.md`.

Plan derived the expected values from the original upstream tarball with the following command. Include this derivation in `vendor/tldr/README.md`. The path is relative to the upstream repository root after stripping the tarball's `tldr-<commit>/` prefix. Sort by UTF-8 path bytes and use LF line endings in the hashed manifest.

```bash
python3 - <<'PY'
from collections import Counter
from hashlib import sha256
from io import BytesIO
import tarfile
from urllib.request import urlopen

pin = "5219611e1c9df115b63013f71a06e59dff5c6ff3"
prefix = f"tldr-{pin}/"
with urlopen(f"https://codeload.github.com/tldr-pages/tldr/tar.gz/{pin}", timeout=60) as response:
    source = BytesIO(response.read())
with tarfile.open(fileobj=source, mode="r:gz") as archive:
    pages = {}
    counts = Counter()
    for member in archive:
        if not member.name.startswith(prefix):
            continue
        path = member.name[len(prefix):]
        parts = path.split("/")
        if len(parts) != 3 or parts[0] != "pages" or parts[1] not in {"common", "linux"}:
            continue
        assert member.isfile() and path.endswith(".md") and path not in pages
        pages[path] = sha256(archive.extractfile(member).read()).hexdigest()
        counts[parts[1]] += 1
    manifest = b"".join(
        f"{pages[path]}  {path}\n".encode("utf-8")
        for path in sorted(pages, key=lambda path: path.encode("utf-8"))
    )
    print(dict(sorted(counts.items())))
    print(sha256(manifest).hexdigest())
    print(sha256(archive.extractfile(prefix + "LICENSE.md").read()).hexdigest())
PY
```

## Alternatives considered

The tracker also allows a fetch pinned to an upstream commit. A checked-in archive lets a clean checkout supply the same real corpus to C4 and #23 while offline. Storing the selected files individually would add 6,963 Markdown files and 4,142,037 bytes of page text. The archive keeps the original member paths available to harvest readers.

## Impact & compatibility

This slice adds a repository data input, its provenance and one test. No user migration or application interface change is required. The trust boundary remains the project-controlled snapshot documented in ADR-0016. Issue #23 owns combining the archive with the other reference inputs, and #34 owns downstream redistribution rules for the dataset and weights.

## Open questions

None for this slice.

## STOP discipline

The driver may publish a draft PR. Ready status, approval and merge are reserved for human sign-off.
