# Adversarial review: issue 305

`L` is `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`, `FEED` is `forbidden stdin feed`.
The gate ran in a scratch venv with the pinned bashwalker and tree-sitter versions. The bash and dpkg checks
ran on Ubuntu 26.04.1 (bash 5.3.9, dpkg 1.23.7) with harmless stand-ins for `sudo` and `su`.

**Result: one confirmed break, in proof rule 4 (`dpkg`).** The red→green evidence holds.

## Findings

- NEEDS-HUMAN [human] — `targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:748`: **`dpkg` is
  listed as a command to which a name is only data, but it can run that name and pass the feed on.** dpkg takes
  a long option's value as a separate word, so `--pre-invoke su` runs `su` as a hook.
  - *Failing case:* typed `L <<< 'dpkg --configure -a --pre-invoke su'` gives `privileged`, `rejected=False`, no
    `FEED`. The same holds for `--pre-invoke sudo`, `--pre-invoke pkexec` and `dpkg --pre-invoke sudo -i x.deb`.
    A proposal is still rejected, but for the possible elevation, without `FEED`.
  - *Real behaviour:* I ran `dpkg --force-not-root --admindir=<scratch> --configure -a --pre-invoke su` from a
    script on stdin. The `su` stand-in reported the script file itself as its stdin. `--post-invoke` does the
    same. Real `su` or `sudo` was not run.
  - *Why it matters:* a typed script can offer text to an elevating command's stdin after an ordinary
    confirmation. That is the case the brief's invariant refuses. The direct form
    `dpkg --configure -a --pre-invoke su <<< y` is refused with `FEED`.
  - *Why [human]:* the brief itself lists `dpkg` without a condition, and `docs/design/specs/policy-gate/v1.md:250`
    repeats that as reviewed policy. The threat model's residual gaps do not mention it. Moving `dpkg` to
    `data_without_options` would break the pinned `dpkg -l sudo`. A narrower condition would keep that case, for
    example no rule 4 for `dpkg` when a word starts with `--` or is not literal. Add the failing case as a test.

- `docs/design/specs/policy-gate/v1.md:267` (minor, documentation): the examples of what ends trust in a script
  omit a backslash-newline, which the pinned walker also marks untrusted. So a script that only wraps a line,
  such as `which \⏎ sudo`, `apt install -y vim \⏎ sudo` or `xargs \⏎ sudo ls`, is now refused with `FEED`; on the
  base, typed input was not rejected. This fails closed and follows the brief's rule, but it is a common script
  shape and the accepted false positives at line 290 do not mention it.

- `.oss-scanner/threat_model.md:307` (pre-existing, for a tracking issue, not this diff): typed
  `L <<< 'PS4=x; sudo ls'` stays `destructive`, not rejected, and shows no elevation, although bash gives `sudo`
  the feed. The outer walk becomes untrusted, so the script is not read. With a leading space or as a `<<'EOF'`
  here-document the same script is read and refused. The base gives the same verdict, and the brief excludes text
  the gate does not read today.

## Attempted, could not refute

- **Red→green evidence.** Reproduced: 632 pass with the fix, 335 fail and 297 pass with the production files at
  the base. The tests call the public `classify`. The recorded "before" verdicts of all refused cases also match
  the base (328 checks), so the carried-forward finding about lost reasons is answered.
- **Full gate tests.** `pytest -k gate` passes here (6140). I did not re-run the whole suite; its log shows 7432 passed.
- **Feed escapes in nested scripts.** 10,000 random scripts combined wrappers, `find` actions, redirects and
  compound commands, and were also run in real bash. The feed reached the `sudo` stand-in in 2,065 of them, and
  the gate rejected every one. None got a lower class or lost a reason or rejection compared with the base. The
  data commands were in this mix, but not `dpkg --pre-invoke`.
- **B′ text.** 2,000 random texts gave 54 unrejected deliveries. The 39 printed all had a second expansion
  before the last word (`$E sudo ls $x`), a form that B′ does not read.
- **Carried-forward findings.** `find … {} + -exec sudo`, systemd `Environment=` properties and relative names for
  descriptors 0 to 2 are refused. Descriptor 4 (`cd /dev/fd; sudo ls 4<&0 <4`) is rejected by the redirect rules.
- **Name tricks.** `BASH_CMDS`, `hash -p`, `enable -f`, `set -a`, `set -k` and built-up variable names gave no
  usable proof. `exec -a env ls sudo ls` is not refused, but uutils ignores the changed name, so `sudo` does not
  start. `apt-get -o KEY= su` does not run `su`.
- **Not tested live:** `systemd-run`, `run0`, `machinectl` and `snap-confine`. I checked only their gate verdicts.

<!-- pdca:leaf-complete -->
