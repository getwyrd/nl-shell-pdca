# Build notes — #20

## Scope and citations

The patch targets `origin/main` at `da545f6f1f1407992a08887ce240090a94996dcc`.
The harness worktree is at folded base `dd83ebca2de3aff6bcce61bb1e07260e7693dc92`.
Neither planned path differs between those bases. On the target, the insertion follows
`docs/design/adr/README.md:91`. The new file follows
`docs/design/templates/adr.md:13–34`, the Proposed precedent at
`docs/design/adr/0025-sensitive-paths.md:1–10,26–41`, and the index process at
`docs/design/adr/README.md:35–46,87,91`. The new file has no preimage.
References to ADR-0030 below are post-patch line numbers.

| Decision-review area | What target main establishes, and what the patch adds |
| --- | --- |
| Environment capture and ownership | `docs/design/architecture/08-crosscutting-concepts.md:14–26` leaves the filter open. `docs/design/adr/0016-taint-model-v2.md:37–49` gives provenance exceptions, not admission. `src/nl_shell/session.py:641–644` locates the spawn snapshot. `docs/design/adr/0020-configuration-and-file-locations.md:30–44` locates the settings registry. ADR-0030:28–54,237–239 decides drop/admit, glibc equivalence, trusted system inventories, invalid TERM, package ownership and no user override. ADR-0025 remains the owner of the per-target dumper list and path policy (`docs/design/adr/0025-sensitive-paths.md:26–41`). |
| Ordinary captured output | `docs/design/architecture/08-crosscutting-concepts.md:18–20` describes output tails and reader routing without a content rule. `docs/design/adr/0025-sensitive-paths.md:19–21,40–41` leaves detection to #20. `docs/design/specs/pty-protocol/v1.md:449–473` spells out the expected stops. ADR-0030:56–170,240–254,256–259 gives the result for matching and benign text, including compound/plural names, headers, URLs, terminal normalization, paths, seeded literals, expected gaps, truncation and actual failure. |
| Screen-only output and the model views | `docs/design/adr/0025-sensitive-paths.md:36–41` already excludes secret output. `src/nl_shell/repl.py:316–345,363–369` shows exit-status-only state and the last request rendered by `:context`. `src/nl_shell/reader.py:233–253` splices reader input before response validation. ADR-0030:141–183,255 preserves the exclusion before matching, uses the filtered views and leaves `ls` of cwd out. The existing distinction between screen-only exposure and residual content leakage is also described in `.oss-scanner/threat_model.md`, “What must hold” and “How we rate severity”. |
| Whole JSONL record | `docs/design/specs/session-log/v1.md:25–29,40–62` requires scrubbing while leaving the rules to #20, and enumerates fields that can repeat text. `docs/design/adr/0020-configuration-and-file-locations.md:20–26,48–50` requires private modes and scrubbing, and `docs/design/adr/0010-generic-training-data-local-personalization.md:16–25` limits downstream use. ADR-0030:185–227,255,259–265 screens the whole record, keeps output-derived context filtered, preserves the file modes, and retains metadata even when text is omitted. |
| Exact input/final, taint and retrieval | `docs/design/specs/session-log/v1.md:40–46,50–53,64–73` gives the exact-field, taint and versioning requirements. `docs/design/adr/0016-taint-model-v2.md:60–75` supplies clean-room and retrieval semantics. ADR-0030:194–227,260–265,305–313 distinguishes full, tainted and omitted records. #18 reconciles v2 before implementation and #79 requires a full explicitly untainted record. This preserves exact benign text and keeps covered text out even if execution happened or a proposal repeats it. |

I chose package-owned admission rather than a user setting or a name denylist because
review should control additions to model-visible environment, and shared name semantics
do not need a separate target list. System inventories still handle host variation.
Compared context-only scrubbing against the required exact-text examples. It would leave
the typed credential in `input.text` or the executed one in `final`, so it fails the
whole-record invariant. Rewriting just those fields would also conflict with their v1
meanings. The v2 omission form resolves that conflict without treating missing text as
untainted. These are boundary decisions, not diff-size judgments
(ADR-0030:28–54,185–227,260–265 and the baselines above).

## Refutation and verification

- **(a) Genuine red?** There is no runtime test or production fix to revert. The
  docs-only comparison is red on clean target main. Its ADR index ends at 0029
  (`docs/design/adr/README.md:91`), architecture leaves environment open
  (`docs/design/architecture/08-crosscutting-concepts.md:18–26`), and the session-log
  spec requires scrubbed records without defining what happens to a matching exact field
  (`docs/design/specs/session-log/v1.md:25–29,40–62`). ADR-0025 answers the screen-only
  case already, so that one is a preservation check, not a purported red. Applying the
  same Decision review to ADR-0030:229–265 gives a stated outcome for each case. Human
  sign-off must adjudicate that comparison. C4 was not run and has no test to run.
- **(b) Production path?** The docs review directly checks the artifact this patch
  changes. No runtime path ran and no stand-in was used. ADR-0030:297–313 assigns the
  production REPL, reader, writer and retrieval regressions to #11, #18 and #79.
- **(c) Fixture includes the fault?** The decision cases contain the original synthetic
  credential forms and duplicate values, not already-redacted surrogates
  (ADR-0030:239–248,260–265). They let a human refute the policy but are not runtime
  fixtures. #18 must inject originals upstream and inspect the real writer's entire
  JSONL (ADR-0030:305–313).

The patch applied cleanly to both target and folded indexes and reverse-checked against
the edited worktree. The target's docs workflow checks passed: immutability, 84 relative
links with zero broken, a 30-entry ADR index with zero problems, and all six checker
unit tests (`.github/workflows/docs-checks.yml:27–83`). The target's installed managed
pre-commit hook ran on both staged Markdown paths. The machine-local path check had no
matching files and both pinned gitleaks checks passed
(`.pre-commit-config.yaml:1–9,14–38`). The initial cold cache could not reach GitHub;
rerunning the real hook with a worktree-local copy of the preinstalled environment
verified at the pinned revision succeeded. No formatter is configured for these files
in that hook. These checks are conformance, not the policy verdict or runtime evidence.

## Publish handoff

The Proposed ADR is partial work. Use bare `Refs #20` in the commit and PR body, and
include the clickable issue link separately in the PR Summary. Verify both artifacts
with the human before Publish because the default closing trailer must not be used.
Do not close #20 after the ADR merge alone. The tracker needs the maintainer to confirm
#11's M0.3 tests. #18 owns later writer evidence. Only a maintainer accepts the ADR,
marks ready or merges (`docs/design/adr/README.md:38–47`,
`.github/workflows/require-linked-issue.yml:7–16`). No changes were pushed and no PR
was opened.
