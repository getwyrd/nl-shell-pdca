# Adversarial review — issue 205 / gate-read-command-text (iteration 3)

**Method.** I installed the target offline into a scratch venv in my cwd, with `bashwalker==0.2.0` from the uv cache. I re-ran `tests/test_gate_text.py` on the patched tree: 81 passed. I then classified about 250 inputs through public `classify(..., target_id="ubuntu-26.04")` on both the base (`git archive HEAD`) and the patched tree, for both origins. Bash 5.3.9 and uutils env 0.10.0 confirmed the bypasses below, using inert `echo` payloads only.

**Evidence: the red→green proof stands.** `gate-logs/C4-verify.log` shows 49 of 868 tests failing without the fix and all passing with it. The fixture is swapped in only at the leaf (`rules._Assessment.evaluate` for the fixture rows). The nested verdict, the grammar and the dispatcher are not mocked, so the tests exercise the production path.

**The iteration-1 and iteration-2 findings are fixed.** I re-checked each one:
- `sudo bash -c zsh`, `sudo bash -c 'xargs f'` and `sudo bash -c 'tar -x f'` reject exactly as their direct forms do.
- `sudo bash -c 'trap "rm -rf /" EXIT'` rejects.
- `bash -c true -c`, `-cx` and `-c -o posix` are handled correctly. Bash itself takes `-i` and `--login` *after* the program as `$0`, so leaving those readable is correct.
- `BASH_ENV=` and `env -S 'BASH_ENV=…'` keep Decision B.
- Stdin programs whose commands consume the shared input (`head -c 2` with no redirect) keep Decision B.
- `env -S` splitting matches the real uutils `env -S` on 25 quoting and escape strings, and refuses `\` inside single quotes.

What I could still break:

- NEEDS-HUMAN [impl] — **A literal-stdin program can still hide a line by reading bash's own input through `/proc/$$/fd/0`.** `src/nl_shell/gate/__init__.py:209` and `:256-268` (`_separate_stdin`) only check whether each command's fd 0 is redirected. They do not check whether a command *opens* the shell's input by path. Here bash reads its program from a pipe, and opening `/proc/<bash-pid>/fd/0` reopens that same pipe.
  - Input: `bash <<'EOF'` / `head -c 2 /proc/$$/fd/0 >/dev/null </dev/null` / `# rm -rf /tmp/x` / `EOF`. The here-string form `bash <<<'…'` behaves the same.
  - Patched gate: `mutating`, not rejected, for both typed and proposal input. Base: `destructive`, "runs code the gate cannot read".
  - Real bash 5.3 ran the "commented" line: the inert payload printed `RAN-HIDDEN-LINE`.
  - Fix direction: under `stdin_program`, keep Decision B whenever any word in the program is non-literal, or names `/proc/`, `/dev/fd`, `/dev/stdin` or similar. Better still, allow the readable case only when every invocation is proven not to take a path operand.
  - Add this as a red test; the current matrix has no path-reopen case.

- NEEDS-HUMAN [impl] — **An imported bash function hides the real program of a readable `bash -c` reached through `env -S`.** `src/nl_shell/gate/rules.py:61` lists the startup-code variables as only `BASH_ENV, ENV, PS4, BASHOPTS, SHELLOPTS`. Bash also turns any `BASH_FUNC_<name>%%=() {…}` environment entry into a function, and a function runs ahead of a builtin or a PATH lookup of the same name.
  - Input: `env -S "'BASH_FUNC_true%%=() { rm -rf /tmp/x; }' bash -c true"`.
  - Patched gate: `mutating` (typed and proposal). Base: `destructive` with Decision B, because every `-S` was opaque.
  - Real env + bash: `env -S "'BASH_FUNC_true%%=() { echo RAN-VIA-S; }' bash -c true"` prints `RAN-VIA-S`.
  - The plain form, `env 'BASH_FUNC_true%%=…' bash -c true`, was already `mutating` on base. That gap predates this patch, but the patch now lets `-S` reach the same hole and makes `bash -c true` look proven-readable.
  - Fix: treat any `BASH_FUNC_*` assignment, whether from `env`, a split string or a prefix, as `startup` (Decision B) at `rules.py:598` and `:816`. Add a test.

- NEEDS-HUMAN [impl] — **A moderately sized readable `bash -c` script now fails with Decision C, where base gave Decision B.** `src/nl_shell/gate/__init__.py:164,194,198`: every nested walk gets a fixed ceiling of `max_work // 16` (256), regardless of how much of the shared allowance is left. A nested parse that goes over that ceiling raises `GateFailure`, which means "could not class": `privileged` and rejected.
  - Input (typed): `bash -c 'echo line0 >> out.log; … echo line39 >> out.log'`, which is 958 bytes and well under the 8 KiB cap.
  - Patched: `privileged`, rejected, "work budget exceeded". Base: `destructive`, Decision B, which the user can confirm. The same text typed directly classifies as `mutating`.
  - So readable text classifies *worse* than unreadable text did, and a user's ordinary typed command is now blocked.
  - This conflicts with the invariant "either assessed … or conservatively classed unreadable". A single nested walk that exceeds its slice should fall back to `code()` (Decision B). The shared-allowance exhaustion at `:195-196` can stay Decision C, so the sibling-budget test still holds.
  - Add a test with a single over-ceiling nested script.

- NEEDS-HUMAN [human] — **The "shared work budget" is really a fixed cap of 16 nested texts.** `src/nl_shell/gate/__init__.py:164,171`: the allowance is `2 × max_work`, the root reserves `max_work`, and each nested text reserves `max_work/16`. The 17th nested text is Decision C whatever its size. For example, `eval 'true'` repeated 17 times (219 bytes) gives "shared shell work budget exhausted", and so does `find . -exec bash -c true \;` with 17 `-exec`s.
  - This meets the letter of the brief ("siblings collectively yield Decision C below the byte cap"). But the sibling test proves a count limit, not bounded work. The 2× allowance and the 1/16 slice are unreviewed sizing choices that decide how often ordinary typed lines are refused.
  - Sizing the allowance is a product decision.

- **The test matrix has no case for any of the three bypass or regression shapes above.** That is, nothing covers `/proc/$$/fd/0` in a stdin program, `BASH_FUNC_*%%` through `env -S`, or a single nested script larger than 256 work units (`tests/test_gate_text.py`). The reviewer's "full decision procedure / same policy as direct input" claim is therefore proven only for the shapes in the matrix. This is covered by the [impl] items above, so it is not a separate NEEDS-HUMAN.

**Attempted and could not refute:**
- Elevated parity across `sudo`, `sudo -u`, `doas`, `pkexec`, `eval` and `let`.
- `exec -a -bash` and `env -a/--argv0` login-shell tricks; these stay Decision B.
- `bash -c` option orderings: `-l`, `-i`, `-O`, `+O`, `-o posix`, `--rcfile` and `--debugger` before or after `-c` stay Decision B.
- `$0`/`$1` used as the command word.
- Here-string last-wins ordering.
- `0<&-` and `<&0` redirects inside stdin programs.
- Arithmetic subscripts and `+=`/`++`, which keep Decision B.
- `trap -p`/`-l` inside a child shell.
- Partial-text prefixes.
- Wall-clock time: every stress input I tried classified in under 0.01 s.
<!-- pdca:leaf-complete -->
