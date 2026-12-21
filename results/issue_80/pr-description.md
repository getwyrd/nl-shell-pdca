## Summary

**User impact:** When preparing command references offline from a fresh nl-shell checkout, users are missing the tldr command examples.

Ship a fixed set of English tldr examples for common and Linux commands so the reference harvest in #23 can read them offline.

Reported in [#80](https://github.com/getwyrd/nl-shell/issues/80).

## What to look at

Start with `vendor/tldr/README.md`. Its “Read from a checkout” example shows how to open the `tar` help page from the archive using Python. To check the entire snapshot from the repository root, run `python3 -m pytest tests/test_tldr_snapshot.py` with pytest already installed.

## Root cause

The local-reference design calls for vendored tldr pages, but `main` contains no tldr snapshot. The existing inventory tool emits command records, so it cannot supply the Markdown page text the harvest needs.

## Fix

Package 4,834 common and 2,129 Linux pages from tldr-pages revision `5219611e1c9df115b63013f71a06e59dff5c6ff3` in `vendor/tldr/pages.tar.gz`, preserving their upstream paths and bytes. Include the upstream license verbatim and credit the contributors under CC BY 4.0 in both the vendor README and the root `NOTICE`. The README documents how to reproduce the archive. This PR supplies the data input for #23.

## Verification

- **Offline availability.** On target `main`, `docs/design/adr/0003-locally-complete.md:19-23` specifies offline reference material, `docs/design/adr/0016-taint-model-v2.md:41-45` and `.oss-scanner/threat_model.md:100-102` identify tldr as local-reference, and `scripts/harvest_inventory.py:121-125` shows the separate command inventory output. The target tree has no `vendor/tldr/` directory. With the new tests retained and the data additions reverted, all three fail at the missing-archive assertion. With the additions restored, all three pass using local files. Target test discovery and marker handling are in `pyproject.toml:36-40` and `tests/conftest.py:48-52`.
- **Page selection and integrity.** Target `main` identifies tldr as a reference source and specifies English grounding data in `docs/design/adr/0010-generic-training-data-local-personalization.md:18-21` and `docs/design/adr/0022-english-input-first-replies-follow-locale.md:15-17`. The new `tests/test_tldr_snapshot.py:33-51` checks both directory counts, unique regular Markdown members, and the pinned path-and-content digest. The same validator rejects a one-byte change and an extra member outside the allowed directories in `tests/test_tldr_snapshot.py:80-92`. Review compared every page with the pinned upstream tarball and reproduced the archive byte for byte.
- **License and attribution.** Target `main` documents separate data licensing in `docs/design/adr/0012-apache-2-and-dco.md:18-20` and carries the project's Apache notice at `NOTICE:4-6`. The new test checks the upstream license's SHA-256 and the required attribution in both records at `tests/test_tldr_snapshot.py:69-77`. Review reproduced the license file byte for byte.
- **Full pytest suite.** The patched checkout recorded 2,305 passed and two skips.

Fixes #80
