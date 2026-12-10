## Summary
**User impact:** Security reports filed against nl-shell can get the wrong
priority label from the automated triager. For example, a report that
secrets from the environment reach the session log is rated minor in our
threat model, but the bot marked it critical. Maintainers then see
inflated priorities, and the bot and a human disagree on the same report.

This PR gives the triager the threat model's severity levels, and the rule
for when to use them, so it can follow the rule ADR-0026 states.

Reported in [#278](https://github.com/getwyrd/nl-shell/issues/278).

## What to look at
The triager reads one instruction file. It now has a short section listing
the threat model's Critical / High / Medium / Low items and the label for
each. Those levels win when the model flags the issue as security and the
threat model rates the case. In all other cases the general scale applies
as before, and a secret leak the threat model does not rate is still
critical. A new test keeps the list in step with the threat model.

To try it: run `python3 -I -m unittest discover -s .github/triage -v`.
Then delete an item from the new section, or move it to another level, and
rerun to see the test fail.

## Root cause
The classifier's only policy input is `.github/triage/prompt.md`
(`run_classify` reads it, `classify_issue` sends it as the system prompt).
That file had the general severity scale only, with "or a secret leaks" on
`critical`, so the threat model's severity ratings never reached the bot.

## Fix
- `.github/triage/prompt.md`: new "Threat-model severity" section after the
  general scale. It copies the 21 rated items verbatim under their levels
  and maps them to `sev:critical|major|minor|trivial`. It tells the model to
  return the value after `sev:`. It applies only when `security` is true and
  the threat model rates the case. The general `critical` line is unchanged.
- `.github/triage/test_triage_priority.py`: `SecuritySeverityPrompt` tests.

Out of scope: threat-model ratings, ADR-0026, and the priority computation
in `triage_priority.py`.

## Verification
- **Claim:** the prompt lists every threat-model rated item under the level
  the threat model gives it, with its `sev:*` mapping.
- **Checked:** `.oss-scanner/threat_model.md:373-406` (source of the items)
  and `docs/design/adr/0026-issue-priority-scheme.md:53-56` (mapping) on the
  target branch.
- **Test:** `test_prompt_rates_every_threat_model_item_at_its_mapped_level`
  in `.github/triage/test_triage_priority.py` fails before the change
  (section missing) and passes after.
- **Claim:** precedence is tied to the `security` flag and to cases the
  threat model rates.
- **Checked:** the flag is defined in `.github/triage/prompt.md:46-50`.
- **Test:** `test_threat_model_takes_precedence_only_for_flagged_rated_cases`
  fails before, passes after.
- **Claim:** the general `critical` line still covers a secret leak, so
  unrated leaks keep a level.
- **Checked:** `.github/triage/prompt.md:18`.
- **Test:** `test_general_critical_severity_still_covers_secret_leaks`
  (passes before and after, guarding against removal). Removing "or a
  secret leaks" makes it fail.
- Full suite: 73 tests, `OK` after; 2 failures before.
- Not covered: how the model labels live issues, which cannot be tested
  offline.

Fixes #278
