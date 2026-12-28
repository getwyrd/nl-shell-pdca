# Adversarial review: issue 305, iteration 10

**Result: I could not refute the fix.** One gap that already exists on the base needs a human scope decision. It does not make any verdict worse than on the base.

## Finding

- NEEDS-HUMAN [human] — `target/src/nl_shell/gate/__init__.py:254-256`: a common root check in a **here-string** script still hides the elevation and the feed. `L <<< '[ "$(id -u)" = 0 ] || sudo ls'` and `L <<< '[[ $(id -u) != 0 ]] && sudo ls'` give `destructive`, `rejected=False` for typed input. They show neither `requests elevation` nor `forbidden stdin feed`.
  - **Contrast:** the same script in a `<<'EOF'` here-document is correctly `privileged`, rejected, with `FEED`. `L <<< '[ x ] || sudo ls'` is refused too. Bash runs the same script either way.
  - **Cause:** the walker marks the *outer* quoted word as untrusted ("quoted text holding a subscript with a substitution bash may evaluate"). `launch` then stays `None` and the script is never read. `L <<< 'PS4=x; sudo ls'` takes the same path.
  - **Why this is not `[impl]`:** the verdict is identical on the base, and the brief puts "reading any text the gate does not read today" out of scope.
  - **Decision:** accept it as residual and open a follow-up issue, or not. The residual list (`target/.oss-scanner/threat_model.md:317-320`) covers it only in general terms. Its example, `[ x =; sudo ls`, looks like malformed input and does not suggest that an everyday `id -u` guard has this effect.

## Attempts that did not refute it

- **Red→green evidence** (`target/tests/test_gate_bash_stdin.py:289`): reproduced. The test file gives 989 passed on the target and 578 failed, 411 passed on the base source, the same as `gate-logs/C4-verify.log`. The tests call the public `classify`. `assert_refused` compares the exact reason set, so a lost or an extra reason would fail.
- **Only raises** (`target/src/nl_shell/gate/rules.py:802`): I classified about 6,000 random commands on base and target, for both origins, then repeated the script cases as here-documents. No class dropped, no reason or rejection was lost, and the only new reason was `FEED`. No root input without a feed changed, apart from the intended `bash -c TEXT <<< y` form. In separate hand-made long inputs, reasons were lost only when the command allowance ran out, which `policy-gate/v1.md` documents.
- **Iteration 10, long range numbers** (`target/src/nl_shell/gate/braces.py:165`): the four required inputs are refused with `FEED`, and so are a negative and a 20-digit step. The `{a,b} -name sudo` group of "do not overreach" cases keeps its base verdict.
- **Iteration 10, real-bash comparison** (`target/tests/test_gate_bash_stdin.py:1089`): it covers 17, 18, 19, 40 and 5,000 leading zeros with every sign. It also asserts how many words the gate follows, so refusing everything would not pass.
- **Iteration 10, docs** (`target/.oss-scanner/threat_model.md:337`): the sentence "A brace list cannot hide…" is gone, and the `run{-10..10}` gap is named there and at `target/docs/design/specs/policy-gate/v1.md:371`.
- **Rule 1, own redirects** (`target/src/nl_shell/gate/parse.py:182`): tried `00<&3`, `<&03`, `<$'/dev/stdin'`, `</dev/null/../stdin`, `<>/dev/stdin`, `{x}</dev/null` and globbed targets. None removes the refusal wrongly.
- **Rules 2 to 4, trusted names** (`target/src/nl_shell/gate/rules.py:843`): tried replacing `which` and `xargs` through `BASH_CMDS`, `printf -v`, `read`, `declare -n`, `set -k`, `enable -n` and `env PATH=`. Where the gate reads the script, all are refused. Real bash does honour the `BASH_CMDS` replacement.
- **Stalls** (`target/src/nl_shell/gate/rules.py:820`): nested braces, chained wrappers, repeated `$z-exec` and 1,000-command scripts, each up to about 8 KB. None took more than 0.5 s for typed input.

## Limits of this review

- I wanted to run random scripts in real bash with a harmless stand-in for `sudo`, to find feeds that the gate misses. The session's permission check blocked that run, and I did not work around it. So the search for *missed* feeds rests on hand-picked cases, not on a broad comparison with bash.
- I did not re-run the full suite (T3). I read its log: 7,789 passed, 2 skipped.
- The brief asks for a completed security review before sign-off. This report does not replace it.

<!-- pdca:leaf-complete -->
