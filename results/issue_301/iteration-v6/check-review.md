Review #301, which adds raises-only evidence from immediate Ubuntu Bash `-c` operands while retaining the unreadable-code floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines separate evidence rules for complete text and expanding text, with observable expectations for each origin, unsupported forms and shared-budget exhaustion. `docs/design/specs/policy-gate/v1.md:218`, `tests/test_gate_partial_evidence.py:654`. |
| C2 Reproduction (red pre-fix) | PASS | The stashed base reproduced the missed hard refusal in both origins and failed 441 of 755 cases with the new tests retained. `tests/test_gate_partial_evidence.py:45`, `gate-logs/C4-verify.log:37`. |
| C3 Change | PASS | The patch stays within the approved immediate Bash forms and adds evidence to the existing verdict, preserving its class floor, opacity reason and prior rejections. `targets/ubuntu-26.04/commands.toml:405`, `src/nl_shell/gate/__init__.py:251`. |
| C4 Verification (red→green) | PASS | Stashing and restoring the patch independently gave 441 failures before the fix and 755 passes after it with the pinned walker and grammar. `tests/test_gate_partial_evidence.py:45`, `gate-logs/C4-verify.log:17901`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix redirect placement for UTF-8 filenames so an unrelated non-ASCII redirect target cannot suppress established evidence from a later Bash invocation. Reproduced in both origins. `src/nl_shell/gate/parse.py:365`, `docs/design/specs/policy-gate/v1.md:246`. |
| T1 Structure | PASS | The ordinary verdict and the added evidence use the same classification entry point and work allowances, so either Bash form reaches the same fail-closed budget handling. `src/nl_shell/gate/__init__.py:240`, `src/nl_shell/gate/__init__.py:268`, `tests/test_gate_partial_evidence.py:654`. |
| T2 Shape | PASS | The Ubuntu policy, vectors, spec, architecture and threat model cover the new decision surface. The threat-model touch check was independently confirmed across all six affected policy and spec paths. `targets/ubuntu-26.04/commands.toml:416`, `docs/design/architecture/08-crosscutting-concepts.md:82`, `gate-logs/T2-threat-model.log:10`. |
| T3 Runtime | PASS | The frozen whole suite passed 6,605 tests with two skips. Locally, 5,310 focused tests passed and the whole-suite rerun had 52 socket-permission failures, all in the existing reader and teacher tests. `gate-logs/T3-suite.log:113`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:249`. |
| T4 Contribution | N/A | The contribution audit is deferred until the commit message and PR description are drafted at publish. The independent documentation immutability, link, ADR index and checker tests passed. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`. |
| T5 Judgment | PASS | The two-origin assertions distinguish a hard refusal from a proposal-only rejection and check that an expanding operand contributes only completed option effects. `tests/test_gate_partial_evidence.py:37`, `tests/test_gate_partial_evidence.py:413`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the two documented Bash forms and their fallback boundaries cover the intended Ubuntu confirmation behavior. Unsupported forms keep the original opaque floor and may still be confirmed. `docs/design/specs/policy-gate/v1.md:218`, `.oss-scanner/threat_model.md:252`. |

### C5 finding

`_without_redirects` interprets every walker offset against the current string. Masking an earlier redirect replaces each Unicode character with one ASCII space, changing the byte positions of later redirects. Convert offsets against the original UTF-8 text and apply the masks at the resulting character positions. `src/nl_shell/gate/parse.py:362`.

I compared the inert input `: >'cafe'; x=1; bash -c 'printf %s $x' >/dev/null` with the same input using `café`. Bash syntax checking and the pinned walk accepted both. The placement helper proved the later invocation only with `cafe`. Through the public classifier, both typed and proposal origins walked the inner text with `cafe` and skipped it with `café`, retaining the opaque reason in both cases. Add a regression alongside the tests for interference from neighboring commands. `src/nl_shell/gate/parse.py:402`, `tests/test_gate_partial_evidence.py:711`.

### Prior art

I checked merged history for all nine affected paths, including the architecture and the new test path. The earlier merged work supplies the target policy, walker pin, and Bash assessment and budget rules. The only closed unmerged PR returned by the repository query had no overlapping paths. [#282](https://github.com/getwyrd/nl-shell/pull/282) · [#290](https://github.com/getwyrd/nl-shell/pull/290) · [#293](https://github.com/getwyrd/nl-shell/pull/293) · [#294](https://github.com/getwyrd/nl-shell/pull/294) · [#227](https://github.com/getwyrd/nl-shell/pull/227)

<!-- pdca:leaf-complete -->
