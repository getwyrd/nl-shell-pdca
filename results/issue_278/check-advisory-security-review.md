# Security review — issue 278 / triage-prompt-threat-model-severity

**Attacker-reachable inputs touched: none.** None of the inputs the threat model lists as untrusted (`.oss-scanner/threat_model.md:61-106`: command output, file names, env vars, session state, model output, history, reader output, model socket, install artifacts, training data, dev teacher) reaches the changed lines. The patch edits a repo-owned, maintainer-controlled classifier prompt (`.github/triage/prompt.md:23-57`) and appends an offline test (`.github/triage/test_triage_priority.py:630-688`) that reads two checked-in files. Neither ships in nl-shell or runs on the user's machine.

What I checked:

- **Issue text going into the triage bot.** Anyone can file an issue, so the issue text is attacker-written, even though the threat model does not list it. The patch leaves its handling as it was. The text still arrives inside `<issue>` tags and the prompt says to treat it as data (`.github/triage/prompt.md:5`). `run_classify` still loads the prompt from `HERE / "prompt.md"` (`.github/triage/triage_priority.py:627`), and the code still computes the priority, not the model (`triage_priority.py:16`).
- **Could a reporter steer severity through the new section?** An issue author can describe a leak in the wording of a Medium item ("reaches the state block … despite the filter") to get `sev:minor` where the old prompt gave `sev:critical`. This is the rule the brief and ADR-0026 §1 intend, not a hole. The reporter can only lower the label on their own issue, maintainers can still override, and the general `critical` line still keeps "or a secret leaks" for leaks the threat model doesn't rate (`prompt.md:18`, pinned by `test_general_critical_severity_still_covers_secret_leaks`). No finding.
- **Undisclosed vulnerabilities.** The `vulnerability_report` suppression of public reasons (`prompt.md:97`, `triage_priority.py:407`) is unchanged. The new section adds no text that would make the bot quote or post report details. No finding.
- **Could the prompt drift from the threat model?** The new test parses `## How we rate severity` (`threat_model.md:373-406`) and checks that every rated item appears in the prompt under its mapped level. A later threat-model edit that isn't carried into the prompt fails the suite, and that closes the gap the brief describes. The items in `prompt.md:29-57` match `threat_model.md:379-406` word for word. The T3 log shows the suite green (1505 passed, 1 skipped). No finding.
- **The test itself.** It does only file reads under the repo (`tp.HERE`, `tp.HERE.parents[1]`): no subprocess, no network, no paths taken from input. No finding.
- **T2 gate:** "no security-relevant path touched". That matches my reading: the patch changes no runtime gate, classifier or confirm code.

**No security findings.** The patch changes no nl-shell runtime behaviour and does not weaken how the triage bot handles issue text from the public.

<!-- pdca:leaf-complete -->
