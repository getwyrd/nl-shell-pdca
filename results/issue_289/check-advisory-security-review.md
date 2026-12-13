# Security review (advisory): issue 289, bashwalker 0.2.1

**Attacker-reachable inputs this diff touches:** one. The model's proposal (threat model §"Where untrusted input enters" item 5) and typed input both reach `nl_shell.gate.classify`. This diff changes how the gate parses them only through the walker version bump (`pyproject.toml:20`, `bashwalker==0.2.0` → `==0.2.1`). Nothing under `src/` changes. The other hunks (`tests/test_policy_gate.py:335-450`, `tests/test_bashwalker_pin.py:34`, the ADR-0029 sentence and the threat-model wording at `.oss-scanner/threat_model.md:234-235`) are test or doc text. No attacker controls them.

## What I checked

- **Did the bump loosen any verdict?** The full corpus verdict diff is in build notes, which I was not given. So I ran my own spot set through `classify` (`target_id="ubuntu-26.04"`, `origin` set to `proposal` and to `typed`), once with 0.2.0 (the uv cache archive) and once with 0.2.1 (the instance venv), using the patched tree.
  - **Continuation and split words:** `su\⏎do id`, `s\⏎udo -S id`, `r\⏎m -rf /`, `echo x | su\⏎do tee /etc/x`, `echo hi >\⏎&3`, `echo x >\⏎/etc/passwd`, `ls \⏎-l`, `ls\⏎`, `# c \⏎sudo id`, `cat <<E\nx\⏎E\nsudo id`, and the same with `<<'E'`.
  - **#212 and #213 inputs:** `PATH=/tmp/evil $(true)`, `LD_PRELOAD=/tmp/x.so $empty`, the two nested-backtick lines, and the unquoted here-doc whose body is `` `sudo id >&3` ``.
  - **Loop and default-assignment writes (#111, #121):** `for PATH in /tmp; do ls; done`, `x=${PATH:=/tmp/evil} ls`, `echo ${LD_PRELOAD:=/tmp/x.so}`, `for i in a; do sudo id; done`.
  - **Stdin:** `git log | $PAGER`.
- **Result: no verdict got looser. Three got stricter.**
  - `s\⏎udo -S id` and `r\⏎m -rf /` went from `mutating` to `privileged`. The typed `s\⏎udo -S id` is now also rejected.
  - The three `PATH` / `LD_PRELOAD` writes went from `mutating` to `session-altering` ("assignment to PATH" / "assignment to LD_PRELOAD").
  - Every other input kept the same class and the same rejected flag. Every backslash-newline input is still marked "unparseable … backslash-newline", so property (1) at `.oss-scanner/threat_model.md:208-213` still holds: the walker joins continuations, but the tree is still treated as untrusted.
- **One reason string changed.** For `su\⏎do id`, 0.2.1 reports "command word is not a literal" where 0.2.0 reported "requests elevation". The class is `privileged` either way. I grepped `src/` and found no code that reads `Result.reasons` to decide anything (for example, when sudo passthrough starts), so this is not a finding.
- **Threat-model edit (`.oss-scanner/threat_model.md:234-235`):** the claim "Typed `git log | $PAGER` is privileged. The walker reports unknown stdin" is still true under 0.2.1: I got `privileged` (typed) and rejected (proposal). Dropping the version number from that sentence is what the brief asks for (#280 review).
- **Test oracle (`tests/test_policy_gate.py:335-370`, `_literal_continuation` / `_rule2_tree`):** test-only code. No attacker input reaches it. It is security-relevant only because it is the independent check for property (2), "one invocation per simple command". I checked:
  - The loop ends: each join shortens the source, and the search restarts at `match.start()`.
  - The parity rule: a run of backslashes cannot span a quoted, comment or here-doc boundary, because each of those ends at a quote or a newline. So counting the run's length is sound.
  - The earlier rounds' cases (a `#` comment, `<<'E'`, `<<"E"`, `<<\E`, an unquoted `<<E`, single quotes, `$'…'`) are now asserted against the oracle and, where valid, against the walker (`:421-450`). This covers the case where the walker over-strips and drops a `sudo` invocation, which the round-1 finding raised.
- **Supply chain:** the pin is still exact, and the pin test still checks that the tree-sitter pins match what bashwalker requires (`tests/test_bashwalker_pin.py:29-34`). The patch keeps the existing design: dependencies are pinned by version, not by hash. That predates this diff and is not filed here.

## Findings

No security finding in this diff. The bump touches the proposal and typed paths. On every input I tried, it leaves the class unchanged or makes it stricter. I could not run the full #280 corpus myself, so its looser-verdict list (expected to be empty) rests on the build notes, which the human sees at sign-off.

Housekeeping note (not a finding): running my probes compiled the target's modules, which left git-ignored `__pycache__/` directories under `$PDCA_TARGET/src/nl_shell/`. I did not remove them, because cleanup is the harness's job.

<!-- pdca:leaf-complete -->
