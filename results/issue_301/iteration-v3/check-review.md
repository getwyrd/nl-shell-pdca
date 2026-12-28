Review #301 adds decision B′ to Ubuntu’s immediate Bash `-c` classification so proven command facts survive alongside the unreadable-code floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both Bash forms have an observable contract for class, refusal, and opaque reason in both origins. The spec also defines the boundaries for nested code, split strings, feeds, and work exhaustion. `docs/design/specs/policy-gate/v1.md:218` |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the bundle tests retained, 128 of 337 tests failed on assertions. The pinned complete-text refusal and expanding-text elevation cases both reproduced the old destructive verdict. `tests/test_gate_partial_evidence.py:45`, `tests/test_gate_partial_evidence.py:195`, `gate-logs/C4-verify.log:4018` |
| C3 Change | PASS | The shipped cases gain the intended facts while preserving the previous opaque reason and independent rejections. Policy opt-in is scoped to the Ubuntu Bash row. `targets/ubuntu-26.04/commands.toml:416`, `tests/test_gate_partial_evidence.py:345` |
| C4 Verification (red→green) | PASS | Restoring the patch took the same 337 tests from 128 assertion failures to zero. The separate pin test passed, and the exhaustion test exercised the real bashwalker 0.2.1 work counter with tree-sitter-bash 0.25.1. `tests/test_bashwalker_pin.py:10`, `tests/test_gate_partial_evidence.py:369`, `gate-logs/C4-verify.log:4019` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require the argument proof to belong to the same invocation. I reproduced an out-of-scope invocation borrowing proof from its neighbor and exhausting a budget sufficient for the one eligible text, falsely rejecting both origins. `src/nl_shell/gate/parse.py:366`, `src/nl_shell/gate/parse.py:374`, `src/nl_shell/gate/rules.py:720` |
| T1 Structure | PASS | The target policy validates the opt-in, the parser supplies evidence, and the existing command assessment owns the accumulated verdict and budget. This keeps the two forms within the existing classification path. `src/nl_shell/gate/rules.py:202`, `src/nl_shell/gate/__init__.py:240`, `src/nl_shell/gate/__init__.py:258` |
| T2 Shape | PASS | The patch updates the threat model, policy spec, and architecture for the same change in what opaque Bash text may contribute. I confirmed the affected paths and threat-model edit independently. `.oss-scanner/threat_model.md:244`, `docs/design/architecture/08-crosscutting-concepts.md:82`, `gate-logs/T2-threat-model.log:10` |
| T3 Runtime | PASS | The local gate, policy, and pin tests returned 4,882 passes and one skip. This sandbox denies socket creation, so the whole-suite evidence comes from the captured run with 6,187 passes and two skips. `tests/test_teacher_endpoint.py:194`, `gate-logs/T3-suite.log:107` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. Independently rerun host docs checks passed all six checker tests, immutability, 94 relative links, and the index of 30 ADRs. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18` |
| T5 Judgment | PASS | The brief records the prior-art search by affected paths. I corroborated the relevant merged work by changed filename and found no overlap with the closed, unmerged PR returned by GitHub. `brief.md:19`, `targets/ubuntu-26.04/gate-vectors.toml:314` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the two Bash forms cover the Ubuntu workflows this issue is meant to protect, given that other unresolved shell forms can still reach confirmation with only the opaque floor. `docs/design/specs/policy-gate/v1.md:218`, `docs/design/specs/policy-gate/v1.md:260` |

### C5 reproduction

I passed this inert input to the public classifier without executing its command text.

```bash
x=1; bash -c \  'printf %s $x'; bash -c 'printf %s $x'
```

A Bash argument-printing control confirmed three arguments after the first command name, including a single space as the actual `-c` operand. Only the second invocation is eligible. The checker returned `[True, True]`. With the walker allowance set to the measured outer walk (14), proof walk (15), and one eligible inner walk (7), the gate attempted a second inner walk with zero allowance. Both origins returned `privileged` and rejected with `could not class` and `work budget exceeded`. The eligible invocation alone stayed `destructive` and unrejected under an allowance sized for its own walks. The existing hidden-argument test covers lookalike text in a comment or a quoted operand. A regression should cover the same published words in a genuine neighboring invocation and assert that only the eligible text spends the inner walk allowance. `src/nl_shell/gate/parse.py:359`, `tests/test_gate_partial_evidence.py:308`

### Prior-art evidence

I compared patch paths with the changed-file lists for the target policy, Bash text, shared work accounting, and architecture changes. I also checked the folded-base commit for the overlapping split-string work. The new bundle test is absent from the base. The closed, unmerged search returned #227, whose sole changed path is outside this patch. [#282](https://github.com/getwyrd/nl-shell/pull/282) · [#290](https://github.com/getwyrd/nl-shell/pull/290) · [#293](https://github.com/getwyrd/nl-shell/pull/293) · [#294](https://github.com/getwyrd/nl-shell/pull/294) · [#307](https://github.com/getwyrd/nl-shell/pull/307) · [Folded base](https://github.com/getwyrd/nl-shell/commit/dc9355e4d1af5f094db5870bdd3dc96001e26fb3) · [#227](https://github.com/getwyrd/nl-shell/pull/227)

<!-- pdca:leaf-complete -->
