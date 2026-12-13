## Summary

**User impact:** When a Bash command spans multiple lines, nl-shell can misread the command name or give a misleading reason for rejecting a redirect.

Upgrade the Bash command reader to bashwalker 0.2.1 so nl-shell handles these line breaks more like Bash.

Reported in [#289](https://github.com/getwyrd/nl-shell/issues/289).

## What to look at

Start with the version pin in `pyproject.toml` and the command-count check in `tests/test_policy_gate.py`. The quickest example is a redirect with `>` and `&3` on either side of a backslash-newline. Bash reads them as one redirect, and nl-shell still rejects it.

From the nl-shell checkout with bashwalker 0.2.1 and the test dependencies installed, run:

```sh
python3 -m pytest -q tests/test_bashwalker_pin.py tests/test_policy_gate.py -k 'pin or rule2'
```

## Root cause

The project pins bashwalker 0.2.0, which misreads some words and redirects split by a continuation. The Rule 2 test helper `_tree_counts` parses the raw input, so it counts the split redirect as two commands where Bash and bashwalker 0.2.1 see one. See `pyproject.toml:17-22` and `tests/test_policy_gate.py:335-349` on `main`.

## Fix

Pin bashwalker to 0.2.1, which requires the same versions of tree-sitter and tree-sitter-bash. The Rule 2 test helper now joins removable continuations and reparses after each join, since a join can change how Bash reads a later comment or here-document. Tests cover paired backslashes and literal backslash-newlines in comments, single-quoted strings, ANSI-C quoted strings, and quoted here-documents.

Record the verdict comparison in ADR-0029 and describe the walker behavior shared by both versions in the threat model. See `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:57-61`, and `.oss-scanner/threat_model.md:232-235` on `main`.

## Verification

Line references are to `main` at `a585e733564c4dbc0fb0471049803ed6779a3f63`.

- **The dependency pins match the installed packages.** The check compares the manifest with installed versions and bashwalker's declared grammar requirements. With 0.2.1 installed, reverting the manifest to the old pin fails at the version comparison. The patched pin passes. See `pyproject.toml:17-22` and `tests/test_bashwalker_pin.py:13-34`.
- **The command-count check matches Bash on the split redirect.** With 0.2.1 installed, the original Rule 2 test fails because the raw parse counts two commands and the walker reports one. With the patch, both count one, and the redirect rejection test still passes. The continuation tests also catch the loss of double-quote handling and incorrect treatment of unquoted here-documents. Two cases where the installed walker still differs from Bash check the test helper against Bash's count alone. See `tests/test_policy_gate.py:135-136`, `tests/test_policy_gate.py:335-349`, and `tests/test_policy_gate.py:364-381`.
- **The patched suite passes.** Both focused test files pass all 191 tests. The full suite recorded 2,123 passed and 2 skipped.

### Verdict comparison

Compared bashwalker 0.2.0 and 0.2.1 through `nl_shell.gate.classify` for Ubuntu 26.04, using distinct string literals from the tests and generated Rule 4 redirect combinations. See the comparison requirement in `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46` and the redirect inputs in `tests/test_policy_gate.py:536-538` on `main`.

| Input origin | Same classification and rejection | Stricter | Looser |
| --- | ---: | ---: | ---: |
| Proposed commands | 10,435 | 2 | 0 |
| Typed commands | 10,435 | 2 | 0 |

All four inputs with changed results are below. Changes apply to both origins, and the rejection decision stayed the same in every case. The totals count diagnostic-only changes under the same classification and rejection.

| Input as a Python string literal | Change | Source on `main` |
| --- | --- | --- |
| `"sud\\\no x"` | `mutating` → `privileged` because the gate treats the joined command word as unreadable. Proposals stay rejected and typed input stays accepted. | `tests/test_failure_classes.py:256` |
| `"с\\\nurl x"` (initial Cyrillic `с`) | `mutating` → `privileged` for the same reason. Proposals stay rejected and typed input stays accepted. | `tests/test_gate_words.py:68-70` |
| `"echo d 3\\\n>x"` | Still `mutating` and rejected. The diagnostic now identifies descriptor `3` in `3>x` instead of reporting `>x` alone. | `tests/test_policy_gate.py:136`, `tests/test_policy_gate.py:316` |
| `"echo hi >\\\n&3"` | Still `mutating` and rejected. The diagnostic now identifies duplication from descriptor `3` instead of an unreadable redirect target. | `tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:315` |

The five inputs checked from #212 and #213 keep the same classification, rejection decision, and diagnostic in both versions.

Fixes #289
