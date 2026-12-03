# Advisory security review — issue 74 / confirm-command-fidelity

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5), which reaches `gate.classify` / `parse.tabs_are_quoted`, `render.command_rows` and the REPL preview. Provider-supplied `Assessment` facts (`target`, `sensitive_location`, `privileged_spans`) come from the model-controlled command, but today they are fixtures. Edits come from the user and are trusted.

Rubric: `$PDCA_TARGET/.oss-scanner/threat_model.md`, with severities on its own scale. AGENTS.md has no reviewer protocol or deferral list.

## Findings

No finding rated on the threat model's scale. Here is what I checked:

- **The TAB rule fails closed** (`src/nl_shell/gate/__init__.py:245-246`, `src/nl_shell/gate/parse.py:267-280`).
  - The check runs inside `_classify`, so the catch-all in `classify_with_count` (`gate/__init__.py:226-233`) still applies. Property 5 ("`classify` never raises") holds.
  - It runs only after `shell_layer` has done the size, budget, ERROR/MISSING and divergence checks, so the second `parse_source` is bounded by the same 8 KiB cap.
  - A TAB is accepted only when its innermost named node is `raw_string`, `ansi_c_string`, `string` or `string_content`. TABs inside `$(…)` or backticks within double quotes, `${x:-<TAB>}` inside double quotes, `$"…"`, comments, here-doc bodies and arithmetic are all rejected. That is the safe direction.
  - I confirmed with bash that `${x:-'a<TAB>b'}` keeps the TAB quoted, so the `raw_string` exception is not a word-splitting bypass.
  - The test vectors at `tests/test_repl_confirm.py:66-71` cover the unquoted, trailing and nested-command-substitution cases, not only the friendly path.
- **The display shows exactly what runs** (`src/nl_shell/render.py:296-343`).
  - Every character outside printable ASCII becomes `\u{…}`, and a source `\` becomes `\\`. The span markers `\[` and `\]` therefore can't be confused with source text, and LF shows as `\u{a}` with a closed row.
  - I ran the renderer at widths 1, 3, 7, 8, 10 and 12. Row bodies joined back together always equal `command_text(source)`, nothing is dropped, and the last row ends with the close marker.
  - The width floor (`max(3, width)`) removes last round's `ValueError` DoS at `COLUMNS=1` or `2`.
  - Gate reasons (`confirm.py:125`), the sensitive-location name (`confirm.py:182`) and the expected answer (`confirm.py:147`) all go through `command_text`, so no model-derived control character, LF or ESC reaches `out`. The notice-confinement test (`tests/test_repl_confirm.py:246-258`) uses `"token\nSPOOF\x1b\t"`.
- **The approval decision** (`src/nl_shell/confirm.py:151-209`).
  - A rejected verdict always returns `None`.
  - `destructive` and `privileged` need provider facts. Since `classify_candidate` supplies none, both classes currently end in "approval unavailable", which fails closed.
  - `privileged` also needs valid spans.
  - A sensitive match or any edit raises `read-only` to at least `y`. This fixes last round's credential-read hole and is tested at `tests/test_repl_confirm.py:224`.
  - The reply is compared with the displayed `expected`, which fixes last round's `café` / backslash mismatch.
  - Every `Edit` is reclassified with `origin="typed"` and `label=None`, as ADR-0015 point 8 requires.
  - An unknown class returns `None`.
  - The return value is always the exact `source` that was last classified and approved. No path returns display text.
- **The warm-cache notice** goes with `mutating`, `session-altering` and `destructive` (`confirm.py:179`), as "What must hold" requires. Waiting and warm are now parametrized independently (`tests/test_repl_confirm.py:244-246`).
- **The REPL preview** (`src/nl_shell/repl.py:374-380`) now runs the real gate on the proposal. `gate/live.py` has no subprocess or `PATH` lookup, so classifying a proposal for display has no side effects.

## Notes below the threat model's severity scale (not NEEDS-HUMAN)

- `src/nl_shell/render.py:321-325`: rows are not padded to the width, and runs of spaces are shown as they are. A proposal like `rm -rf /tmp/x |` followed by 40 spaces and `; rm -rf ~` renders at width 40 as `  | rm -rf /tmp/x |<spaces> >` and then `  |<spaces>; rm -rf ~ |`. The inner `|` looks a bit like the frame close. Nothing is hidden, though: the wrap marker and the tail are both on screen, and the threat model's "confirm shows something other than what runs" does not apply. Padding rows to a fixed right edge would make the frame harder to imitate. This is a possible improvement, not a defect.
- `src/nl_shell/confirm.py:160-161`, `:184`: `background_waiting` and `credentials_warm` are captured once per call and not refreshed when the dialog re-renders after an `Edit`. This doesn't break any property: no command runs during the dialog, so the cache can't warm, and buffered text is never shown. #78 should pass live values (or callables) if the notice needs to track output that arrives mid-dialog.
- The T3 failure (`gate-logs/T3-suite.log`) is 7 cases in `tests/test_teacher_client.py:745,770` that still expect the old `risk: …, 1 line` header. They are stale test expectations, not a security regression. The new output (`class: mutating`) is the stricter one.
- The gate's parser dependencies (`bashwalker`, `tree_sitter`) are not installed in this sandbox, so I could not re-run the TAB probes myself. The gate analysis above is static, backed by the green post-fix leg in `gate-logs/C4-verify.log`. No finding depends on that missing toolchain.

No attacker-reachable regression found in this diff.

<!-- pdca:leaf-complete -->
