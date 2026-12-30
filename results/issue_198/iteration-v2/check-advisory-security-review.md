Attacker-reachable inputs touched: model-proposed command text, file names and paths in commands, hostile session state and environment, and selected-target policy contents.

- No finding — Checked allowlist shape matching, terminal and here-input handling, per-command raises and rejections, and missing or malformed policy. The tests cover hostile arguments, redirects, wrappers, and higher classes; the live resolver still returns `mutating` for every candidate.

<!-- pdca:leaf-complete -->
