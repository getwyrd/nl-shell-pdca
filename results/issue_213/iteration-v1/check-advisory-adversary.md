# Adversarial review: issue 213 / reject-typed-hidden-backticks

**Result:** the code change and its red→green evidence could not be refuted. Two findings need action: one inaccurate spec statement, and one cost the human has to accept knowingly.

Method: `tests/test_policy_gate.py` and extra inputs were run through `classify` on the base and on the patched tree, in a scratch venv with the versions pinned in `pyproject.toml`. The full suite (T3) was not re-run; for it I only read the tail of `gate-logs/T3-suite.log`.

## Findings

- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:724-734`: the new §5 text is wrong for correctly escaped backticks. It says of both findings that "Bash runs the command between those backticks", and offers `$(…)` or a quoted delimiter as the way out. Concrete case: ``cat <<E⏎Hi $USER, use \`make\` now⏎E``. Typed, this goes from `rejected=False` on the base to `rejected=True`. In real bash, a here-document with escaped backticks (``use \`date\` here``) only prints them and runs nothing. Neither way out helps here: there is no command to rewrite as `$(…)`, and quoting the delimiter stops `$USER` from expanding. ``echo `echo '\`'` `` is newly rejected too, and bash prints one backtick. Suggested fix: say that the findings also cover escaped, text-only backticks, name this as part of the accepted cost, and pin one such case beside the harmless ones in `tests/test_policy_gate.py:357-360`. `docs/design/architecture/08-crosscutting-concepts.md:72-75` makes the same claim. The code should not change for this: the brief forbids reading the text between the backticks.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:241-242`: decide whether the proposed extension is worth its real cost. The brief's "Accepted cost" lists only harmless input that does run a command. The rule also refuses, with no confirm available, here-documents whose backticks the user escaped properly, a normal way to write Markdown with variables. The brief also leaves to you whether a new rejection may stay in policy-gate v1.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:75-80`: another form was found, details for the maintainer. It is typed input that stays `rejected=False` before and after the patch, so it is not a regression, and the spec does not claim to cover it. It is not described here because of the brief's disclosure rule and `SECURITY.md:27-32`.

## Attempted and not refuted

- **Red→green evidence:** reproduced. The base source with the new tests gives 20 failed, 492 passed; the patched tree gives 512 passed. All 20 failures are the `typed` half of `test_hidden_backticks_are_rejected_for_both_origins`. The remaining typed case (`echo hi >&3`) was already rejected for its redirect, as the brief says. It does not test the new rule, because its reason string is also present on the base.
- **Production path:** the tests call the public `classify` with real bashwalker output and no mocks. If a bashwalker bump renames a finding, the typed cases go red, so the string match at `src/nl_shell/gate/__init__.py:75-80` cannot fail silently.
- **Class changes:** none found. `reject` raises to `mutating`, as the old branch did (`src/nl_shell/gate/__init__.py:124-126`). In every probe that changed, only `rejected` changed, and only for typed input.
- **Other positions of the two findings:** three-level nesting, arithmetic, process substitution, `[[ … ]]`, arrays, `case`, function bodies, and a backtick inside `$(…)` in a here-document are all rejected for typed input.
- **Launcher scripts the gate does not assess:** `src/nl_shell/gate/__init__.py:268` skips the launcher's script when its line also defines a function or has any unparseable part. So the launcher with the nested form, followed by `; ls ?(a)`, stays `destructive` and not rejected for typed input. This is existing behaviour that skips every script rule alike (`sudo -S` beside a function definition gives the same), and §5 limits itself to text "the gate assesses in full". No change is needed in this diff.

<!-- pdca:leaf-complete -->
