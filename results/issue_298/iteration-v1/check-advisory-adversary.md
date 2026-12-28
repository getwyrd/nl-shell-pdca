# Adversarial review — issue #298, `env -S` split strings

I did not find an input that the split decoder reads wrongly. There are two findings: one policy question for the human, and one test gap where the code itself is correct.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:888` — **A loader variable set inside the split string now loses the unreadable-code floor.**
  - `env -S 'LD_PRELOAD=/x true'` and `env -S '' LD_PRELOAD=/x true` are `destructive` with `runs code the gate cannot read` on the pre-fix base. With the patch they are `mutating` with only `not allowlisted`, in both origins.
  - The dynamic loader would put `/x` into the child, so this is unread code at a lower class than before.
  - The check uses only `launch.loader_written`, which covers what the shell input writes. The names collected at `rules.py:760` are tested for loader variables only to decide whether an *inner* `env -S` stays readable (`rules.py:832`).
  - Neighbouring forms keep the floor: `LD_PRELOAD=/x env -S 'true'`, `env -S 'PATH=/x true'` and `env -S 'LD_PRELOAD=/x env -S true'`.
  - For the patch: the direct form `env LD_PRELOAD=/x true` is already `mutating`, and the brief asks for equality with the direct form.
  - Against it: the brief also calls a split string "a new route to a lower floor" that must obey the #295 loader rule. Its listed cases cover `export` and the wrapped launcher, not this one. Neither the spec bullet (`docs/design/specs/policy-gate/v1.md:339`) nor the threat model names this drop.
  - Decision needed: accept parity and record the gap (the direct form would need its own issue), or keep the floor when the decoded argv assigns a loader variable.

- NEEDS-HUMAN [impl] — `tests/test_gate_env_split.py:65` — **The single-quote escape rules have no test, and one of them can lower a verdict unnoticed.**
  - The spec publishes these rules at `docs/design/specs/policy-gate/v1.md:306-308`. The tests cover a line continuation only outside quotes.
  - I changed `src/nl_shell/gate/uutils_env.py:44` so that a backslash and line break inside single quotes is kept instead of removed. All gate test files still passed (4394 passed, 1 skipped).
  - With that change, the payload `'r\<newline>m' -r x` (single quotes inside the string) falls from `destructive`/`recursive removal` to `mutating`. The real uutils 0.10.0 `env` joins the two halves, which I checked with a `printf` payload, so the current code is right.
  - Dropping the backslash of an unknown escape in single quotes (`uutils_env.py:46-47`) also passes every gate test.
  - Fix: add the single-quoted continuation case against `env rm -r x`, and a case showing that single-quoted `r\m` is not read as `rm`.

## Attempted, could not refute

- **Red→green evidence.** `tests/test_gate_env_split.py` gives 189 passed on the patched target. The frozen `gate-logs/C4-verify.log` shows 101 of 189 failing without the fix, with 0 collection errors. The tests call the public `gate.classify`, not a copy of the decoder. I did not re-run the red side as a test run, but I classified a large corpus on both trees and saw the base verdicts the brief describes.
- **Split grammar (`uutils_env.py:31-81`).** I compared 6,000 random strings with the installed uutils 0.10.0 `env`, using `printf` payloads. There was one mismatch, and it came from `printf` dropping `--`, not from the decoder. The code also matches the tagged `split_iterator.rs`.
- **Single-pass expansion (`uutils_env.py:91-142`).** 12,000 random argvs mixed split options, value options, `--` and assignments. In the 4,418 comparable cases, the original and the expanded argv behaved the same under the real `env`.
- **Bash quoting into the decoder.** 1,566 generated command lines that the gate treated as readable were run through real bash. Every decoded argv matched, apart from cases where `env` itself refused a repeated `-i`.
- **Split form weaker than the direct form.** I ran 52,096 comparisons of a split command with its expanded argv. The split form lacked a class, rejection or reason of the direct form only when the text held `PATH` or the expansion left another split option. The examples I read were unread fallbacks that kept the `destructive` floor.
- **Lost rejections against the base.** I read the shortest samples of each group where a rejection or a `privileged` class disappeared. They followed from the decoded argv, for example an assignment that is really an operand of the inner command.
- **Guards.** 9 of 17 mutations of the decoder and the new rules made a test fail. Of the 8 survivors, two are the single-quote ones above. I probed three more (`not elevated`, `not unknown`, `forwarding=not expanded`) with one command each, and none lowered the class. I did not probe the other three: the `~` operand check, `$` in single quotes, and `direct` in the launcher argument.

<!-- pdca:leaf-complete -->
