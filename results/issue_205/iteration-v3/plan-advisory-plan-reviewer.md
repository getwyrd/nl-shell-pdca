Bash was unavailable in this run (every command failed with `apply-seccomp: ... Permission denied`); this review was done with Read, Grep and Glob only.

# Plan review — issue 205 / gate-read-command-text

- NEEDS-HUMAN — **The brief treats the security bypass as a precision fix.** The maintainer's triage gives the defect as a bypass: "`sev:major`: without reading text, `bash -c 'sudo -i'` and run-time command words (`sh -c '$0 -i' sudo`) are not rejected, so a safety check can be bypassed" (notes.json, eduralph comment). The brief's Motivation is only that the fallback "cannot distinguish known harmless literal text from text that should inherit a stronger static verdict". Its Impact line makes "readable text versus the unknown-text floor" the "approved discriminator". Its Repro (brief:16) uses the benign `bash -c 'true'` instead of the thread's repro `bash -c "sudo -i"` / `sh -c "$0 -i" sudo` (expected: non-rejected). The thread expects the benign/floor case to possibly stay green on revert: "every group goes red except the decision-B-floor cases and the floor function, which may pass". So the brief's repro is the case least able to show red. Use the thread's rejection cases as the repro and the red anchor.

- NEEDS-HUMAN — **The success criterion cannot be checked as written, and the thread's regression set is gone.** Brief:6 says "readable nested text preserves each applicable direct verdict … unreadable effects keep Decision B". It names no cases, classes or reasons. The thread gives a concrete list per group:
  - rejected: `bash -c 'export SUDO_PROMPT=x'`, `env -S '\_sudo -i'`, `bash -c "sudo -i $x"` (B′), `unshare <<<'sudo -i'`, `find /usr/bin -name sudo -exec {} -i \;`
  - decision B only: `bash -c "sud${x}o -i"`
  - at least `destructive`: `declare -i x='a[$(rm -rf ~)]'`

  The brief says to use "synthetic nested verdict fixtures" and "inert fixture policy", and that "No … functional bypass fixture is needed" (brief:7, :32). A reviewer cannot tell whether the B′, env-split, arithmetic, Class 4 and opened-shell cases are covered. "Each applicable" leaves Do to pick the set. Classifying the string `bash -c 'sudo -i'` runs nothing, so "privileged command" (brief:7) is no reason to drop these cases. Restore the thread's named regression list as the minimum.

- NEEDS-HUMAN — **The invariant cites a guarantee no gate checks.** Brief:8 cites `.oss-scanner/threat_model.md:123–135`. On main those lines say "Wrappers, aliases, functions and session hooks don't hide a privileged step" (:129–130) and "The gate rejects `sudo -S`, `-p`, `-A`, overrides of `SUDO_PROMPT` and `SUDO_ASKPASS`" (:134–135). No criterion line asserts `rejected=True` for a wrapped sudo or SUDO_PROMPT form. The brief also lets Do revise the threat-model text ("truthful spec/threat-model coverage", brief:13). That claim could change with nothing testing it.

- NEEDS-HUMAN — **The budget design depends on a library version main doesn't use, and leaves a second change open.** Main pins `bashwalker==0.1.5` (`pyproject.toml:20`). `parse.shell_layer(source)` takes no budget (`src/nl_shell/gate/parse.py:212–229`), and nothing in `src/` mentions `max_work`/`MAX_WORK` (the only hit is the docstring at `__init__.py:18`). The brief's claim that "Bashwalker 0.2.0 exposes a per-call `Limits.max_work` but does not return the number of visits" (brief:33) cannot be checked against the target. The 0.2.0 pin comes only through #280. #280 is named in the Ordering note but not in `Depends on`, and dependency-state.json tracks only #204. The brief also says that if exact charging is needed, "a supported accounting seam is needed before implementing that variant". That is an unscoped upstream/library change with no owner. Either declare #280 (and the conditional seam) as a dependency, or commit to the reservation design and drop the conditional.

- NEEDS-HUMAN — **The scope holds several fixes and leaves files unbounded.** brief:13 bundles:
  - recursive full-pipeline classification
  - B′ hole parsing
  - an `env -S` split-string parser
  - an arithmetic/subscript scanner
  - Class-4 run-time command positions (`find -exec`, `xargs`, `$0`/`$@`)
  - opened-shell stdin
  - `fc`
  - a shared work budget
  - spec and threat-model rewrites

  The thread limited the files: "`parse.py` **only** the `shell_layer(budget=)` seam … any other walker change unless a case exposes a walker bug (say so in build notes)". It also said to raise expectations in `tests/test_policy_gate.py`/`test_gate_commands.py` but "never lower". The brief drops the file list and the raise-only rule for existing tests: it says only "Explain any expected changes to existing gate assertions" (brief:42). It also drops the out-of-scope walker-gap list (`(( SUDO_ASKPASS=1 ))`, `for SUDO_PROMPT in x`, `x=sudo; $x -i` → follow-up). Restore the raise-only rule for existing assertions and the explicit walker-gap exclusions. Consider splitting the budget and env-split/arithmetic grammars from the recursion core.

- NEEDS-HUMAN — **The repro and criterion rest on #204, which is not yet built.** dependency-state.json shows #204 `PLANNED`, not merged. On main, the policy-gate spec has no decision B at all: grep for `Decision B|cannot read|4.1` in `docs/design/specs/policy-gate/v1.md` matches only line 2. `rules.classify` is still the "not allowlisted" stub (`__init__.py:12–13`). So the "#204 unreadable-effect floor", the "real #204 command/effect entry point" (brief:19) and the B/B′ wording are not in the target source. The Depends-on is declared correctly, but no citation the brief asks for can be grounded until #204 lands. The bundle should not move past Plan until #204 (and #280) are merged.

- NEEDS-HUMAN — **A tracker requirement is departed from without being flagged.** The issue says the nine-deep case "classifies in under one second". The thread marks dropping this as a "Departure from the tracker, for the human to accept at sign-off". The brief only half-mentions this in Open questions (brief:46). The thread also fixes the floor for that case: "never below `mutating`". The brief says only "the expected floor". Put the concrete floor class in the criterion.

- NEEDS-HUMAN — (minor) The repo target `getwyrd/nl-shell @ main` (brief:9) matches the issue URL. The issue body still says `eduralph/nl-shell @ main`, so confirm the fork/upstream choice at sign-off.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
