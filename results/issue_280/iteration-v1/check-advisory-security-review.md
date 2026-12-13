# Security review (advisory): issue 280, bashwalker 0.2.0

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model "Where untrusted input enters" item 5) and typed input, both indirectly. `pyproject.toml:20-21` swaps the parser/walker that `nl_shell.gate.classify` runs on every command (`src/nl_shell/gate/parse.py:19-34`). The test-helper change (`tests/test_policy_gate.py:341-343`) and the new pin test do not reach runtime. The ADR edit is prose only.

**Verdict: no finding.** Details:

- **What I checked.** The risk with a walker bump is a looser verdict: the gate breaks "the gate assumes nothing is safe until it has proof", or a step gets "classed lower" (High). The command layer is still a stub (`src/nl_shell/gate/rules.py:26-28`, every invocation is `mutating`), so a looser verdict could only come from the shell layer: a rejected proposal that is now accepted, decision C dropping to a plain class, or session-altering dropping to mutating. I ran `classify` from the target source with `origin="proposal"` and `origin="typed"`. I used the instance venv's bashwalker 0.2.0 and compared it with 0.1.5 from the local uv cache, on the same tree-sitter 0.27.0. The probes (28 inputs × 2 origins) covered:
  - assignment roles (#66/#67): `PATH=/tmp/x`, `PATH=/tmp/x ls`, `a=b; PATH=/tmp/x`, `x=1 PATH=/tmp y`, `export`/`declare`/`readonly`/`typeset`/`local PATH=…`, `PATH+=`, `PATH[0]=`, `PROMPT_COMMAND=x`, `BASH_ENV=x bash`;
  - `coproc` (#51);
  - `[ … ]` vs `[[ … ]]`, including with `$(rm x)`, `3>&1` and `>/dev/tcp/…`;
  - `f(){ :; }`.

  No class or `rejected` flag got looser. The changes I found are stricter or only change the reason text:
  - `coproc …` gains the reason "coproc, whose command runs in a subshell the walker does not model". It was already rejected as a proposal and is `mutating` when typed.
  - `[ -f x ]` now gives an invocation for `[`. The reason changes from "no simple command to class" to "not allowlisted", and the class stays `mutating`.
  - Assignment-role inputs: the same verdicts on both versions. `PATH=/tmp/x` stays `session-altering`.

  This is a sample, not the full corpus diff the brief asks for. That diff is in build notes, which I was not given. The human should check its "looser" count at sign-off; I make no claim about it here.
- **Pin integrity (ADR-0029 invariant).** The installed 0.2.0 METADATA requires `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. These match `pyproject.toml:20-22`, so the gate runs on the walker and grammar the pin names. Pins are exact (`==`) but not hash-locked. That was already true before this patch and the diff does not change it, so it is not a finding here.
- **Rule 2 oracle (`tests/test_policy_gate.py:341-343`).** The helper now counts a `test_command` whose first child is `[` as one simple command, and does not count `[[`. This matches bash: `[` is a builtin command, and `[[` is a keyword. The oracle is stricter than before: it now expects an invocation the walker must produce, so a walker that drops the `[` invocation fails the test. `node.children[0]` cannot raise, because a `test_command` always has its opening token. The test does not weaken property (2).
- **New pin test (`tests/test_bashwalker_pin.py:7-26`).** It reads files and metadata only and runs no attacker input. If the requirement format is unexpected, the test fails loudly rather than passing.
- **Forward note, not a finding.** `[ … ]` is now an invocation that reaches `rules.classify`, `live.resolve` and `sensitive.check` (`src/nl_shell/gate/__init__.py:199-206`). Today that is harmless, because the stub makes it `mutating`. When #198 adds the allowlist, an allowlisted `[` (or `test`) will let `[ -r path ]` act as a file-existence and permission oracle. #198 should decide whether that probe counts as a sensitive-location read. It is out of scope for this diff.
- **T2 gate ("unverifiable", `gate-logs/T2-threat-model.log`).** The threat model says only "the pinned tree-sitter-bash" and names no version or walker internals. It lists `coproc` nowhere, and the walker now rejects it, which is stricter. The bump needs no threat-model update.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->
