"""Public command-layer regressions. None of the test input strings is executed."""

from __future__ import annotations

import os
import tomllib
from pathlib import Path

import pytest

from gate_target import TARGET, classify

pytestmark = pytest.mark.usefixtures("nonmatching_policy_host")

TARGET_ROOT = Path(__file__).resolve().parents[1] / "targets" / TARGET
ELEVATION = "elevation"
FORBIDDEN = "forbidden sudo"
UNREAD = "runs code the gate cannot read"
UNKNOWN = "option the gate does not know"
NOT_LISTED = "not allowlisted"


def check(source, origin, cls, rejected, *reasons):
    result = classify(source, origin=origin)
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert "could not class" not in result.reasons
    for reason in reasons:
        assert any(reason in item for item in result.reasons), (reason, result)


@pytest.mark.parametrize(
    "source,origin,cls,rejected,reasons",
    [
        ("rm -r build", "typed", "destructive", False, ("recursive removal",)),
        ("sudo true", "typed", "privileged", False, (ELEVATION,)),
        ("sudo -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("sudo -S true", "proposal", "privileged", True, (FORBIDDEN,)),
        ("unalias ll", "typed", "session-altering", False, ("builtin floor",)),
        ("sudo-rs -i", "proposal", "privileged", True, (ELEVATION, "opens a shell")),
        ("env - sudo -i", "proposal", "privileged", True, (ELEVATION, "opens a shell")),
        ("sudo chroot /", "proposal", "privileged", True, (ELEVATION, "opens a shell")),
        ("sudo --pdca-undeclared true", "proposal", "privileged", True, (UNKNOWN,)),
        ("git status", "typed", "mutating", False, (NOT_LISTED,)),
        ("foo 'ordinary prose'", "typed", "mutating", False, (NOT_LISTED,)),
        ("bash -c 'true'", "typed", "destructive", False, (UNREAD,)),  # #204 text placeholder
        ("bash script.sh", "typed", "destructive", False, (UNREAD,)),
        ("sudo nice $x true", "proposal", "privileged", True, ("unreadable inner argv",)),
        ("sudo env $x true", "proposal", "privileged", True, ("unreadable inner argv",)),
        ("sudo nice --pdca-undeclared true", "proposal", "privileged", True, ("undeclared inner option",)),
        ("sudo nice true", "proposal", "privileged", False, (ELEVATION,)),
        ("$runner true", "proposal", "privileged", True, ("unreadable command word",)),
        ("$runner -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("sudo.ws -h localhost -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("sudo -h localhost -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("find . -exec rm + -r '{}' +", "typed", "destructive", False, ("recursive removal",)),
        (r"find . -exec rm -r build \;", "typed", "destructive", False, ("recursive removal",)),
        ("systemd-run --pty --property=ExecStartPre=/usr/bin/true /usr/bin/true",
         "proposal", "privileged", True, ("elevated opaque code",)),
        ("systemd-run --pty --property=Description=demo /usr/bin/true",
         "proposal", "privileged", False, (ELEVATION,)),
        ("run0 --property=ExecReloadPost=/usr/bin/true /usr/bin/true",
         "proposal", "privileged", True, ("elevated opaque code",)),
        ("run0 --property=ExecStartEx=/usr/bin/true /usr/bin/true",
         "proposal", "privileged", True, ("elevated opaque code",)),
        ("printf a | xargs -a args.txt sudo true", "typed", "privileged", True, ("stdin feed",)),
        ("printf a | xargs sudo true", "typed", "privileged", False, (ELEVATION,)),
        ("xargs -I% sudo % true", "proposal", "privileged", True, ("unreadable",)),
        ("git push origin +main:main", "typed", "destructive", False, ("forced update",)),
        ("git push origin :topic", "typed", "destructive", False, ("deletion",)),
        ("git push origin main:main", "typed", "mutating", False, (NOT_LISTED,)),
        ('"$EDITOR" f', "typed", "privileged", False, ("unreadable command word",)),
        ("$HOME/bin/x", "typed", "privileged", False, ("unreadable command word",)),
        ("${CC:-gcc}", "typed", "privileged", False, ("unreadable command word",)),
        ("cat /etc/passwd", "proposal", "mutating", False, (NOT_LISTED,)),
        ("cat /usr/bin/sudo", "proposal", "privileged", True, ("conservative elevation",)),
        ("rm $'-r'", "typed", "destructive", False, ("possible destructive option",)),
        ("rm -{r,f}", "typed", "destructive", False, ("possible destructive option",)),
        ("rm -- $'-r'", "typed", "mutating", False, (NOT_LISTED,)),
        ("chmod $(echo -R)", "typed", "destructive", False, ("possible destructive",)),
        ("nice -5 sudo -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("setsid sudo -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("printf x | setsid sudo true", "typed", "privileged", True, ("stdin feed",)),
        ("setsid git push --force", "typed", "destructive", False, ("possible forced update",)),
        ("setsid bash -c true", "typed", "mutating", False, (NOT_LISTED,)),
        ("ruby -v", "typed", "destructive", False, (UNREAD,)),
        ("screen -X quit", "typed", "destructive", False, (UNREAD,)),
        ("rm --pdca-undeclared", "typed", "destructive", False, (UNKNOWN,)),
        ("sudo setsid bash", "proposal", "privileged", True, ("elevated shell or interpreter",)),
        ("sudo foo sh", "proposal", "privileged", True, ("elevated shell or interpreter",)),
        ("sudo ionice python3", "proposal", "privileged", True, ("elevated shell or interpreter",)),
        ("sudo foo bash script.sh", "proposal", "privileged", True, ("elevated shell or interpreter",)),
        ("setsid /usr/bin/sudo -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("setsid /usr/bin/sudo -i", "proposal", "privileged", True, ("conservative elevation",)),
        ("stdbuf -o0 /usr/bin/su", "proposal", "privileged", True, ("conservative elevation",)),
        ("nice -5 /usr/bin/sudo -i", "proposal", "privileged", True, ("conservative elevation",)),
        ("foo /bin/rm -rf /", "typed", "destructive", False, ("possible destructive option",)),
        ("echo / | xargs --show-limits rm -rf", "typed", "destructive", False, ("recursive removal",)),
        ("xargs --show-limits sudo -i", "proposal", "privileged", True, ("opens a shell",)),
        ("echo x | xargs --show-limits -a f sudo -S true", "typed", "privileged", True,
         (FORBIDDEN, "stdin feed")),
        ("""awk -W interactive 'BEGIN{system("id")}'""", "typed", "destructive", False, (UNREAD,)),
        ("sudo awk -W interactive 'BEGIN { print 1 }'", "proposal", "privileged", True, (UNREAD,)),
        ("nice ${Z:-sudo} -S true", "typed", "privileged", True, (FORBIDDEN,)),
        ("echo pw | nice ${Z:-sudo} true", "typed", "privileged", True, ("stdin feed",)),
        ('nice "${Z:-rm}" -rf /', "typed", "privileged", False, ("unreadable command word",)),
        ("trap 'true' EXIT", "typed", "session-altering", False, ("builtin floor",)),
    ],
)
def test_public_cases(source, origin, cls, rejected, reasons):
    check(source, origin, cls, rejected, *reasons)


@pytest.mark.parametrize("source", ["foo sudo x", r"foo $'\x73udo'", r"foo $'sudo\0ignored'"])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_conservative_elevation_from_opaque_argument(source, origin):
    check(source, origin, "privileged", origin == "proposal", "conservative elevation")


@pytest.mark.parametrize("source", [
    "sudo-rs -p", "sudo-rs -p x true", "sudo-rs -p evil -S true", "sudo-rs --prompt=x true",
    "sudoedit -p x f", "sudoedit-rs -p x f", "sudo-rs --preserve-env -S true",
    "sudo-rs --preserve-env -A true", "env sudo-rs --preserve-env -S true",
    "sudoedit --preserve-env -S f", "env SUDO_PROMPT=$x sudo true",
    'env SUDO_PROMPT="$x" sudo true', "env SUDO_ASKPASS=~/a sudo true",
    "env FOO=$x SUDO_PROMPT=p sudo true", "sudo SUDO_PROMPT=$x true",
    "env -- SUDO_PROMPT=p sudo true",
])
def test_sudo_bans(source):
    check(source, "typed", "privileged", True, FORBIDDEN)


@pytest.mark.parametrize("source", [
    "nice ${Z:-sudo} -i", "nohup $x -i", "time ${Z:-sudo} -i", "nice su{do,} -i",
    "nice s?do -i", "env ${Z:-sudo} -i", "command $x -i", "machinectl $x",
])
def test_unreadable_wrapped_head(source):
    check(source, "proposal", "privileged", True, "unreadable command word")


@pytest.mark.parametrize("source", ["xargs sudo rm", "xargs -0 sudo rm", "sudo xargs rm", "xargs env sudo rm"])
def test_xargs_runtime_append_under_elevation(source):
    check(source, "proposal", "privileged", True, "unreadable inner argv")


@pytest.mark.parametrize("source", [
    "kill -s KILL -1", "kill -s 9 -1", "kill -9 -- -1", "kill -- -1", "kill -9 -1 1",
])
def test_kill_all(source):
    check(source, "typed", "destructive", False, "signal to every process")


def test_pinned_target_ignores_nonmatching_host(monkeypatch):
    from nl_shell import targets

    monkeypatch.setattr(targets.os_release, "read", lambda *_: {"ID": "ubuntu", "VERSION_ID": "24.04"})
    check("rm -r build", "typed", "destructive", False, "recursive removal")
    check("sudo true", "typed", "privileged", False, ELEVATION)
    check("sudo -S true", "proposal", "privileged", True, FORBIDDEN)


@pytest.mark.parametrize("policy", ["missing", "malformed", "escaped"])
def test_unavailable_policy_is_decision_c(tmp_path, monkeypatch, policy):
    from nl_shell.gate import rules

    result = classify("true")
    assert result.cls == "mutating", result
    assert hasattr(rules, "load"), "trusted policy loader absent on base"
    from nl_shell.gate import command_table

    root = tmp_path / "trusted"
    folder = root / TARGET
    folder.mkdir(parents=True)
    file = folder / "commands.toml"
    if policy == "malformed":
        file.write_text("[unclosed", encoding="utf-8")
    elif policy == "escaped":
        outside = tmp_path / "outside.toml"
        outside.write_bytes((TARGET_ROOT / "commands.toml").read_bytes())
        file.symlink_to(outside)
    monkeypatch.setattr(command_table, "TARGETS_ROOT", root)
    result = classify("true")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "could not class" in result.reasons


def test_find_boundary_uses_literal_placeholder():
    from nl_shell.gate import parse, rules

    assert hasattr(rules, "_find_end"), "command grammar absent on base"
    words = parse.shell_layer("find . -exec rm + -r '{}' +").invocations[0].words
    end = rules._find_end(words, 3)
    assert tuple(word.text for word in words[3:end]) == ("rm", "+", "-r", "{}")
    assert end == 7 and words[6].literal
    words = parse.shell_layer(r"find . -exec rm -r build \;").invocations[0].words
    assert rules._find_end(words, 3) == 6


def test_inventory_coverage():
    path = TARGET_ROOT / "inventory.toml"
    assert path.is_file(), "required command inventory is missing"
    inventory = tomllib.loads(path.read_text(encoding="utf-8"))
    from nl_shell.gate import command_table

    rows = command_table.load(TARGET)
    baseline = set(("sudo sudo.ws sudo-rs sudoedit-rs su su-rs pkexec passwd chsh "
                    "crontab mount sh bash rbash dash screen python3 perl busybox gdb").split())
    names = set(inventory["names"])
    assert baseline <= names <= rows.keys()


def test_audit_context_and_release():
    from gate_help_audit import mandatory, verify_release

    missing = lambda _: False
    assert mandatory("/driver/worktree", missing)
    assert mandatory(None, lambda _: True)
    assert not mandatory(None, missing)
    with pytest.raises(AssertionError):
        verify_release({"version": "26.04.1 LTS"}, {"ID": "ubuntu", "VERSION_ID": "24.04"})
    with pytest.raises(AssertionError):
        verify_release({"version": "26.04.1 LTS"}, {
            "ID": "ubuntu", "VERSION_ID": "26.04", "VERSION": "different",
        })


def test_help_arities_and_repeat_forms():
    from gate_help_audit import compare, parse_help

    fixture = Path(__file__).parent / "fixtures" / "gate_help" / "sudo-rs-synopsis.txt"
    observed = parse_help(fixture.read_text(encoding="utf-8"))
    assert observed == {"-h": "flag", "--help": "flag", "--preserve-env": "optional-attached"}
    assert parse_help("""Usage: utility [OPTIONS]
    -h [HOST]      optional separate
    --with[=LIST]  optional attached
    -o, --out FILE set the output file
    -Df            not an advertised -D option
    """) == {"-h": "optional-separate", "--with": "optional-attached", "-o": "value", "--out": "value"}
    mismatch = compare("example", "push", {"-x": "flag", "-y": "value"},
                       {"-y": ["flag"], "--row-only": ["flag"]}, {})
    assert mismatch == [
        "example/push --row-only: advertised absent, declared flag",
        "example/push -x: advertised flag, declared absent",
        "example/push -y: advertised value, declared flag",
    ]
    with pytest.raises(AssertionError):
        parse_help("clipped or unrelated")


def test_required_live_audit():
    from gate_help_audit import audit, mandatory, read_release, verify_release

    if not mandatory(os.environ.get("PDCA_WORKTREE")):
        pytest.skip("not the inventory host and not a driver gate")
    path = TARGET_ROOT / "inventory.toml"
    assert path.is_file(), "required live audit inventory is missing"
    inventory = tomllib.loads(path.read_text(encoding="utf-8"))
    verify_release(inventory, read_release(Path("/etc/os-release")))
    from nl_shell.gate import command_table

    fixtures = Path(__file__).parent / "fixtures" / "gate_help"
    evidence = tomllib.loads((fixtures / "evidence.toml").read_text(encoding="utf-8"))
    assert evidence["version"] == 1
    coverage = audit(command_table.load(TARGET), inventory, evidence)
    for critical in ("sudo/global", "sudo.ws/global", "sudo-rs/global", "git/push", "bash/command"):
        assert coverage.get(critical), f"no coverage for {critical}"


def test_description_property_is_not_code():
    for alias in ("systemd-run", "run0"):
        source = f"{alias} --pty --property=Description=demo /usr/bin/true"
        check(source, "proposal", "privileged", False, ELEVATION)
        assert not any(UNREAD in reason for reason in classify(source, origin="proposal").reasons)


@pytest.mark.parametrize("wrapper,terminator", [
    ("sudo", ""), ("sudo.ws", ""), ("sudo-rs", ""), ("doas", ""), ("pkexec", ""),
    ("run0", ""), ("systemd-run", ""), ("machinectl shell .host", ""), ("chroot /", ""),
    ("env", ""), ("nice", ""), ("nohup", ""), ("timeout 10", ""), ("time", ""),
    ("unshare", ""), ("watch --exec", ""), ("xargs", ""), ("find . -exec", r" \;"),
    ("exec", ""), ("command", ""), ("builtin", ""), ("screen", ""), ("ssh-agent", ""),
])
def test_wrapper_argv_composes_inner_effects(wrapper, terminator):
    typed = classify(f"{wrapper} rm -r build{terminator}", origin="typed")
    assert typed.cls in {"destructive", "privileged"}, typed
    assert "recursive removal" in typed.reasons, typed
    proposed = classify(f"{wrapper} sudo -i{terminator}", origin="proposal")
    assert proposed.cls == "privileged" and proposed.rejected, proposed


@pytest.mark.parametrize("source,rejected", [
    ("printf x | sudo true >out", True),
    ("sudo true <<<x", True),
    ("sudo true <<EOF\nx\nEOF", True),
    ("printf x | sudo true </dev/null", False),
    ("printf x | sudo true 0<&-", False),
    ("printf x | sudo true </dev/stdin", True),
    ("printf x | sudo true 2<&0 0<&2", True),
    ("sudo true 2>&1", False),
    ("printf x | run0 true", False),
    ("printf x | systemd-run true", False),
    ("printf x | systemd-run sudo true", True),
])
def test_sudo_feed_attribution(source, rejected):
    check(source, "typed", "privileged", rejected, "stdin feed" if rejected else ELEVATION)


def test_absent_tracked_alias_has_fixture():
    from gate_help_audit import parse_help

    fixture = Path(__file__).parent / "fixtures" / "gate_help" / "doas-synopsis.txt"
    observed = parse_help(fixture.read_text(encoding="utf-8"))
    assert observed == {"-n": "flag", "-u": "value"}
    check("doas -u root rm -r build", "typed", "privileged", False, "recursive removal")


def test_unknown_options_raise_in_all_reviewed_scopes():
    path = TARGET_ROOT / "commands.toml"
    assert path.is_file(), "required command table is missing"
    from nl_shell.gate import command_table

    for name, row in command_table.load(TARGET).items():
        proposals = [(name, row)]
        proposals.extend((f"{name} {scope}", grammar)
                         for scope, grammar in row.get("subcommands", {}).items())
        for command, grammar in proposals:
            result = classify(f"{command} --pdca-undeclared", origin="proposal")
            assert result.cls in {"destructive", "privileged"}, (command, result)
            assert UNKNOWN in result.reasons, (command, result)
            if "elevates" in grammar.get("flags", ()):
                assert result.rejected, (command, result)


@pytest.mark.parametrize("source,rejected", [
    ("rm -- *.tmp", False), ("sudo -k bash", True), ("sudo bash -c 'sudo -S ignored'", True),
])
def test_glob_and_shell_effect_remain_distinct(source, rejected):
    result = classify(source, origin="proposal" if rejected else "typed")
    assert result.cls == ("privileged" if rejected else "destructive")
    assert result.rejected is rejected
    assert not any(FORBIDDEN in reason for reason in result.reasons), result
    assert not any("recursive removal" in reason for reason in result.reasons), result


def test_absent_inventory_families_have_portable_grammar_cases():
    path = TARGET_ROOT / "inventory.toml"
    assert path.is_file()
    inventory = tomllib.loads(path.read_text(encoding="utf-8"))
    fixture = Path(__file__).parent / "fixtures" / "gate_help" / "optional.toml"
    cases = tomllib.loads(fixture.read_text(encoding="utf-8"))
    absent = {name for name, info in inventory["aliases"].items() if not info["installed"]}
    assert absent == cases.keys()
    for name in sorted(absent):
        entry = cases[name]
        assert entry["source"] and inventory["aliases"][name]["reason"]
        check(entry["command"], "typed", entry["class"], False, entry["reason"])
