# Adversarial review — issue 76 / bounded-confirmed-agent-loop (iteration 4)

I focused on the iteration-3 security fix: per-privileged-step invalidation and `sudo_warm` under opt-out. I also re-checked the parts of the loop that earlier rounds refuted.

**Evidence.** I could not re-run the tests locally: collection fails with `ModuleNotFoundError: bashwalker`, which is an environment gap, not a defect. I relied on the frozen logs instead:
- `gate-logs/C4-verify.log:13` shows 83 passed with the fix.
- `gate-logs/C4-verify.log:1656` shows 49 of 83 failed without it. All 46 new agent-loop cases fail, plus the 3 updated input-mode and turn-pipeline expectations.
- `gate-logs/T3-suite.log` is green, so the iteration-2 regression in `tests/test_turn_pipeline.py:151` is fixed.

The new privileged tests drive the real `Repl.run()`, not a copy of it. `tests/test_agent_loop.py:819-845` would fail on the iteration-3 patch in both cases: with the default, no in-loop `CLEANUP` appears between the two submissions; with the opt-out, `warned before approval` comes out False.

## Findings

- NEEDS-HUMAN [human] — **A loop can start while the sudo cache is already warm, and its first model-proposed step gets neither a cleanup nor a warning.** At `src/nl_shell/repl.py:461`, `sudo_warm` always starts False. The loop requests no invalidation at admission (`src/nl_shell/repl.py:441-446`) or before step 1. Its first cleanup comes only after a privileged step *inside* the loop (`src/nl_shell/repl.py:499-503`).
  Concrete case: the user approves the one-shot `\sudo apt-get update`. The one-shot path never runs `sudo -k`, so the cache stays warm. The user then enters `@@build and install`. The model proposes `make install`, the gate classes it `mutating`, and it is confirmed with a plain `y` and no `SUDO_WARNING` (`src/nl_shell/confirm.py:130`). A `sudo` inside the Makefile then gains root without a password. This is the scenario the sign-off named ("a later model-proposed mutating step … can gain root through the warm cache with no warning").
  The human ruled the *one-shot* gap out of scope. But here the unwarned step is model-proposed inside `@@`, and a single invalidation request at admission would close it. That needs a scope decision, not a builder iteration.

- NEEDS-HUMAN [impl] — **The stale-authority checks on the non-read-only review path are untested.** `test_approval_is_discarded_when_authority_is_no_longer_current` (`tests/test_agent_loop.py:773-796`) only uses `assessment("read-only")` with the `STAGE` prompt, so it covers only the staged read-only branch (`src/nl_shell/repl.py:317-318`, `:383-389`).
  On the mutating, destructive and privileged path, nothing re-assesses on the first review (`first_review`, `src/nl_shell/repl.py:357-359`). Only the new `still_current` checks catch a snapshot change during the confirm prompt: `src/nl_shell/repl.py:355-356`, `:364` and `:387`.
  Concrete case: delete `or (still_current is not None and not still_current())` from `src/nl_shell/repl.py:387`. Then a `mutating` step whose snapshot advances while the user types `y` would still submit, and no test in the bundle goes red.
  Fix: parametrize the stale-authority test over a `mutating` (`SIMPLE`) step too, and assert no `submitted(FIRST)`.

- Note, not gating: **the warning oracle checks all output so far, not step 2's confirm.** In `tests/test_agent_loop.py:828`, `confirm.SUDO_WARNING in f.out.getvalue()` would also be true if the warning had been printed anywhere earlier in the turn. Today `confirm` never prints it for `privileged` (`src/nl_shell/confirm.py:130`), so the test is sound as written. Slicing the output to the text after the last `Confirmation:` would make it robust.

## Attacks that did not succeed

- **Edit that introduces `sudo`.** `privileged` comes from the final `decision = current` after re-assessment (`src/nl_shell/repl.py:376`, `:403`), so the edited step is the one that counts.
- **`sudo` hidden inside another class.** `RANK["privileged"]` is the highest rank (`src/nl_shell/gate/parse.py:58-64`), so it is never masked by `destructive`.
- **Privileged step that ends badly.** If it exits nonzero, it gets a step cleanup and then the exit cleanup (tested at `:848-861`). If it doesn't run, or submission raises (`SessionError`/degraded), the loop ends and the exit cleanup in `finally` (`src/nl_shell/repl.py:514-516`) still runs.
- **Step-cleanup failure.** The final reply is preserved, the exit request is still made, and the REPL exits 1 with no further submissions (`:864-880`).
- **Opt-out.** It skips both cleanup requests and warns only for the classes ADR-0015 point 6 names (`docs/design/adr/0015-sudo-handling-v2.md:67-69`).
- **Unavailable path.** The preflight ordering no longer touches `pid` before checking the cleanup capability (`src/nl_shell/repl.py:424-431`).

On the per-step fix the human requested, I could not find a refutation. The open items are the pre-loop warm-cache gap (a scope decision) and one test gap the builder can fix.
<!-- pdca:leaf-complete -->
