# Adversarial review: issue 212 / refuse-feed-behind-stdin-redirect

One concrete bypass survives the fix (`exec`). The red→green evidence holds.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:357` (used at `src/nl_shell/gate/rules.py:598-600`): **the same bypass still works when `sudo` runs through `exec`.** On the patched tree, `echo hi | exec sudo tee /etc/y` is rejected with `FEED`. Each of these is `privileged` and **not rejected**, for typed input and for proposals:
  - `echo hi | exec sudo ls </dev/stdin`
  - `echo hi | exec sudo ls <&0`
  - `echo hi | (exec sudo tee /etc/y </dev/stdin)`
  - `echo hi | command exec sudo ls </dev/stdin`
  - `echo hi | exec env sudo ls <&0`
  - `echo hi | exec sudo tee /etc/y 2>/dev/null`, which does not touch descriptor 0 at all

  Real bash gives the command the pipe: `echo hi | exec cat </dev/stdin` prints `hi`. The cause is that bashwalker reports `unknown` for an `exec` with any redirect. The second walk only moves the redirect to `1<`, so `exec` still has one and the stdin is `unknown` again, never `pipe`. `with_kept_feeds` then reads that as "no feed". This breaks the brief's invariant: a command that is refused loses the refusal when a redirect that proves nothing is added. The brief excludes `exec …;`, the session form that affects *later* commands. Here the redirect is on the elevating command itself. If the builder reads the exclusion as covering this form too, the gap must at least be documented correctly (next bullet). No test in the patch uses `exec` with a command and a redirect.
- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:292`, `docs/design/specs/policy-gate/v1.md:698-705`: **the documents do not disclose that gap.** The threat model lists only a command "after `exec` with a redirect", which does not describe `exec sudo ls </dev/stdin`. The spec says without exception that redirects on the command "end the refusal only when they prove another stdin", which is false for the inputs above. Fix the code, or name this form as a residual gap in both places.

## Notes for the policy sign-off (no action asked of the builder)

- `src/nl_shell/gate/parse.py:163-180`: the rule also refuses redirects that do give another stdin. `echo hi | sudo tee /etc/y <~/in.txt` and `echo hi | sudo ls <&2` were accepted on the base, also when typed, and are now rejected with `FEED`. This follows §4.1 rule 1 as written (`~` and `<&2` prove nothing), so it is not a slip. The brief's lists do not include these two inputs, so they belong in the list of changed verdicts that the human approves.
- `src/nl_shell/gate/__init__.py:263-272`: the second walk also runs on lines with no §5 recipient, and `||` is enough to trigger it. `sort <~/x || true` followed by repeated `; ls` was first rejected ("work budget exceeded") at 5,517 bytes on the base and is now at 2,817 bytes (steps of 100 bytes). The patch documents this in §4.1 "Work limits", and it fails closed.

## Attempted and not refuted

- **Red→green, re-run here** with the pinned dependencies from `pyproject.toml`: `tests/test_policy_gate.py` gives 62 failed and 225 passed on the base sources, and 287 passed with the fix. This matches `gate-logs/C4-verify.log`. The new verdict tests call the public `classify`. One test patches `walk_without_unproven_stdin` to return `None`, only to check the fail-closed path. I did not re-run the full suite and rely on `gate-logs/T3-suite.log`.
- **Losing the refusal:** I put 20 redirect forms into the 37 line shapes of my sweep that are refused with `FEED` without a redirect (groups, subshells, loops, substitutions, process substitutions, functions, wrappers, sibling commands). Only the `exec` shape was accepted with one. The other shapes that lost `FEED` were still rejected, as unparseable. Multi-line here-document shapes were not covered by this sweep; the patch's own tests cover several.
- **Handing the feed to the wrong command:** 45 fed sibling commands in 5 arrangements beside an unfed `sudo ls </dev/stdin` or `<&0`. None gained `FEED`.
- **Changing or lowering other commands:** 21 fed `bash`, `sh`, `python3`, `xargs`, `cat`, `crontab`, unreadable-word and similar forms. Class, rejection and reasons for typed input, and class, rejection and `FEED` for proposals, are the same on base and patch.

<!-- pdca:leaf-complete -->
