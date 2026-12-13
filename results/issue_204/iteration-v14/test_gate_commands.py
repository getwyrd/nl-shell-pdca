"""Public command-layer regression and mandatory reference-host usage audit.

Only the safe, fixed metadata calls in gate_help_audit go to subprocesses.
The command cases here are exclusively classifier inputs.
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path

import pytest

import gate_help_audit as audit
from nl_shell.gate import classify, parse

TARGET = Path(__file__).resolve().parents[1] / "targets" / "ubuntu-26.04"
BASELINE = set(
    "sudo sudo.ws sudo-rs sudoedit-rs su su-rs pkexec passwd chsh crontab mount "
    "sh bash rbash dash screen python3 perl busybox gdb".split()
)


def verdict(command, origin, cls, rejected, *reasons, floor=False):
    result = classify(command, origin=origin)
    assert "could not class" not in result.reasons, (command, result)
    if floor:
        assert parse.RANK[result.cls] >= parse.RANK[cls], (command, result)
    else:
        assert result.cls == cls, (command, result)
    assert result.rejected == rejected, (command, result)
    for reason in reasons:
        assert any(reason in item for item in result.reasons), (command, reason, result)


@pytest.mark.parametrize(
    ("command", "origin", "cls", "rejected", "reasons"),
    [
        ("rm -r build", "typed", "destructive", False, ("recursive removal",)),
        ("sudo true", "typed", "privileged", False, ("elevation",)),
        ("sudo -S true", "proposal", "privileged", True, ("forbidden sudo stdin option",)),
        ("sudo -S true", "typed", "privileged", True, ("forbidden sudo stdin option",)),
        ("unalias ll", "typed", "session-altering", False, ("builtin floor",)),
        ("sudo-rs -i", "proposal", "privileged", True, ("elevation", "shell opening")),
        ("env - sudo -i", "proposal", "privileged", True, ("elevation", "shell opening")),
        ("sudo chroot /", "proposal", "privileged", True, ("elevation", "shell opening")),
        ("sudo --pdca-undeclared true", "proposal", "privileged", True,
         ("option the gate does not know",)),
        ("git status", "typed", "mutating", False, ("not allowlisted",)),
        ("foo 'ordinary prose'", "typed", "mutating", False, ("not allowlisted",)),
        ("foo shred", "typed", "destructive", False, ("conservative destructive command",)),
        ("sudo nice $x true", "proposal", "privileged", True, ("unreadable inner argv",)),
        ("sudo env $x true", "proposal", "privileged", True, ("unreadable inner argv",)),
        ("sudo nice --pdca-undeclared true", "proposal", "privileged", True,
         ("undeclared inner option",)),
        ("sudo nice true", "proposal", "privileged", False, ("elevation",)),
        ("$runner true", "proposal", "privileged", True, ("unreadable command word",)),
        ("$runner -S true", "typed", "privileged", True, ("forbidden sudo stdin option",)),
        ("~/bin/sudo true </dev/null", "typed", "privileged", False, ("elevation",)),
        ("sudo.ws -h localhost -S true", "typed", "privileged", True, ("forbidden sudo stdin option",)),
        ("sudo.ws --st true", "typed", "privileged", True, ("forbidden sudo stdin option",)),
        ("sudo-rs -kh", "typed", "privileged", False, ("elevation",)),
        ("sudo --preserve-env=LANG true", "typed", "privileged", False, ("elevation",)),
        ("sudo -kSp'example' true", "typed", "privileged", True, ("forbidden sudo stdin option",)),
        ("printf a | xargs -a args.txt sudo true", "typed", "privileged", True, ("stdin feed",)),
        ("printf a | xargs sudo true", "typed", "privileged", False, ("elevation",)),
        ("xargs -I% sudo % true", "proposal", "privileged", True, ("runtime substitution",)),
        ("git push origin +main:main", "typed", "destructive", False, ("forced update",)),
        ("git push origin :topic", "typed", "destructive", False, ("ref deletion",)),
        ("git push origin main:main", "typed", "mutating", False, ("not allowlisted",)),
        ("git push --repo=origin +main:main", "typed", "destructive", False, ("forced update",)),
        ("kill -9 -1", "typed", "destructive", False, ("SIGKILL to all processes",)),
        ("git bisect run true", "typed", "mutating", False, ("not allowlisted",)),
        ("git bisect run sudo true", "proposal", "privileged", True, ("conservative elevation",)),
        ("env SUDO_PROMPT=hi sudo true", "typed", "privileged", True, ("SUDO_PROMPT",)),
        ("env SUDO_ASKPASS=hi nice sudo true", "typed", "privileged", True, ("SUDO_ASKPASS",)),
        ("sudo -i", "typed", "privileged", False, ("shell opening",)),
        ("sudo opaque runner --unreviewed", "proposal", "privileged", True, ("undeclared inner option",)),
        ("sudo opaque runner bash", "proposal", "privileged", True, ("possible elevated shell opening",)),
        ("printf a | sudo true >out", "typed", "privileged", True, ("stdin feed",)),
        ("sudo true >/dev/null", "typed", "privileged", False, ("elevation",)),
        ("sudo true <<<supplied", "typed", "privileged", True, ("stdin feed",)),
        ("sudo true <<EOF\nsupplied\nEOF", "typed", "privileged", True, ("stdin feed",)),
        ("printf a | sudo true 2<&0 0<&2", "typed", "privileged", True, ("stdin feed",)),
        ("printf a | sudo true 2<&0 0</dev/stderr", "typed", "privileged", True, ("stdin feed",)),
        ("printf a | sudo true 0<&2 2<&0", "typed", "privileged", False, ("elevation",)),
        ("printf a | sudo true </dev/stdin", "typed", "privileged", True, ("stdin feed",)),
        ("printf a | sudo true </dev/null", "typed", "privileged", False, ("elevation",)),
        ("printf a | run0 --pipe true", "typed", "privileged", False, ("elevation",)),
        ("printf a | systemd-run --pipe sudo true", "typed", "privileged", True, ("stdin feed",)),
        ("printf a | systemd-run --pipe true", "typed", "privileged", False, ("elevation",)),
        ("printf a | machinectl shell .host true", "typed", "privileged", False, ("elevation",)),
    ],
)
def test_public_command_verdict(command, origin, cls, rejected, reasons):
    verdict(command, origin, cls, rejected, *reasons)


@pytest.mark.parametrize("command", ["foo sudo x", r"foo $'\x73udo'", r"foo $'sudo\0ignored'"])
def test_decision_a_opaque_arguments(command):
    word = parse.shell_layer(command).invocations[0].words[1]
    if "$'" in command:
        assert word.text == "sudo" and not word.literal
        assert any(part.quoting == "ansi-c" for part in word.parts)
    for origin in ("typed", "proposal"):
        verdict(command, origin, "privileged", origin == "proposal", "conservative elevation")


def test_decision_b_literal_text_placeholder_for_205():
    verdict("bash -c 'true'", "typed", "destructive", False, "runs code the gate cannot read", floor=True)
    verdict("bash -c 'sudo -S true'", "typed", "destructive", False, "runs code the gate cannot read")


def test_decision_b_file_is_persistent():
    verdict("bash script.sh", "typed", "destructive", False, "runs code the gate cannot read", floor=True)


@pytest.mark.parametrize("name, flags", [("systemd-run", "--pty"), ("run0", "--pty")])
def test_systemd_property_only_uses_key(name, flags):
    command = f"{name} {flags} --property=ExecStartPre=/usr/bin/true /usr/bin/true"
    verdict(command, "proposal", "privileged", True, "elevated opaque code with terminal access")
    control = command.replace("ExecStartPre=/usr/bin/true", "Description=demo")
    verdict(control, "proposal", "privileged", False, "elevation")
    assert "runs code the gate cannot read" not in classify(control, origin="proposal").reasons


@pytest.mark.parametrize("expression", ["rm + -r '{}' +", r"rm -r build \;"])
def test_find_inner_boundary(expression):
    command = "find . -exec " + expression
    verdict(command, "typed", "destructive", False, "recursive removal")
    assert (TARGET / "commands.toml").is_file(), "required command policy is missing"
    from nl_shell.gate import command_table, rules

    args = parse.shell_layer(command).invocations[0].words[1:]
    found = rules._scan(args, command_table.load()["find"]).children
    expected = ["rm", "+", "-r", "{}"] if expression.endswith("+") else ["rm", "-r", "build"]
    assert [[w.text for w in argv] for argv in found] == [expected]
    assert all(w.literal for argv in found for w in argv)


@pytest.mark.parametrize("state", ["missing", "malformed", "escaped", "invalid", "not a file"])
def test_decision_c_at_trusted_root(monkeypatch, tmp_path, state):
    assert (TARGET / "commands.toml").is_file(), "required command policy is missing"
    from nl_shell.gate import command_table

    trusted = tmp_path / "trusted"
    target = trusted / TARGET.name
    target.mkdir(parents=True)
    path = target / "commands.toml"
    if state == "malformed":
        path.write_text("[[")
    elif state == "invalid":
        path.write_text('version = 1\n[groups]\n[rows.bad]\nnames = ["x"]\nchild = -1\n')
    elif state == "escaped":
        path.symlink_to(TARGET / "commands.toml")
    elif state == "not a file":
        path.mkdir()
    monkeypatch.setattr(command_table, "TRUSTED_ROOT", trusted)
    result = classify("true")
    assert result.cls == "privileged" and result.rejected
    assert "could not class" in result.reasons


def test_cwd_and_environment_do_not_select_policy(monkeypatch, tmp_path):
    (tmp_path / "commands.toml").write_text("intentionally invalid")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NL_SHELL_TARGET", "untrusted")
    monkeypatch.setenv("NL_SHELL_TARGETS_ROOT", str(tmp_path))
    verdict("sudo true", "typed", "privileged", False, "elevation")


WRAPPERS = {
    "sudo.ws": "sudo.ws {}", "sudo": "sudo {}", "sudo-rs": "sudo-rs {}",
    "pkexec": "pkexec {}", "doas": "doas {}", "env": "env A=1 {}", "gnuenv": "gnuenv A=1 {}",
    "nice": "nice {}", "gnunice": "gnunice {}", "nohup": "nohup {}", "gnunohup": "gnunohup {}",
    "timeout": "timeout 1 {}", "gnutimeout": "gnutimeout 1 {}", "time": "/usr/bin/time {}",
    "@time_reserved": "time {}", "unshare": "unshare {}", "chroot": "chroot / {}",
    "gnuchroot": "gnuchroot / {}", "watch": "watch -x {}", "xargs": "xargs {}",
    "find": r"find . -exec {} \;", "systemd-run": "systemd-run {}", "run0": "run0 {}",
    "machinectl": "machinectl shell .host {}", "screen": "screen {}", "ssh-agent": "ssh-agent {}",
    "command": "command {}", "builtin": "builtin {}", "exec": "exec {}",
}


def test_inventory_and_wrapper_manifest():
    assert (TARGET / "inventory.toml").is_file()
    assert (TARGET / "commands.toml").is_file(), "required command policy is missing"
    from nl_shell.gate import command_table

    rows = command_table.load()
    inventory = tomllib.loads((TARGET / "inventory.toml").read_text())
    assert BASELINE <= inventory["names"].keys() <= rows.keys()
    assert inventory["optional"].keys() <= rows.keys()
    declared = {name for name, row in rows.items() if (
        row.child is not None
        or any(opt.arity == "child" for opt in row.options.values())
        or any(child.child is not None for child in row.subcommands.values())
    )}
    assert declared == WRAPPERS.keys()


@pytest.mark.parametrize("pattern", WRAPPERS.values(), ids=WRAPPERS.keys())
def test_each_wrapper_carries_inner_destructive_and_rejection(pattern):
    # The Bash 'builtin' dispatcher can only reach actual builtins.
    if pattern.startswith("builtin "):
        destructive = pattern.format("eval 'true'")
        reason = "runs code the gate cannot read"
    else:
        destructive = pattern.format("rm -r build")
        reason = "recursive removal"
    result = classify(destructive)
    assert parse.RANK[result.cls] >= parse.RANK["destructive"] and reason in result.reasons
    result = classify("sudo " + pattern.format("eval 'true'"), origin="proposal")
    assert result.cls == "privileged" and result.rejected
    assert "could not class" not in result.reasons
    assert any("opaque code" in reason for reason in result.reasons)


def test_undeclared_options_per_reviewed_scope():
    assert (TARGET / "commands.toml").is_file(), "required command policy is missing"
    from nl_shell.gate import command_table

    for name, row in command_table.load().items():
        prefixes = (name if name != "@time_reserved" else "time",)
        prefixes += tuple(f"{name} {subcommand}" for subcommand in row.subcommands)
        for prefix in prefixes:
            command = prefix + " --pdca-not-registered"
            result = classify(command, origin="proposal")
            assert "could not class" not in result.reasons, (prefix, result)
            assert parse.RANK[result.cls] >= parse.RANK["destructive"], (prefix, result)
            assert any("option the gate does not know" in reason for reason in result.reasons), (
                prefix, result
            )
            if result.cls == "privileged":
                assert result.rejected, (prefix, result)


def test_arity_normalization_and_two_way_mismatches():
    advertised = audit.usage(
        "  --preserve-env   pass variables\n"
        "  --preserve-env[=LIST]  pass selected variables\n"
        "  -s, --signal <SIGNAL>   select signal\n"
        "  --other=VALUE   another required value\n"
    )
    assert advertised["--preserve-env"] == {"", "attached"}
    assert advertised["-s"] == advertised["--signal"] == advertised["--other"] == {
        "attached", "separate"
    }
    assert audit.compare("sudo", "command", {"--signal": "flag", "--extra": "flag"},
                         {"--signal": advertised["--signal"], "-s": advertised["-s"]}) == [
        "sudo/command -s: advertised but undeclared",
        "sudo/command --extra: declared but absent from usage",
        "sudo/command --signal: arity flag != ['attached', 'separate']",
    ]
    assert not audit.compare(
        "sudo", "command", {"--preserve-env": "optional"}, {"--preserve-env": {"", "attached"}}
    )
    assert audit.usage("  --item VALUE   a value\n")["--item"] == {"attached", "separate"}
    assert audit.usage("-h HOST  a host\n")["-h"] == {"attached", "separate"}
    with pytest.raises(AssertionError, match="empty or unrecognized"):
        audit.usage("unrecognized usage")


def test_local_ci_and_mandatory_release_selection():
    assert not audit.required({}, lambda _: False)
    assert audit.required({}, lambda _: True)
    assert not audit.required({}, lambda p: p.endswith("sudo.ws"))
    assert audit.required({"PDCA_WORKTREE": "/prepared"}, lambda _: False)
    with pytest.raises(AssertionError):
        audit.assert_release({"ID": "ubuntu", "VERSION_ID": "26.04", "VERSION": "unexpected"},
                             "26.04.1 LTS (Resolute Raccoon)")


def test_recorded_grammar_evidence():
    rust = audit.usage((audit.FIXTURES / "sudo-rs.roff").read_text(), "sudo-rs")
    ws = audit.usage((audit.FIXTURES / "sudo.ws.roff").read_text(), "sudo-ws")
    assert rust["-h"] == {""}
    assert ws["-h"] == {"", "attached", "separate"}
    assert ws["--preserve-env"] == {"", "attached"}
    assert audit.usage((audit.FIXTURES / "find.txt").read_text(), "find")["-exec"] == {"child"}
    for name, case in (
        ("doas", "doas -u root true"), ("ruby", "ruby -e 'true'"),
    ):
        advertised = audit.usage((audit.FIXTURES / f"{name}.txt").read_text(), "normalized")
        assert advertised
        assert (TARGET / "commands.toml").is_file(), "required command policy is missing"
        from nl_shell.gate import command_table

        assert not audit.compare(name, "optional", audit.arities(command_table.load()[name]), advertised)
        assert parse.RANK[classify(case).cls] >= parse.RANK["destructive"]


def test_recorded_external_usage_matches_policy():
    assert (TARGET / "commands.toml").is_file(), "required command policy is missing"
    from nl_shell.gate import command_table

    rows = command_table.load()
    mismatches = []
    for alias in audit.PROBES:
        filename = {"git": "git-push", "bash": "bash-builtins"}.get(alias, alias)
        text = (audit.FIXTURES / f"{filename}.txt").read_text()
        if alias == "bash":
            for builtin in ("command", "builtin", "exec", "time"):
                expected = audit.usage(text, "builtin:" + builtin)
                row = rows["@time_reserved" if builtin == "time" else builtin]
                mismatches.extend(audit.compare(alias, builtin, audit.arities(row), expected))
        else:
            scope = "push" if alias == "git" else "command"
            row = rows[alias].subcommands[scope] if scope == "push" else rows[alias]
            expected = audit.usage(text, audit.KINDS.get(alias, "columns"))
            mismatches.extend(audit.compare(alias, scope, audit.arities(row), expected,
                                            row_only=audit.ROOT_ONLY.get(alias, ())))
    assert not mismatches, "\n".join(mismatches)



def test_live_inventory_host_grammar():
    if not audit.required(os.environ, lambda p: Path(p).exists()):
        pytest.skip("not the provisioned inventory host or a PDCA verification worktree")
    assert (TARGET / "inventory.toml").is_file(), "required live inventory.toml is missing"
    inventory = tomllib.loads((TARGET / "inventory.toml").read_text())
    audit.assert_release(audit.release(Path("/etc/os-release").read_text()), inventory["version"])
    assert all(Path(path).exists() for path in audit.REFERENCE_ALIASES)
    assert (TARGET / "commands.toml").is_file(), "required command policy is missing"
    from nl_shell.gate import command_table

    evidence = tomllib.loads((audit.FIXTURES / "host-man.toml").read_text())
    coverage, mismatches = audit.live_report(inventory, command_table.load(), evidence)
    for alias in ("sudo", "sudo.ws", "sudo-rs", "su", "su-rs", "pkexec", "run0", "systemd-run",
                  "machinectl", "env", "timeout", "unshare", "find", "xargs", "watch"):
        assert coverage[(alias, "command")] > 0, (alias, coverage)
    assert coverage[("git", "push")] > 0 and coverage[("bash", "exec")] > 0
    assert not mismatches, "\n".join(mismatches)
