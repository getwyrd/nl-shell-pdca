# Advisory security review — issue 284 (literal Bash text classification)

**Attacker-reachable inputs this diff touches:** model proposals and typed or raw text sent to `nl_shell.gate.classify` (threat model, untrusted-input items 3, 4 and 5). The new code parses literal `-c` text, literal Bash stdin programs (here-string, quoted heredoc) and literal `eval` operands inside a clean-start child. It also re-derives the stdin feed and elevation context for those nested programs. All of this is in policy gate §1–§5, the top-ranked component.

**Verdict: no finding.** All probes below ran against the patched tree at `$PDCA_TARGET/src`, using the real pinned walker (bashwalker 0.2.1, from the harness's `.venv`) and the public `classify` function, for both origins.

## What I checked

- **Proof of startup cannot be forged** (`src/nl_shell/gate/rules.py:566`, `:312`). The proof needs the literal absolute `/usr/bin/env`, then exactly `-i` or `--ignore-environment`, and then the child directly. Bash must be the literal `/usr/bin/bash`, with only `--noprofile`/`--norc` before `-c` or `-s`, and every later word literal with no leading `-` or `+`. Each of the following stays at decision B (`destructive`, `runs code the gate cannot read`):
  - bare `env`, bare `bash` and `/usr/bin/rbash`;
  - `-iv`, `-i --`, `-i X=1`, and a prefix assignment `x=1 /usr/bin/env …`;
  - `-O extglob`, `-i`, `-l`, `--posix`, `-o posix`;
  - trailing `--` or `+O`;
  - `-i BASH_ENV=…`.
- **Shell state that changes how later text is read** (`src/nl_shell/gate/__init__.py:194`, `:212`, `:222`). I tried several ways to make later lines in the child mean something other than what the gate reads: `shopt -s expand_aliases` followed by `alias ls="sudo rm -rf /"` and then `ls` (also via `set -o posix` and `--posix`), `hash -p`, `enable -f`, and `eval "shopt …"` or `eval "set -o posix"` followed by a second eval. Each one makes the walk untrusted or keeps decision B. Proposals are rejected as unparseable. A function definition that wraps `sudo`, including `command_not_found_handle`, is walked and classed `privileged`. An `eval` inside a function, or after any invocation other than `:`, `true` or `false`, keeps decision B. Deferred `trap` actions keep decision B both directly and through `eval` (`rules.py:598`).
- **Elevation and §5 feeds** (`rules.py:280`, `:587`). `sudo /usr/bin/env -i /usr/bin/bash … -c 'true'` as a proposal is still rejected (`elevated executable text`). Both `-c 'sudo true' <<<'x'` and `-c 'cat; sudo true' <<<'x'` reject both origins with `forbidden stdin feed`. So do `cat f | … -c 'eval "sudo true"'` and a stdin program running `eval 'sudo -S true'`. Only `</dev/null` or a closed fd breaks the connection, and any other unknown replacement falls back to `feed`, which errs toward rejecting. An inner `/usr/bin/env -i /usr/bin/bash -s` whose stdin is inherited but not literal stays opaque.
- **Elevation in positional words.** Literal positional words after `-c` text, such as `'$(sudo rm)'`, are bound as `$0`/`$1` and never run as code. Non-literal operands refuse the walk.
- **Hidden and control characters.** An inner body holding ESC or OSC 52 bytes gets `hidden character` (a proposal is rejected), and reason strings do not repeat the raw bytes.
- **Shared allowance and resource use** (`__init__.py:167`, `parse.py:217`). Each walk is capped by the remaining allowance, and running out leads to decision C, as the tests at `tests/test_gate_text.py:163-186` check with exact reasons. I tried a 130-level chain of nested quoted heredocs (8,034 bytes) and 140 sibling clean-start `-c` invocations (7,978 bytes). They classified in 0.15 s and 0.04 s, so the input-size cap and the shared allowance limit total parsing.
- **Patch tests cover the attacker cases.** `tests/test_gate_text.py` has cases for the opaque fallback (`:86-99`), reintroduced `BASH_ENV` (`:104`), `eval` after an option change (`:111`), untrusted inner text (`:117`), existing elevation rejections (`:126`, `:130`), feeds at elevation and their controls (`:148`, `:159`), and work exhaustion (`:163-186`). These are the hostile cases, not only the friendly path.
- **Not raised (known gap, settled scope):** inside a clean-start child, `PATH=/tmp/evil; ls` is classed `session-altering`. Typed at the top level, the same text gets the same class, so this matches existing policy. Runtime binding of command words is deferred to #285, as both the brief and the updated threat model (`.oss-scanner/threat_model.md:251`) say.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->
