# Adversarial review — issue #291 (literal Bash `-c` under the clean Ubuntu 26.04 launcher)

I re-ran the evidence instead of trusting it. I used the harness venv (`bashwalker 0.2.1`) against `$PDCA_TARGET` with the patch applied. I also extracted a copy of the `a9af7af6` base and mutation-tested the patch's guards in a scratch copy.

## Evidence (C4 / T3): holds

- `tests/test_gate_bash_command_string.py`: 42/42 pass on the patched tree. `gate-logs/C4-verify.log` shows 17 red on the base, all from the new file, through the public `nl_shell.gate.classify` (`tests/test_gate_bash_command_string.py:19-20`). No re-implementation and no mocked-away defect: the only monkeypatch (`:146-158`) wraps the real `parse.walk` and passes through to it. Two kinds of test pass on the base. `test_unproven_context_stays_opaque` (`:86-108`) and `test_elevated_opaque_payload_rejects_proposal` (`:122-125`) guard behaviour that should be retained, which is what the brief asks for. I could not show that any red→green test passes for the wrong reason.

## Refutation attempts that landed

- NEEDS-HUMAN [impl] — **The launcher's context guards are mostly unpinned by tests. Removing them leaves all 838 tests in `test_gate_bash_command_string.py`, `test_policy_gate.py` and `test_gate_commands.py` green.** I removed each guard in turn from a scratch copy:
  - `src/nl_shell/gate/rules.py:702` `and stdin == "terminal"` survives removal. With it gone, `printf / | /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'xargs rm -rf'` stops reporting `runs code the gate cannot read` and is assessed as if stdin were the terminal. The brief limits this to "ordinary stdin", and nothing tests a pipe into the launcher. The only stdin case is `-c 'true' <<< 'true'` (`tests/…:94`), and the redirect guard catches that one too.
  - `rules.py:704` `and not invocation.redirects` survives removal. `<launcher> -c 'true' 2>/dev/null` silently flips from `destructive`/OPAQUE to `mutating`.
  - `rules.py:569` `or not words[-1].literal` survives removal. `<launcher> -c $'true'` flips from OPAQUE to `mutating`, so the ANSI-C operand is assessed as decoded text.
  - `src/nl_shell/gate/__init__.py:214` (the outer `untrusted`/`functions` guard) and `rules.py:505-506` / `:705` (`not elevated`, `not unknown`, `not invocation.in_function`) also survive. With these inputs (`sudo <launcher>`, `f(){ <launcher> …; }; f`, `alias x=y⏎<launcher>`), other code paths keep the verdict OPAQUE, so these guards look redundant today. Either pin them or document them as defence in depth.

  Only `rules.py:413` (nested stored-code floor) and `rules.py:703` (assignments) turn a test red when removed. **Fix:** add `echo x | <launcher> -c 'cat'`, `<launcher> -c 'true' 2>/dev/null` and `<launcher> -c $'true'` to `test_unproven_context_stays_opaque` (`tests/test_gate_bash_command_string.py:86-108`). This is the same kind of gap as the iteration-1 `PATH=.` finding.

## Attempted to refute; could not

- **Execution-context drift between the nested fresh Bash and direct assessment.** On this Ubuntu 26.04.1 host (bash 5.3.9), `env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c` gives `PATH=/usr/local/sbin:…:/bin` with no `.`, `HOME` empty, `expand_aliases` off and posix off. `rm -rf "$HOME/"` is `destructive` both directly and nested. Nested `eval`/`source` gets the OPAQUE floor from `rules.py:413`. `exec rm -rf /`, `f(){ rm -rf /; }; f` and `$0` keep their direct verdicts or something higher.
- **Wrappers smuggling the launcher.** `nice`, `time`, `xargs`, `find -exec`, `sudo`, `&`, `while … done < file`, pipes, `PATH=.` inside `env -i`, `env -i -i …` and a second `-c` all stay `destructive`/OPAQUE, because `launcher=` is only passed at the top-level `command()` call (`rules.py:698-708`).
- **Syntax-error carve-out (`__init__.py:195`).** `-c $'rm -rf /tmp/x\nif'` gives the same verdict as the direct input (`destructive`, with the proposal rejected), so the early-executing prefix is not hidden.
- **Budget threading.** `parse.py:222-226` charges `walked.work` only after a successful walk, and passes the remaining allowance into `Limits(max_work=…)`, which is equivalent to the `dataclasses.replace` that bashwalker's docstring recommends. Exhaustion surfaces as `ParseRefused` → `GateFailure` → decision C. `CommandBudget` is created once per `_classify` (`__init__.py:159`), so a fresh call is clean. The test at `tests/…:141-162` checks the per-walk start allowance through the real `parse.walk`.
- **Label/rejection survival.** The model label is applied once, after the nested assessment (`__init__.py:161-163`). Nested rejections write into the shared `_Tally`, so they cannot be lost.

## Observations (not this diff)

- `coproc bash -c 'rm -rf /'` is `mutating` with no OPAQUE reason on **both** the base and the patched tree (the walker does not surface the coprocess's invocation). This is pre-existing and out of scope. The patch does not make it worse, and the nested path floors it (`__init__.py:195`).
- Nested session builtins are reported as they are for direct input (e.g. `export SUDO_PROMPT=x` → `session-altering`), even though a child Bash cannot change the user's session. The brief requires parity with the direct verdict, so I am not filing this.

<!-- pdca:leaf-complete -->
