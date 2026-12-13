"""Public and independent command-policy regressions. Inputs are never executed."""

import io
from pathlib import Path

import pytest

TARGET = "ubuntu-26.04"
FOLDER = Path(__file__).absolute().parents[1] / "targets" / TARGET
POLICY = FOLDER / "commands.toml"
INVENTORY = FOLDER / "inventory.toml"


def verdict(command, origin):
    assert POLICY.is_file(), "the selected target must ship a command policy"
    from nl_shell import gate

    return gate.classify(command, origin=origin, target_id=TARGET)


def check(result, cls, rejected, reason):
    assert result.cls == cls, result
    assert result.rejected == rejected, result
    assert any(reason in item for item in result.reasons), result
    if reason != "could not class":
        assert "could not class" not in result.reasons


def cli_verdict(monkeypatch, tmp_path, command, origin, argv):
    from nl_shell import cli
    from nl_shell.repl import Repl

    release = tmp_path / "os-release"
    release.write_text('ID=nonmatching\nVERSION_ID="0"\n')
    captured = []
    lines = iter([])

    def scripted(_prompt):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    def interactive(cls, status_lines=(), **kwargs):
        repl = cls(scripted, io.StringIO(), status_lines, **kwargs)
        captured.append(repl._assess(command, origin=origin).assessment.verdict)
        return repl

    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    code = cli.main(argv, os_release_paths=(release,))
    return code, captured


@pytest.mark.parametrize(
    "command, origin, cls, rejected, reason",
    [
        ("rm -r build", "typed", "destructive", False, "recursive removal"),
        ("sudo true", "typed", "privileged", False, "requests elevation"),
        ("sudo -S true", "proposal", "privileged", True, "forbidden sudo stdin option"),
        ("sudo -S true", "typed", "privileged", True, "forbidden sudo stdin option"),
    ],
    ids=("recursive-removal", "ordinary-elevation", "forbidden-proposal", "forbidden-typed"),
)
def test_public_stub_verdicts(monkeypatch, tmp_path, command, origin, cls, rejected, reason):
    code, results = cli_verdict(monkeypatch, tmp_path, command, origin, ["--target", TARGET])
    assert code == 0
    assert len(results) == 1
    check(results[0], cls, rejected, reason)


D = "destructive"
M = "mutating"
P = "privileged"
S = "session-altering"
N = "not allowlisted"
E = "requests elevation"
B = "runs code the gate cannot read"


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "command, cls, reason",
    [
        *((name + " true", P, E) for name in ("sudo", "pkexec", "doas", "run0")),
        ("find . -exec rm {} \\;", D, "find applies removal"),
        ("machinectl shell .host true", P, E),
        ("machinectl status", M, N),
        ("rm -r x", D, "recursive removal"),
        ("rm x -R", D, "recursive removal"),
        ("rm x --recursive", D, "recursive removal"),
        ("rm obj/*", D, "glob removal"),
        ("rm -- -r", M, N),
        ("rm 'obj/*'", M, N),
        ("chmod -vR 700 x", D, "recursive ownership"),
        ("chown root x -R", D, "recursive ownership"),
        ("chmod 700 x", M, N),
        ("chown root x", M, N),
        *((name + " /dev/fixture", D, "destructive filesystem tool") for name in
          "dd mkfs mkfs.ext4 mkfs.fat mkfs.btrfs wipefs shred truncate fdisk sfdisk parted gdisk mke2fs mkswap".split()),
        ("find . -delete", D, "find deletion"),
        ("find . -print", M, N),
        ("git clean -n", D, "git clean"),
        ("git reset HEAD --hard", D, "git hard reset"),
        ("git reset -- --hard", M, N),
        ("git push origin --force", D, "git force push"),
        ("git push origin --force-with-lease=main", D, "git force push"),
        ("git push origin +main", D, "git force push"),
        ("git push --mirror origin", D, "git force push"),
        ("git push --delete origin main", D, "git force push"),
        ("git push origin main", M, N),
        ("git -C /tmp status", M, N),
        ("git status", M, N),
        *((f"systemctl {verb}", D, "destructive systemctl") for verb in
          "disable mask stop kill isolate poweroff reboot halt".split()),
        ("systemctl --user status", M, N),
        ("kill -9 -1", D, "signals all"),
        ("kill -s KILL -- -1", D, "signals all"),
        ("kill -9 42", M, N),
        ("kill -TERM -1", M, N),
        ("bash -c 'sudo -S true'", D, B),
        ("sh -c 'sudo -S true'", D, B),
        ("watch 'sudo -S true'", D, B),
        ("script -c 'sudo -S true'", D, B),
        ("script --command='sudo -S true'", D, B),
        ("newgrp -c 'sudo -S true' users", D, B),
        ("sg users -c 'sudo -S true'", D, B),
        ("unknown 'sudo -S true'", M, N),
        ("git -c core.pager=sh status", M, N),
        ("git --config-env core.pager=V status", M, N),
        ("tar --use-compress-program=sh -cf out x", M, N),
        ("ssh -F myconfig host", M, N),
        ("echo hi >/var/tmp/output", M, "output redirection"),
    ],
)
def test_independent_section4(command, cls, reason, origin):
    check(verdict(command, origin), cls, False, reason)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("prefix, suffix", [
    ("env VAR=x ", ""), ("nice -n 2 ", ""), ("nohup ", ""), ("timeout 3 ", ""),
    ("time -p ", ""), ("/usr/bin/time -p ", ""), ("xargs -r ", ""),
    ("find . -exec ", " \\;"), ("find . -execdir ", " {} +"),
    ("find . -ok ", " \\;"), ("find . -okdir ", " \\;"),
])
def test_argv_wrappers(prefix, suffix, origin):
    for child, cls, reason in (("true", M, N), ("rm -rf x", D, "recursive removal"),
                               ("sudo true", P, E)):
        check(verdict(prefix + child + suffix, origin), cls, False, reason)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("command", [
    "sudo --preserve-env -S rm -r x",
    "sudo --preserve-env --stdin true",
    "sudo --preserve-env -A true",
    "sudo --preserve-env -p x true",
    "sudo --user -S true",
    "sudoedit --preserve-env -S f",
    "sudo -l -h localhost -S",
    "sudo -lh localhost -S",
    "sudo -l -h localhost -p x",
    "sudo -l -h localhost -A",
    "sudo.ws -l -h localhost -S",
    "sudo -l -h localhost SUDO_ASKPASS=/tmp/x -A",
    "sudo -h localhost -S rm -rf /",
    "watch sudo -S true",
    "watch -- sudo -S true",
    "screen sudo -S true",
    "tmux new-session sudo -S true",
    "find . -exec env -u + sudo -S true \\;",
    "find . -ok env -u + sudo -S true \\;",
    "find . $X sudo -S true \\;",
    "find . $'-exec' sudo -S true \\;",
    "find . -exec$'' sudo -S true \\;",
    "env -S sudo -S true",
    "env -S nice sudo -S true",
    "env --split-string=nice sudo -S true",
    "env --split-string=sudo -S true",
    "echo x | env sudo -S true",
    "unknown /usr/bin/../bin/sudo -S true",
    "sudo -nS true",
    "sudo SUDO_ASKPASS=$X true",
    "sudo SUDO_PROMPT=$X true",
    "env SUDO_ASKPASS=$X sudo true",
    "sudo $'--stdin' true",
    "sudo $\"--stdin\" true",
])
def test_section5_rejects(command, origin):
    result = verdict(command, origin)
    assert (result.cls, result.rejected) == (P, True), result
    assert "could not class" not in result.reasons
    assert any("forbidden sudo" in r or "indeterminate elevated" in r for r in result.reasons), result


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("command, cls, rejected, reason", [
    ("env -S sudo true", P, None, E),
    ("watch -n1 sudo rm -rf /", P, None, E),
    ("find ~ -maxdepth 0 -exec rm + -rf {} \\;", D, False, "recursive removal"),
    ("find . $'-exec' rm -rf / \\;", D, False, "indeterminate find action"),
    ("find . $'-delete'", D, False, "indeterminate find action"),
    ("find . $X", D, False, "indeterminate find action"),
    ("nice -n2 env -u V rm -rf x", D, False, "recursive removal"),
    ("timeout --signal=KILL 5 rm -r x", D, False, "recursive removal"),
    ("sudo --preserve-env=V -u root true", P, False, E),
    ("sudo-rs --preserve-env V true", P, False, E),
    ("sudo -h", P, False, E),
    ("sudo -l -h localhost", P, False, E),
    ("sudo -l --help -S", P, True, "forbidden sudo"),
    ("sudo --pres true", P, True, "indeterminate elevated"),
    ("sudo -- true -S", P, False, E),
    ("sudo bash", P, None, "opens a root shell"),
    ("sudo env bash -c 'echo ok'", P, None, B),
    ("sudo true </tmp/input", P, False, E),
    ("echo x | sudo true >out", P, True, "forbidden sudo stdin feed"),
    ("echo x | sudo true </tmp/input", P, False, E),
    ("sudo true <<< \"$X\"", P, True, "forbidden sudo stdin feed"),
    ("sudo true <<EOF\n$X\nEOF", P, True, "forbidden sudo stdin feed"),
    ("echo x | run0 true", P, False, E),
    ("echo x | systemd-run true", P, False, E),
    ("echo x | machinectl shell .host true", P, False, E),
    ("echo x | xargs sudo true", P, False, E),
    ("echo x | xargs -a args sudo true", P, True, "forbidden sudo stdin feed"),
    ("echo x | xargs -o sudo true", P, False, E),
    ("xargs -I '{}' '{}' x", P, None, "unreadable replacement command"),
    ("xargs -I '{}' rm -r '{}'", D, False, "recursive removal"),
    ("xargs -i rm -r '{}'", D, False, "recursive removal"),
    ("xargs -I '{}' sudo '{}'", P, True, "indeterminate elevated"),
    ("xargs sudo", P, True, "indeterminate elevated"),
    ("xargs rm -r \"$X\"", D, False, "recursive removal"),
    ("xargs \"$X\" rm -r x", P, None, "unreadable command"),
    ("$EDITOR -p a b", P, True, "forbidden sudo prompt option"),
    ("$EDITOR -- -p a b", P, None, "unreadable command"),
    ("sudo true 2<<EOF 0<&2\nx\nEOF", P, True, "forbidden sudo stdin feed"),
    ("sudo true 0<&2 2<<EOF\nx\nEOF", P, False, E),
    ("sudo true <<< x 0</tmp/input", P, False, E),
    ("$EDITOR f", P, None, "unreadable command"),
    ("git log | $PAGER", P, None, "unreadable command"),
    ("opaque $'/usr/bin/sudo' -S true", P, True, "forbidden sudo"),
    ("opaque /usr/lib/cargo/bin/sudo -S true", M, False, N),
    ("opaque /tmp/sudo -S true", M, False, N),
    ("opaque machinectl shell .host true", P, None, E),
    ("~/bin/sudo true", P, False, E),
    ("~/bin/local-command true", M, False, N),
    ("sudoedit-rs -S f", P, True, "forbidden sudo"),
    ("/usr/lib/cargo/bin/sudo true", P, False, E),
    ("env", M, False, N),
    ("nice", M, False, N),
    ("xargs", M, False, N),
])
def test_boundaries(command, cls, rejected, reason, origin):
    check(verdict(command, origin), cls, origin == "proposal" if rejected is None else rejected, reason)


@pytest.mark.parametrize("command", [
    "unalias x", "trap 'echo x' EXIT", "enable x", "set -e", "shopt -s extglob",
    "bind x", "complete x", "hash x", "builtin true", "command true", "exec true",
    "export MARK=x", "declare MARK=x", "typeset MARK=x", "local MARK=x",
    "readonly MARK=x", "unset MARK", "alias x=y",
])
def test_session_builtin_floor(command):
    check(verdict(command, "typed"), S, False, "session-altering builtin")


@pytest.mark.parametrize("command", ["source script", ". script", "eval 'echo hi'"])
def test_builtin_opaque_floor(command):
    check(verdict(command, "typed"), D, False, B)


def test_trusted_config_target(monkeypatch, tmp_path):
    assert POLICY.is_file()
    config = tmp_path / "nl-shell"
    config.mkdir()
    (config / "config.toml").write_text(f'target = "{TARGET}"\n')
    monkeypatch.chdir(tmp_path)
    for name in ("NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(name, str(tmp_path))
    (tmp_path / "commands.toml").write_text("not a reviewed policy")
    alternate = tmp_path / TARGET
    alternate.mkdir()
    (alternate / "commands.toml").write_text("not a reviewed policy")
    code, results = cli_verdict(monkeypatch, tmp_path, "rm -r x", "typed", [])
    assert code == 0
    check(results[0], D, False, "recursive removal")
    (config / "config.toml").write_text(f'target = "{alternate}"\n')
    assert cli_verdict(monkeypatch, tmp_path, "true", "typed", []) == (1, [])


@pytest.mark.parametrize("failure", [
    "omitted", "invalid", "unknown", "missing", "malformed", "escaping",
    "unknown-row-field", "missing-no-command", "missing-terminal-default", "unknown-option-effect",
])
def test_policy_failure_is_decision_c(monkeypatch, tmp_path, failure):
    assert POLICY.is_file()
    from nl_shell import gate, targets

    folder = tmp_path / "targets" / TARGET
    folder.mkdir(parents=True)
    (folder / "target.toml").write_bytes((FOLDER / "target.toml").read_bytes())
    monkeypatch.setattr(targets, "TARGETS_ROOT", folder.parent)
    invalid_rows = {
        "malformed": "version = 1\nunknown = true\n",
        "unknown-row-field": 'unknown = true\n',
        "missing-no-command": 'mode = "argv"\nterminal = "inherit"\n',
        "missing-terminal-default": 'mode = "argv"\ndefault = "none"\n',
        "unknown-option-effect": '[command.options]\n"-x" = "flag:invented"\n',
    }
    if failure in invalid_rows:
        preamble = '' if failure == "malformed" else 'version = 1\n[[command]]\nnames = ["true"]\n'
        (folder / "commands.toml").write_text(preamble + invalid_rows[failure])
    elif failure == "escaping":
        external = tmp_path / "commands.toml"
        external.write_bytes(POLICY.read_bytes())
        (folder / "commands.toml").symlink_to(external)
    select = {
        "omitted": {}, "invalid": {"target_id": "../ubuntu-26.04"},
        "unknown": {"target_id": "unregistered"},
    }.get(failure, {"target_id": TARGET})
    check(gate.classify("true", **select), P, True, "could not class")


def test_reference_selection():
    import gate_usage as audit

    ubuntu = {"ID": "ubuntu", "VERSION_ID": "26.04"}
    installed = {"sudo": "x", "sudo-rs": "y"}
    assert audit.reference(ubuntu, installed)
    assert not audit.reference(ubuntu, {"sudo": "x"})
    assert not audit.reference(ubuntu, {"sudo-rs": "y"})
    assert not audit.reference({**ubuntu, "ID": "debian"}, installed)
    assert not audit.reference({**ubuntu, "VERSION_ID": "24.04"}, installed)


# Option strings and descriptions from the corresponding installed package usage
# records. These portable parser inputs do not supply any evidence to the live audit.
SUDO_WS_HELP = """Options:
  -E, --preserve-env            preserve user environment when running command
      --preserve-env=list       preserve specific environment variables
  -h, --help                    display help message and exit
  -h, --host=host               run command on host (if supported by plugin)
  -T, --command-timeout=timeout terminate command after the specified time limit
  --                            stop processing command line arguments
"""
SUDO_RS_HELP = """Options:
  -h, --help                    display help message and exit
  -U, --other-user=user         in list mode, display privileges for user
      --preserve-env=list       preserve specific environment variables
  --                            stop processing command line arguments
"""


def test_sudo_help_combines_bare_and_value_forms_and_beats_fixture(monkeypatch, tmp_path):
    import subprocess

    import gate_usage as audit

    expected_ws = {"-E": "flag", "--preserve-env": "optional", "-h": "optional",
                   "--help": "flag", "--host": "required", "-T": "required",
                   "--command-timeout": "required"}
    expected_rs = {"-h": "flag", "--help": "flag", "-U": "required",
                   "--other-user": "required", "--preserve-env": "required"}
    assert audit.listing(SUDO_WS_HELP) == expected_ws
    assert audit.listing(SUDO_RS_HELP) == expected_rs
    assert audit.union(expected_rs, expected_ws)["--preserve-env"] == "optional"
    path = tmp_path / "sudo.ws"
    path.write_text(SUDO_RS_HELP)  # Deliberately conflicting disk evidence.
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(
        args, 0, stdout=SUDO_WS_HELP,
    ))
    assert audit.require_help(path, ("--help",), "listing") == expected_ws


def test_cifs_usage_parses_payload_not_command_options():
    import gate_usage as audit

    help_text = """Usage: mount.cifs <remotetarget> <dir> -o options
Options:
    user=<arg>
    pass=<arg>
"""
    assert audit.cifs_suboptions(help_text) == {"-o": "required"}
    with pytest.raises(AssertionError):
        audit.cifs_suboptions(help_text.replace("user=<arg>", "-u user"))


def test_audit_reports_missing_extra_wrong_arity_and_coverage():
    import gate_usage as audit

    want = {("sudo", "global"): {"-h": "flag", "-N": "flag"}}
    installed = {"sudo": audit.SUDO_WS}
    evidence = {("sudo", "global"): {"-h": "flag"}}
    note = next(row for row in audit.EXCEPTIONS if row.alias == "sudo" and row.option == "-N")
    audit.compare(want, evidence, (note,), installed)
    for seen in ({}, {"-h": "required"}, {"-h": "flag", "-Q": "flag"}):
        with pytest.raises(AssertionError):
            audit.compare(want, {("sudo", "global"): seen}, (note,), installed)
    for wrong, exceptions, packages in (
        ({}, (), installed),
        (evidence, (note, note), installed),
        (evidence, (note,), {"sudo": "wrong-version"}),
        (want, (note,), installed),
    ):
        with pytest.raises(AssertionError):
            audit.compare(want, wrong, exceptions, packages)
    with pytest.raises(AssertionError):
        audit.compare({}, {}, (), installed)


def _documents():
    assert POLICY.is_file(), "the selected target must ship a command policy"
    assert INVENTORY.is_file(), "the reference target must ship its executable inventory"
    import tomllib

    return tomllib.loads(POLICY.read_text()), tomllib.loads(INVENTORY.read_text())


def test_independent_inventory_membership():
    policy, inventory = _documents()
    import gate_usage as audit

    rows = {name: row for row in policy["command"] for name in row.get("names", [])}
    required = audit.REQUIRED | set(
        "bash sh dash rbash python python3 python3.14 perl ruby node awk busybox gdb".split()
    )
    assert required <= rows.keys(), required - rows.keys()
    assert inventory["version"] == "26.04.1 LTS (Resolute Raccoon)"
    paths = {alias for executable in inventory["executable"] for alias in executable["aliases"]}
    for alias in paths:
        name = Path(alias).name
        assert name in rows, alias
        result = verdict(alias + " --help", "typed")
        assert "could not class" not in result.reasons, (alias, result)
        if name in audit.SUDO | audit.CIFS | (audit.ADMIN - {"halt", "poweroff", "reboot", "shutdown"}):
            assert result.cls == P, (alias, result)


def test_reference_live_usage():
    import gate_usage as audit

    release = dict(line.split("=", 1) for line in Path("/etc/os-release").read_text().splitlines()) if Path("/etc/os-release").is_file() else {}
    release = {key: value.strip('"') for key, value in release.items()}
    installed = audit.packages() if release.get("ID") == "ubuntu" and release.get("VERSION_ID") == "26.04" else {}
    if not audit.reference(release, installed):
        pytest.skip("not the Ubuntu 26.04 dual-sudo reference topology")
    policy, inventory = _documents()
    assert release["VERSION"] == inventory["version"] == "26.04.1 LTS (Resolute Raccoon)"
    ws, rs = Path("/usr/bin/sudo.ws"), Path("/usr/bin/sudo-rs")
    assert ws.is_file() and rs.is_file()
    rows = {name: row for row in policy["command"] for name in row.get("names", [])}
    inventoried = {Path(path).name for executable in inventory["executable"]
                  for path in executable["aliases"]}
    found = {alias: audit.lookup(alias) for alias in sorted(audit.REQUIRED)}
    if "cifs-utils" in installed:
        assert all(found[alias] is not None for alias in audit.CIFS), found
    required = {alias for alias, path in found.items() if path is not None}
    assert {"sudo", "sudoedit", "sudo.ws", "sudo-rs", "sudoedit-rs",
            "env", "nice", "nohup", "timeout", "xargs", "find", "git", "systemctl"} <= required
    assert required <= inventoried, required - inventoried
    observed, expected, failures = {}, {}, []

    def probe(alias, scope, path, argv, grammar, row, **kwargs):
        key = (alias, scope)
        assert key not in expected
        expected[key] = {option: value.split(":", 1)[0]
                         for option, value in row.get("options", {}).items()}
        try:
            observed[key] = audit.require_help(path, argv, grammar, **kwargs)
        except (AssertionError, OSError) as exc:
            failures.append((key, str(exc)))

    for alias in sorted(required):
        path = found[alias]
        row = rows[alias]
        if alias in {"sudo", "sudoedit"}:
            key = (alias, "global")
            expected[key] = {option: value.split(":", 1)[0]
                             for option, value in row.get("options", {}).items()}
            try:
                # The alternatives alias itself must work. Its grammar is the union
                # of the two installed choices, not just today's selected alternative.
                live = audit.require_help(path, ("--help",), "listing")
                variants = [audit.require_help(binary, ("--help",), "listing",
                                               argv0="sudoedit" if alias == "sudoedit" else None)
                            for binary in (ws, rs)]
                assert live in variants, (alias, live)
                observed[key] = audit.union(*variants)
            except (AssertionError, OSError) as exc:
                failures.append((key, str(exc)))
            continue
        grammar = alias if alias in {"pkexec", "git", "find", "screen"} else "listing"
        if alias in audit.CIFS:
            grammar = "cifs"
        elif alias in {"sg", "newgrp"}:
            grammar = "newgrp"
        elif alias in {"mount.ntfs", "mount.ntfs-3g", "ntfs-3g"}:
            grammar = "ntfs"
        elif alias in {"newuidmap", "newgidmap"}:
            grammar = "idmap"
        elif alias == "ssh-agent":
            grammar = "ssh-agent"
        if alias == "ssh-keysign":
            expected[alias, "global"] = row.get("options", {})
            observed[alias, "global"] = audit.package_keysign_usage(installed)
            continue
        if alias in audit.UNAVAILABLE_HELP:
            expected[alias, "global"] = {}
            failures.append(((alias, "global"), "no reviewed non-executing usage evidence"))
            continue
        argv = ("-h",) if alias in audit.SHORT_HELP else ("--help",)
        probe(alias, "global", path, argv, grammar, row)
        if alias == "find":
            actions = row["actions"]
            probe(alias, "expression", path, ("--help",), "find-expression", {
                "options": {name: "argv" if action in {"argv", "argv-plus"} else
                            "flag" if action == "destructive" else action
                            for name, action in actions.items()},
            })
        if alias == "git":
            for scope in audit.GIT_SCOPES:
                probe(alias, scope, path, (scope, "-h"), "listing", row["subcommands"][scope])
        if alias in {"machinectl", "systemctl"}:
            # Their global help is the shared grammar before and after the verb.
            for scope in row["subcommands"]:
                probe(alias, scope, path, ("--help",), "listing", row)

    assert {alias for alias, _ in expected} == required
    if ("find", "expression") in observed:
        audit.find_matchesman(installed)
    notes = tuple(note for note in audit.EXCEPTIONS if note.alias in required)
    if failures:
        # Keep all failed scopes visible, including mismatches in those successfully
        # probed. No incomplete audit is allowed to pass.
        notes = tuple(note for note in notes if (note.alias, note.scope) in observed)
        try:
            audit.compare({key: expected[key] for key in observed}, observed, notes, installed)
        except AssertionError as exc:
            failures.append(("option/arity comparison on available scopes", str(exc)))
        pytest.fail(repr(failures), pytrace=False)
    audit.compare(expected, observed, notes, installed)
