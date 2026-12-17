# Result — issue 285 / gate-classify-text-operands

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Under ordinary pytest, `tests/test_gate_text_operands.py` verifies the named Ubuntu 26.04 `env -S` and arithmetic/name cases, runtime command words and decision B′ through the public classifier. Assert class, policy reasons, rejection and preservation of #291’s shared limits on the new nested Bash path. Preserve the §4 floor for `find` and `xargs` when the effective inner command is nonliteral.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (107 of 753 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Task under review: #285 — extend the policy gate so reviewed `env -S`/`--split-string` text, Bash arithmetic and subscripted-name operands, and runtime command words forwarded through `sh -c '$0'` / `"$@"` (plus Bash `-c` and the proven stdin path, find and xargs) get the verdict their grammar supports. Decision B′ may only add to decision B (raise or reject, never lower it). Unresolved forms keep the conservative destructive / "runs code the gate cannot read" floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief has concrete acceptance cases, a falsifiability clause and the ordering prerequisites. The target base (`f73a189`, "pre-fix base 7269ca2e") already holds #291's `literal_command` path and #292's `preserves_script_stdin`/`literal_stdin` (patch context at `src/nl_shell/gate/__init__.py:171-176`), so the dependency hold is met. Prior-art: by-path history is not inspectable here (the target is one squashed commit, and I did not query GitHub), so the brief's prior-art list (#255/#267/#268/#281/#282, closed #227) is accepted as Plan recorded it. |
| C2 Reproduction (red pre-fix) | PASS | Re-run: I `git stash -u`'d the bundle in `$PDCA_TARGET` and put back only `tests/test_gate_text_operands.py`. The result was 107 failed / 42 passed under pytest with the pinned bashwalker 0.2.1 / tree-sitter 0.27.0 / tree-sitter-bash 0.25.1, so red comes from the new file alone, as the brief requires. Spot probes on the base match the brief: `env -S 'sudo -i'` and `bash -c 'sudo -i $x'` are destructive + OPAQUE and unrejected. |
| C3 Change | PASS | The diff is limited to the brief's scope: gate code (`src/nl_shell/gate/rules.py`, new `src/nl_shell/gate/text_operands.py`, `__init__.py`), `targets/ubuntu-26.04/commands.toml` and `gate-vectors.toml`, spec §4.1 and `.oss-scanner/threat_model.md`. `pyproject.toml` and file-backed scripts are untouched. The only edit to an existing test is the deletion of `"env -S sudo true"` from `test_possible_elevation` (`tests/test_gate_commands.py:332`); see T5. |
| C4 Verification (red→green) | PASS | `gate-logs/C4-verify.log` shows 107/753 failed with production reverted and 753 passed with the fix. I reproduced this myself: 753 passed / 1 skipped patched, 107 failed with the new test alone on the base. |
| C5 Causal adequacy | PASS | No capability probe or runtime guard: the fix adds grammar recognisers (`text_operands.py:42` env_split, `:105` forwarding, `:120` simple_bash_argv, `:148` arithmetic). Differential fuzz of `env_split` against the host's real `env (uutils coreutils) 0.10.0`: 2310 accepted strings, 0 argv mismatches. Earlier-round defects re-probed and fixed: `sh -c '$0' -- sudo -i` takes `$0=--` (host-confirmed), forwarded `trap … EXIT` keeps OPAQUE, `test ! -v 'a[$(id)]'` keeps the floor, `let 'PATH=1'` keeps the session reason. B′ only adds to the verdict because `shell_text` always calls `self.code` before `forward` (`rules.py:791`). The misses I found keep the base verdict and are not regressions: combined `env -iS`/`-vS` and `$1` holes in B′ (`bash -c 'sudo -i $1' _ x` stays destructive, unrejected). |
| T1 Structure | PASS | The new grammars live in a separate pure module (`src/nl_shell/gate/text_operands.py`). The session-name set and command-word checks moved into `rules.py` (`session_name`, `command_word_reason`) so the forwarded path reuses the §3 and §2 rules instead of copying them. The row schema is extended with validation (`name_operands` and the `forwarding` field are checked in `_rule`). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows security-relevant paths touched and `.oss-scanner/threat_model.md` updated. Ordinary builtins whose rows were added or split keep their base verdicts (pre/post diff on `printf`, `test`/`[`, `read`, `wait`, `getopts`, `export`, `mapfile -C`, `zsh -c` showed no change). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 2435 passed, 2 skipped on the patched worktree (Python 3.14). Independently on 3.13: all gate, target and policy test files pass (1012 + 223 passed, 1 skipped). |
| T4 Contribution | PASS | host-docs is green (`gate-logs/host-docs.log`: docs immutability OK, 91 links 0 broken, 30 ADRs 0 problems). The T4-contribution row is `deferred` (N/A): `pr-description.md` is drafted after Check, and that audit runs again at publish. |
| T5 Judgment | NEEDS-HUMAN | Decision owed: confirm the intended relaxations. A model proposal `env -S sudo true` was rejected on the base and is now privileged-but-unrejected, the same as direct `sudo true`; the existing guard for it in `tests/test_gate_commands.py:332` was deleted rather than moved. Separately, `sh`/`dash -c '$0'`/`"$@"` with literal argv now drops the OPAQUE floor (e.g. `sh -c '$0' true` goes destructive → mutating). This is correct only because Ubuntu 26.04's `/bin/sh` is dash and reads no startup file when non-interactive. Why it matters: these are deliberate lowerings of a security gate, and the brief implies them but does not name them, so a human should accept them knowingly. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: does the reviewed subset (env split-string, the named arithmetic/name builtins, `$0`/`"$@"` forwarding, B′ simple commands) close #285 for #205's goal of catching the missed rejection through runtime forwarding? Why it matters: the remaining conservative gaps (`env -iS`, `$1` holes, other executable-text grammars) stay at decision B and become follow-up work, not part of this change. |
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: #285 gate-classify-text-operands (round 3)

How I checked: I ran the public `nl_shell.gate.classify(..., target_id="ubuntu-26.04")` from the patched `$PDCA_TARGET/src` with the harness venv's interpreter. I compared each result against the pre-fix tree, which is `git archive HEAD` of `$PDCA_TARGET`. Where a shell's behaviour mattered, I ran dash on this host to confirm it.

The C4 red→green evidence holds up. The red leg fails 107 of 753, and all of those failures are in the new public-classifier assertions; the green leg passes. The C4 evidence is valid, but the bypass below is a case the tests never exercise.

- NEEDS-HUMAN [impl] — **A non-literal `$0` slot lets `"$@"` forwarding misread argv positions, lowering a class from `destructive` to `mutating`.** The code is at `src/nl_shell/gate/text_operands.py:109` (`if head == '"$@"' and not tail: return list(positionals)`), called from `src/nl_shell/gate/rules.py:795` (`zero=args[0]`) and `rules.py:846` (the reviewed launcher path).
  - **The flaw.** For `"$@"`, `forwarding` drops `zero` without checking it. It assumes each outer word is exactly one argv entry. But an unquoted `$v`, a glob `*`, a brace expansion `{_,sudo}` or a quoted `"${a[@]}"` in the `$0` slot can expand to zero words or to several. That moves the real `"$@"`.
  - **Confirmed on this host (dash).** `v='_ echo'; sh -c '"$@"' $v X` runs `echo X`. With `v='_ sudo'`, `sh -c '"$@"' $v -i` runs `sudo -i`.
  - **Classifier output, base → patched**, for both proposal and typed origin:

    | Input | Base | Patched |
    |---|---|---|
    | `sh -c '"$@"' $v -i` | `destructive` + OPAQUE | `mutating`, `['not allowlisted']`, unrejected |
    | `sh -c '"$@"' * -i` | `destructive` + OPAQUE | same as above |
    | `sh -c '"$@"' {_,sudo} -i` | `destructive` + OPAQUE | same as above |
    | `sh -c '"$@"' "${a[@]}" -i` | `destructive` + OPAQUE | same as above |
    | `xargs sh -c '"$@"' $v -i` | `destructive` + OPAQUE | same as above |
    | `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '"$@"' $v -i` | `destructive` + OPAQUE | same as above |
    | `find . -exec sh -c '"$@"' $v -i \;` | `destructive` + OPAQUE | stays `destructive` only through the find floor, and loses the OPAQUE reason |

  - **Threat model.** This is the "privileged or destructive step classed lower" case, on attacker-controlled proposal input.
  - **The `$0` branch is already safe.** At `text_operands.py:113-115` a non-literal zero ends up as argv[0], so the gate flags it.
  - **Fix.** For `"$@"`, require `zero` to be a single-word value: a literal, or a fully quoted scalar expansion. Otherwise return `None` or keep decision B. Then add these cases to `tests/test_gate_text_operands.py`. Today the forwarding tests only put `"$v"` in the *positional* slots (`tests/test_gate_text_operands.py:173-175`). They never put an unquoted or multi-word value in the `$0` slot, so the suite stays green.

- NEEDS-HUMAN [impl] — **The spec text states the faulty premise as a rule.** `docs/design/specs/policy-gate/v1.md:177-178` says "The first operand after the command string supplies `$0` … `"$@"` takes the operands after that slot." That holds only when every outer word before the slot expands to exactly one field. The sentence at `:179` limits unquoted `$0` to a "proven single-word value", but it is applied only to the `$0` head. Extend it to the `$0` slot whenever `"$@"` is used, together with the code fix above.

- Attempted to refute, could not:
  - **`env -S` / `--split-string` grammar** (`rules.py` `expand_split`). Combined flags such as `-iS` and `-0S` safely keep decision B. `-S'…'`, `-C dir -S`, trailing argv after the split, and a nested `-S`/`--split-string=` all reach `sudo -i` → `privileged`, rejected for proposals.
  - **`declare` / `typeset` / `local` with `-i`.** Combined or split forms (`-ix`, `-xi`, `-i -x`, `-ia`) with a substitution-bearing value are all `destructive` + OPAQUE.
  - **`let` and `declare -i` writes to session names** (`PATH`, `BASH_ENV`, `PS1`). These keep the session-altering reason, and proposals still reject.
  - **Subscripted name operands** (`read -a`, `readonly`, `unset`) are now `destructive` + OPAQUE. `unset -v 'a[1]'` stays `session-altering`.
  - **`sh -c '"$@"' -- sudo -i`** now correctly yields `privileged` and rejects.
  - **Pre-existing, not filed:** `export 'a[$(id)]=1'` gets no OPAQUE reason, but it is unchanged from base, so it is not part of this diff.
<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — #285 classify text operands / runtime command words

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model, input 5): every new grammar (`env -S` split strings, `sh`/`bash -c` `$0`/`"$@"` forwarding, B′ simple-Bash argv, arithmetic/subscript operands, the Bash `-s --` stdin forwarding). Also file names (input 2) and xargs input, which reach these grammars as runtime command words through `find … {}` and `xargs`.

Rubric: `.oss-scanner/threat_model.md` (severity scale: "a privileged or destructive step is classed lower" = High). I ran every probe below through the public `nl_shell.gate.classify(…, target_id="ubuntu-26.04")` with the harness `.venv`. I compared patched `$PDCA_TARGET` against a base copy (HEAD with the patch reverted), and checked shell and `env` behaviour against this host's dash and uutils `env` 0.10.0.

## Findings

- NEEDS-HUMAN [impl] — **High** (threat-model rubric: "a privileged … step is classed lower"; the class matches base, but the patch drops the decision-B reason). **`find … -exec sh -c '"$@"' {} +` makes the literal `+` the forwarded command word, even though a file name supplies the real one.**
  - **Where:** `src/nl_shell/gate/rules.py:795-802` (`shell_text`) with `src/nl_shell/gate/text_operands.py:109-110` (`forwarding`, `"$@"` branch).
  - **Root cause:** The walker reports `{}` as nonliteral, so `find_actions` (`rules.py:870-875`, `_literal(args[i-1]) == "{}"`) never recognises the `{} +` terminator. It hands the inner command `['sh','-c','"$@"','{}','+']`. The new forwarding then takes `{}` as `$0` and treats `+` as `"$@"`. It forwards the literal argv `['+']` and returns `True`, which skips the `code()` path that used to add `runs code the gate cannot read`.
  - **Who controls it:** The proposal and the file names (find's starting points and directory entries).
  - **What actually runs:** `sh -c '"$@"' f1 f2 …`, which executes the second file name as a command. On this host, `find / /usr/bin/id -maxdepth 0 -exec sh -c '"$@"' {} +` prints `uid=1000(…)`.
  - **Reproducer (proposal origin):**
    - `find / /usr/bin/su -maxdepth 0 -exec sh -c '"$@"' {} +` runs `/usr/bin/su`, a root shell. Patched: `destructive`, reasons `('not allowlisted', 'find executes a command')`, `rejected=False`. Base: `destructive` and unrejected too, but with `runs code the gate cannot read`.
    - The sibling the brief lists, `find / /usr/bin/su -maxdepth 0 -exec sh -c '"$@"' _ {} +`, is now `privileged`, `rejected=True`, with `unreadable command word`.
    - `-execdir` behaves the same.
  - **Why it matters:** The patch's own threat-model text (`.oss-scanner/threat_model.md:256-258`, "keeps filesystem and input-derived words unresolved") is false for this form. The proposal is not rejected, even though a filename-supplied command word elsewhere gets `privileged` plus rejection.
  - **Fix direction:** In forwarding, treat a trailing literal `+` after a `{}` placeholder as find's terminator rather than an argument. Or refuse forwarding when any positional is a `{}` replacement.
  - **Test gap:** `tests/test_gate_text_operands.py` covers only the `_ {}` and `$0 … sudo {} +` (`:244`) shapes, not `'"$@"' {} +`. Add that case for `-exec` and `-execdir`.

## Checked, no finding

- **`env -S` (uutils):** I checked `\_` delimiters, `#` comments (at start, after `\_`, ending at a newline), `--split-string[=]`, `-S<value>`, `-iS`/`-0S`/`-vS` (these stay at decision B), `--split`/`--spl` abbreviations (`privileged`, rejected via `indeterminate inner command`), nested `-S` inside the split, and `-C`/`--argv0`/`-u` before `-S`.
  - `env -a -S sudo -i` drops from base `privileged`/rejected to `mutating`. This is correct: real uutils treats it as argv0=`sudo` and runs the command `-i` (`env -a -S echo hi` → `'hi': No such file or directory`).
  - Comment handling matches the host's uutils output.
- **`sh -c` forwarding:**
  - Child shells do not import IFS from the environment (dash and bash both checked), so the `$0` splitting assumption holds.
  - An unquoted `$0` with a non-plain value is refused, a quoted `"$0"` is forwarded, and an unresolved `"$X"` gets `privileged` and rejection.
  - Forwarded `trap` keeps decision B for every spelling dash accepts (`EXIT`, `exit`, `Exit`, `0`, `00`, `--`, multi-signal).
  - `eval`, `alias` and `.` keep decision B. `exec`/`command sudo -i` are rejected.
- **xargs:** `-I%`/`-i`/`--replace`, `-Ix` with a placeholder inside a word, and `"$@"` without `_` all stay at least `destructive`; the input-supplied forms are `privileged` and rejected.
- **Bash `-s --` stdin forwarding and the reviewed `-c` launcher:** `sudo -i` is rejected and `true` is `mutating`.
- **B′:** `bash -c -- 'sudo -i'`, `-x` and `-i` (options after `-c`) classify the same as base. `shell_text` only adds to the bash grammar.
- **Arithmetic and name operands:**
  - `let`/`declare -i` writes to `PATH`, `IFS`, `PS1`, `BASH_ENV` and `SUDO_PROMPT` keep `session-altering` or the protected-assignment rejection.
  - Subscripts holding `$(…)` in `printf -v`, `read`, `test -v`, `[ -v`, `let` and `mapfile -C` keep or raise to `destructive` with the decision-B reason.
  - `declare -i PATH=1` loses only the incidental parse-refusal rejection and stays `session-altering`.
- **Resource limits:** 600 nested `sh -c '"$@"' _` levels (8 000 bytes) and an 8 KiB `env -S` string both finish within 0.05 s. Deep nesting fails closed with `could not class` / `command work budget exhausted` (decision C); no `RecursionError` escapes.
- **Not filed (pre-existing, unchanged by this diff, #206 scope):** `printf -v SUDO_PROMPT x`, `read PATH` and similar name writes are `mutating`, unrejected, on base and patched alike.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Decision owed: confirm the intended relaxations. A model proposal `env -S sudo true` was rejected on the base and is now privileged-but-unrejected, the same as direct `sudo true`; the existing guard for it in `tests/test_gate_commands.py:332` was deleted rather than moved. Separately, `sh`/`dash -c '$0'`/`"$@"` with literal argv now drops the OPAQUE floor (e.g. `sh -c '$0' true` goes destructive → mutating). This is correct only because Ubuntu 26.04's `/bin/sh` is dash and reads no startup file when non-interactive. Why it matters: these are deliberate lowerings of a security gate, and the brief implies them but does not name them, so a human should accept them knowingly.
- [ ] Validation — fitness-to-purpose — Decision owed: does the reviewed subset (env split-string, the named arithmetic/name builtins, `$0`/`"$@"` forwarding, B′ simple commands) close #285 for #205's goal of catching the missed rejection through runtime forwarding? Why it matters: the remaining conservative gaps (`env -iS`, `$1` holes, other executable-text grammars) stay at decision B and become follow-up work, not part of this change.
- [ ] **A non-literal `$0` slot lets `"$@"` forwarding misread argv positions, lowering a class from `destructive` to `mutating`.** The code is at `src/nl_shell/gate/text_operands.py:109` (`if head == '"$@"' and not tail: return list(positionals)`), called from `src/nl_shell/gate/rules.py:795` (`zero=args[0]`) and `rules.py:846` (the reviewed launcher path).
- [ ] **The spec text states the faulty premise as a rule.** `docs/design/specs/policy-gate/v1.md:177-178` says "The first operand after the command string supplies `$0` … `"$@"` takes the operands after that slot." That holds only when every outer word before the slot expands to exactly one field. The sentence at `:179` limits unquoted `$0` to a "proven single-word value", but it is applied only to the `$0` head. Extend it to the `$0` slot whenever `"$@"` is used, together with the code fix above.
- [ ] **High** (threat-model rubric: "a privileged … step is classed lower"; the class matches base, but the patch drops the decision-B reason). **`find … -exec sh -c '"$@"' {} +` makes the literal `+` the forwarded command word, even though a file name supplies the real one.**
- [ ] external dependency: local-sockets — sandbox denies local TCP and Unix-domain sockets, blocking full-suite green evidence
- [ ] **The tracker record is missing, so the problem statement can't be checked.** My cwd has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. I couldn't check the brief's claims against the thread: "The tracker entry has no comments, and the parent notes record the maintainer's triage" (brief:31), the #205 operand-family list, and the "reserved for #285" split (brief:6). The human should confirm the thread before sign-off. Acceptance case 2 depends on it ("Cover each reviewed arithmetic/name operand family from #205"), and so does acceptance case 3.
- [ ] **A prerequisite is used but not declared.** `Depends on: 292` (brief:9) is the only declaration, and `dependency-state.json` lists only `"292": {"exists": true, "state": "PLANNED"}`. But the brief also needs #291 for several things: the nested-Bash classification path, the "classification-wide work bound", and "the public verdict's budget evidence from #291" (brief:7, 10, 18, 29). #291 is reached only transitively through #292, and the driver isn't shown resolving it. On the target base, the only budget is the per-instance `remaining: int = 32768` / `spend()` in `src/nl_shell/gate/rules.py:295-307`, and I found no nested `bash -c` classification. So acceptance case 5 and every "nested Bash" assertion would be uneven if #291 isn't folded in. Either declare #291 explicitly or confirm the driver folds transitive prerequisites. Also, #292 is still `PLANNED`, so this bundle can't leave Do until #292 is accepted. The brief's "hold" clause (brief:6) covers this, but it should be stated as a blocking precondition.
- [ ] **The scope is several policy changes, not one fix.** brief:12 bundles four separately reviewable policy extensions:
- [ ] **The brief doesn't address a spec MUST in §4.** `docs/design/specs/policy-gate/v1.md:124-125` says: "`xargs` and `find -exec` with a non-literal inner command are at least `destructive`." Acceptance case 3 has an "established value" forwarded by `find`/`xargs` get "its direct policy outcome with the wrapper floor", which can be below `destructive`. The brief only lists updating "spec §4.1" (brief:12). Say whether §4 :122-125 is amended. If it isn't, state that `find`/`xargs` forwarding never drops below `destructive`. Also, `xargs` inner arguments come from stdin, so explain how a value is ever "established" there. Separately, §4.1 :156 currently says "The command layer does not perform executable-text interpretation (#205)". The brief should name that line as one it rewrites, so the threat-model touch check has a concrete target.
- [ ] **Parts of the success criterion are open-ended and can't be checked.** "Cover each reviewed arithmetic/name operand family from #205" (brief:26) and "For each reviewed row that can forward a command word" (brief:27) don't list their cases, and neither does any file in the bundle. A reviewer can't check completeness, and C4 can only show that *some* cases go from red to green. List the concrete families (e.g. `unset -v`, `declare -i`, `let`, `((…))`, `[[ -v ]]`, `printf -v`, `read -a`…) and the forwarding rows (`sh -c`, `bash -c`, `env`, `xargs`, `find -exec*`, …) in the brief, with one literal and one unresolved case each.
- [ ] **One acceptance case has unclear semantics.** For GNU `env -S`, `\_` is a space escape, so `env -S '\_true'` may produce argv `" true"` (leading space, not the command `true`) rather than `true`. The expected `mutating`/unrejected outcome (brief:25) passes either way, because an unknown command is also `mutating` "not allowlisted" (`rules.py:360-361`). That means the case doesn't show the grammar decodes `\_` correctly. Specify the expected decoded argv, or assert a reason that tells the two readings apart.
- [ ] **The brief's red baseline isn't the base C4 runs on.** The reproduction (brief:11) is pinned to #204 head `57b742b…`. C4 runs on the folded base with #291 and #292, which adds bounded nested `bash -c` classification and may already change `sh -c '$0' true` or the B′ examples. The brief admits this ("verify the red outcomes on the exact effective base… and hold", brief:6), but gives no red outcomes on that base. Make Do record per-case red results on the effective SHA, and drop any case that is already green there rather than keep it as decoration.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — The brief is specific and falsifiable. Its acceptance cases match the tests one for one (`tests/test_gate_text_operands.py:30-184`). The open question is prior art. The brief asks for prior art to be rechecked by path on the effective base, which contains #291 and #292. `$PDCA_TARGET` holds only one squashed commit (`97d7aba pre-fix base 7269ca2e…`), so I could not rerun that history check on gate/rules.py, text_operands.py, commands.toml, gate-vectors.toml, v1.md or threat_model.md. The human should confirm that no merged or closed PR after #255/#267/#268/#281/#282 already covers these grammars. Otherwise this cycle may duplicate or conflict with that work.
- [ ] T5 Judgment — The patch deliberately relaxes some existing verdicts, and one relaxation deletes an existing safety assertion. The human must accept these. (1) `"env -S sudo true"` is removed from the `test_possible_elevation` list (`tests/test_gate_commands.py`, previously asserted privileged and rejected for proposals). It is now privileged but **unrejected** for proposals, matching a direct `sudo true` (`tests/test_gate_text_operands.py:50`). (2) `__init__.py:205-209` drops the walker's "arithmetic on a value the walker cannot prove is a number" finding when the whole input is one reviewed numeric `let`/`declare -i`. That removes a proposal rejection, and the guard is tight: a single invocation, no redirects or functions, and a full-source match. (3) `sh`/`dash -c '$0' word` falls from destructive to mutating. All three follow the brief's invariant. They still lower the gate's verdict on proposal input, so sign-off should be explicit.
- [ ] **New rows for name-writing builtins still leave protected names unchecked.** The new rows at `targets/ubuntu-26.04/commands.toml:699-711` (and `read`/`printf -v`) parse the name operand but only resolve subscripts (`rules.py:723-734`). As a result, `read SUDO_PROMPT`, `read 'SUDO_PROMPT[0]'`, `printf -v SUDO_PROMPT %s x` and `printf -v 'SUDO_PROMPT[0]' %s x` are `mutating`/unrejected in both origins, while `declare SUDO_PROMPT=x` rejects. This is unchanged from base and the brief defers "additional protected-name rules" to #206. I raise it because the patch now has a parsed name in hand at exactly these sites. A human should confirm the deferral is intended rather than an oversight.
- [ ] external dependency: local-sockets — the sandbox denies IPv4 and Unix-domain socket creation for reader and teacher integration tests, blocking a green whole-suite T3 result
- [ ] T5 Judgment — **Decision owed:** accept one intentional relaxation and three remaining conservative gaps. (1) The patch deletes `"env -S sudo true"` from `test_possible_elevation` (`tests/test_gate_commands.py`, was ~line 332). A **proposal** `env -S sudo true` is now `privileged`, **unrejected** and goes to privileged confirmation instead of being rejected. That matches direct `sudo true` and the spec's "equivalent literal argv gets the same policy" (`v1.md:154-155`), but it lowers a proposal's outcome from rejected to confirmable. (2) Unquoted `sh -c '$0' 'sudo -i'` (word-split into a root shell) stays `destructive`, **unrejected**, under decision B. This is not a regression (the pre-fix tree is identical), but B′ does not catch it. (3) Arithmetic writes outside the numeric grammar, such as typed `let 'SUDO_PROMPT=x'`, `let 'y,SUDO_PROMPT=1'`, `let 'x=(SUDO_PROMPT=1)'` and `declare -i 'n=x,SUDO_PROMPT=1'`, rise to `destructive` but stay **unrejected** without the protected-name reason. The spec scopes this to "the reviewed numeric assignment grammar" (`v1.md:208`), and these forms were weaker before the patch (`mutating`/`session-altering`). This matters because typed input has no parse-refusal rejection as a backstop. Decide whether (2) and (3) belong to #206 or a follow-up, or must block.
- [ ] **B′ only covers the `bash` grammar.** `shell_text` applies `immediate_argv` only when `grammar == "bash"` (`src/nl_shell/gate/rules.py:772`). So these proposals stay `destructive` and unrejected, although the established command identity is `sudo -i`:

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): The slice combines four independently reviewable policy changes and reached the size threshold after two rebuilds. Split env split-string parsing, arithmetic and subscripted name handling, runtime command forwarding, and B′ partial-evidence policy into bounded child briefs. Carry both forwarding regressions and the related spec correction into the forwarding brief, with acceptance coverage for uncertain argument boundaries and preservation of the unreadable-code reason for batched find actions.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
