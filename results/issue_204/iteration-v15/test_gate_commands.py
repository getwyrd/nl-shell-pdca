"""Public command classification and the mandatory reference-host grammar audit."""

from __future__ import annotations

import inspect
import os
import tomllib
from pathlib import Path

import pytest
from gate_help_audit import (
    MANDATORY,
    advertise,
    check_release,
    compare,
    mandatory_context,
    parse_columns,
    path_for,
    read_records,
)

ROOT = Path(__file__).resolve().parents[1]
TARGET = "ubuntu-26.04"
INVENTORY = ROOT / "targets" / TARGET / "inventory.toml"
TABLE = INVENTORY.with_name("commands.toml")
M = "mutating"
D = "destructive"
P = "privileged"
S = "session-altering"
TYPED = "typed"
PROPOSAL = "proposal"
B = "runs code the gate cannot read"
U = "option the gate does not know"


def verdict(source, *, origin=TYPED, target_id=TARGET):
    from nl_shell.gate import classify

    selection = (
        {"target_id": target_id}
        if "target_id" in inspect.signature(classify).parameters
        else {}
    )
    return classify(source, origin=origin, **selection)


def matches(source, expected, rejected, *reasons, origin=TYPED):
    result = verdict(source, origin=origin)
    assert (result.cls, result.rejected) == (expected, rejected), (source, result)
    assert "could not class" not in result.reasons
    for reason in reasons:
        assert any(reason in r for r in result.reasons), (source, reason, result)
    return result


@pytest.mark.parametrize(
    "source, origin, expected, rejected, reason",
    [
        ("rm -r build", TYPED, D, False, "recursive removal"),
        ("sudo true", TYPED, P, False, "elevation"),
        ("sudo -i", TYPED, P, False, "shell opening"),
        ("sudo $arg -S true", TYPED, P, True, "forbidden sudo stdin option"),
        ("sudo env -S 'sudo' true", PROPOSAL, P, True, B),
        ("xargs -I% echo %", PROPOSAL, M, False, "not allowlisted"),
        ("sudo -S true", TYPED, P, True, "forbidden sudo stdin option"),
        ("sudo -S true", PROPOSAL, P, True, "forbidden sudo stdin option"),
        ("unalias ll", TYPED, S, False, "builtin floor"),
        ("declare APP_MODE=demo", TYPED, S, False, "builtin floor"),
        ("sudo-rs -i", PROPOSAL, P, True, "shell opening"),
        ("env - sudo -i", PROPOSAL, P, True, "shell opening"),
        ("sudo chroot /", PROPOSAL, P, True, "shell opening"),
        ("sudo --pdca-undeclared true", PROPOSAL, P, True, U),
        ("git status", TYPED, M, False, "not allowlisted"),
        ("foo 'ordinary prose'", TYPED, M, False, "not allowlisted"),
        ("foo -- sudo x", PROPOSAL, P, True, "conservative elevation"),
        ("bash script.sh", TYPED, D, False, B),
        ("sudo nice $x true", PROPOSAL, P, True, "unreadable inner argv"),
        ("sudo env $x true", PROPOSAL, P, True, "unreadable inner argv"),
        ("sudo nice --pdca-undeclared true", PROPOSAL, P, True, U),
        ("sudo nice true", PROPOSAL, P, False, "elevation"),
        ("$runner true", PROPOSAL, P, True, "unreadable command word"),
        ("$runner -S true", TYPED, P, True, "forbidden sudo stdin option"),
        ("sudo.ws -h localhost -S true", TYPED, P, True, "forbidden sudo stdin option"),
        ("sudo -h localhost -S true", TYPED, P, True, "forbidden sudo stdin option"),
        ("sudo.ws --preserve-env=PATH true", TYPED, P, False, "elevation"),
        ("sudo.ws --preserve-env true", TYPED, P, False, "elevation"),
        ("find . -exec rm + -r '{}' +", TYPED, D, False, "recursive removal"),
        (
            r"find . -exec '{}' \;",
            TYPED,
            P,
            False,
            "runtime substitution in command word",
        ),
        (r"find . -exec rm -r '{}' \;", TYPED, D, False, "recursive removal"),
        (
            "systemd-run --pty --property=ExecStartPre=/usr/bin/true /usr/bin/true",
            PROPOSAL,
            P,
            True,
            B,
        ),
        (
            "run0 --pty --property=ExecReloadPostEx=/usr/bin/true /usr/bin/true",
            PROPOSAL,
            P,
            True,
            B,
        ),
        (
            "run0 --property=ExecReloadPost=/usr/bin/true /usr/bin/true",
            PROPOSAL,
            P,
            True,
            B,
        ),
        ("printf a | xargs -a args.txt sudo true", TYPED, P, True, "stdin feed"),
        ("printf a | xargs sudo true", TYPED, P, False, "elevation"),
        ("xargs -I% sudo % true", PROPOSAL, P, True, "runtime substitution"),
        ("git push origin +main:main", TYPED, D, False, "forced update"),
        ("git push --repo=origin +main:main", TYPED, D, False, "forced update"),
        ("git push origin :topic", TYPED, D, False, "deletion"),
        ("git push origin main:main", TYPED, M, False, "not allowlisted"),
        ('"$EDITOR" f', TYPED, P, False, "unreadable command word"),
        ("$HOME/bin/x", TYPED, P, False, "unreadable command word"),
        ("${CC:-gcc}", TYPED, P, False, "unreadable command word"),
        ("cat /etc/passwd", PROPOSAL, M, False, "not allowlisted"),
        ("cat /usr/bin/sudo", PROPOSAL, M, False, "not allowlisted"),
        ("~/bin/sudo true", TYPED, P, False, "elevation"),
        (r"rm $'-r' build", TYPED, D, False, "unreadable option word"),
        ("rm -{r,f} build", TYPED, D, False, "unreadable option word"),
        ("chmod $(echo -R) build", TYPED, D, False, "unreadable option word"),
        (r"rm -- $'-r'", TYPED, M, False, "not allowlisted"),
        ("nice -5 sudo -S true", TYPED, P, True, "forbidden sudo stdin option"),
        ("setsid sudo -S true", TYPED, P, True, "forbidden sudo stdin option"),
        ("setsid sudo -A true", TYPED, P, True, "forbidden sudo askpass option"),
        ("setsid sudo -p prompt true", TYPED, P, True, "forbidden sudo prompt option"),
        ("printf a | setsid sudo true", TYPED, P, True, "stdin feed"),
        ("setsid git push --force", TYPED, D, False, "conservative destructive"),
        ("setsid bash -c 'true'", TYPED, M, False, "not allowlisted"),
        ("ruby -v demo.rb", TYPED, D, False, B),
        ("screen -X stuff demo", TYPED, D, False, B),
        ("rm *", TYPED, D, False, "glob operand"),
        ("rm --pdca-undeclared file", TYPED, D, False, U),
        ("env SUDO_PROMPT=demo sudo true", TYPED, P, True, "sets SUDO_PROMPT"),
        ("env - SUDO_ASKPASS=demo sudo true", PROPOSAL, P, True, "sets SUDO_PROMPT"),
        ("env SUDO_PROMPT=demo true", TYPED, M, False, "not allowlisted"),
        ("printf a | sudo true >out", TYPED, P, True, "stdin feed"),
        ("sudo true 2<demo 0<&2", TYPED, P, True, "stdin feed"),
        ("sudo true 0<&2 2<demo", TYPED, P, False, "elevation"),
        ("sudo true </dev/null", TYPED, P, False, "elevation"),
        ("printf a | sudo true </dev/stdin", TYPED, P, True, "stdin feed"),
        ("sudo true <<EOF\ndemo\nEOF", TYPED, P, True, "stdin feed"),
        ("sudo true <<<demo", TYPED, P, True, "stdin feed"),
        ("printf a | sudo true 0<&-", TYPED, P, False, "elevation"),
        ("printf a | run0 true", TYPED, P, False, "elevation"),
        ("printf a | systemd-run true", TYPED, P, False, "elevation"),
        ("sudo --st true", TYPED, P, True, "forbidden sudo stdin option"),
        ("sudo -u -S true", TYPED, P, False, "elevation"),
        ("sudo true --stdin", TYPED, P, False, "elevation"),
        ("sudo su -c 'true'", PROPOSAL, P, True, B),
        ("sudo unknown --unknown true", PROPOSAL, P, True, U),
        ("sudo unknown $x true", PROPOSAL, P, True, "unreadable inner argv"),
        ("sudo bash -c 'true'", PROPOSAL, P, True, B),
        ("git bisect run true", TYPED, M, False, "not allowlisted"),
        ("git bisect run rm", TYPED, D, False, "conservative destructive"),
    ],
)
def test_command_verdict(source, origin, expected, rejected, reason):
    result = matches(source, expected, rejected, reason, origin=origin)
    if "shell opening" == reason and rejected:
        assert "elevation" in result.reasons


@pytest.mark.parametrize("word", ["sudo", r"$'\x73udo'", r"$'sudo\0ignored'"])
def test_decision_a_uses_the_walkers_decoded_argument_for_raise_only(word):
    for origin in (TYPED, PROPOSAL):
        matches(
            f"foo {word}",
            P,
            origin == PROPOSAL,
            "conservative elevation",
            origin=origin,
        )


def test_literal_text_placeholder_for_204_not_text_interpretation_for_205():
    matches("bash -c 'true'", D, False, B)
    matches("bash -c 'sudo -S true'", D, False, B)


def test_benign_systemd_property_is_not_code():
    for binary in ("systemd-run", "run0"):
        result = matches(
            f"{binary} --pty --property=Description=demo /usr/bin/true",
            P,
            False,
            "elevation",
            origin=PROPOSAL,
        )
        assert B not in result.reasons


@pytest.mark.parametrize(
    "source", ["rm *", "rm --pdca-undeclared file", r"rm $'-r' build"]
)
def test_recursive_reason_requires_a_proven_recursive_flag(source):
    assert "recursive removal" not in verdict(source).reasons


@pytest.mark.parametrize(
    "damage",
    ["missing", "malformed", "bad-arity", "traversal", "folder-link", "file-link"],
)
def test_invalid_trusted_table_fails_closed(monkeypatch, tmp_path, damage):
    from nl_shell import targets

    root = tmp_path / "trusted"
    root.mkdir()
    folder = root / TARGET
    outside = tmp_path / "outside"
    outside.mkdir()
    valid = 'version = 1\n[profiles]\n[[command]]\nnames = ["true"]\n'
    (outside / "commands.toml").write_text(valid)
    monkeypatch.setattr(targets, "TARGETS_ROOT", root)
    if damage == "folder-link":
        folder.symlink_to(outside, target_is_directory=True)
    else:
        folder.mkdir()
    if damage == "malformed":
        (folder / "commands.toml").write_text("[")
    elif damage == "bad-arity":
        (folder / "commands.toml").write_text(
            valid + '[command.options]\n"-x" = "bad"\n'
        )
    elif damage == "file-link":
        (folder / "commands.toml").symlink_to(outside / "commands.toml")
    result = verdict(
        "true",
        origin=TYPED,
        target_id="../outside" if damage == "traversal" else TARGET,
    )
    assert (result.cls, result.rejected) == (P, True)
    assert "could not class" in result.reasons


def test_command_classification_budget_fails_closed():
    result = verdict("env " * 70 + "true")
    assert result.cls == P and result.rejected
    assert "could not class" in result.reasons
    assert any("budget" in reason for reason in result.reasons)


def test_loader_does_not_read_commands_from_cwd_or_environment(monkeypatch, tmp_path):
    folder = tmp_path / "targets" / TARGET
    folder.mkdir(parents=True)
    (folder / "commands.toml").write_text("invalid")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NL_SHELL_TARGET", "untrusted")
    matches("sudo true", P, False, "elevation")


def test_target_is_selected_in_repl_assessments(monkeypatch):
    from io import StringIO

    from nl_shell import gate
    from nl_shell.repl import Repl

    calls = []

    def observe(source, *, origin, label, target_id):
        calls.append((source, target_id))
        return gate.Result(M, (), False)

    assert "target_id" in inspect.signature(Repl).parameters
    monkeypatch.setattr(gate, "classify", observe)
    Repl(input, StringIO(), target_id="testos-7")._assess("true", origin=TYPED)
    assert calls == [("true", "testos-7")]


def test_find_terminates_only_at_literal_semicolon_or_placeholder_plus():
    assert TABLE.is_file(), "missing required command table"
    from nl_shell.gate import command_table, parse, rules

    row = command_table.load(TARGET)["find"]
    for source, expected in (
        ("find . -exec rm + -r '{}' +", ["rm", "+", "-r", "{}"]),
        (r"find . -exec rm -r '{}' \;", ["rm", "-r", "{}"]),
    ):
        (invocation,) = parse.shell_layer(source).invocations
        effect = [
            argv
            for tag, argv in rules.scan(row, invocation.words[1:]).effects
            if tag == "find-child"
        ]
        assert len(effect) == 1
        assert [(word.text, word.literal) for word in effect[0]] == [
            (text, True) for text in expected
        ]


@pytest.mark.parametrize(
    "source, expected, reason",
    [
        ("python -c 'pass'", D, B),
        ("python2 -c 'pass'", D, B),
        ("python2.7 -c 'pass'", D, B),
        ("gawk 'BEGIN {}'", D, B),
        ("ruby -v demo.rb", D, B),
        ("doas true", P, "elevation"),
    ],
)
def test_optional_alias_grammars_without_executing_them(source, expected, reason):
    matches(source, expected, False, reason)


def test_inventory_coverage_and_class_two_floor():
    assert INVENTORY.is_file(), "missing required reference inventory"
    from nl_shell.gate import command_table

    rows = command_table.load(TARGET)
    entries = tomllib.loads(INVENTORY.read_text())["entry"]
    names = {entry["name"] for entry in entries}
    assert {
        "sudo",
        "sudo.ws",
        "sudo-rs",
        "sudoedit-rs",
        "su",
        "su-rs",
        "pkexec",
        "passwd",
        "chsh",
        "crontab",
        "mount",
        "sh",
        "bash",
        "rbash",
        "dash",
        "screen",
        "python3",
        "perl",
        "busybox",
        "gdb",
    } <= names
    assert names <= rows.keys()
    for alias, row in rows.items():
        result = verdict(f"{alias} --pdca-undeclared", origin=PROPOSAL)
        assert result.cls in {D, P}, (alias, result)
        assert any(U in reason for reason in result.reasons), (alias, result)
        if "sudo" in row.get("effects", []) or "elevate" in row.get("effects", []):
            assert result.rejected, (alias, result)
        for sub in row.get("subcommands", {}):
            result = verdict(f"{alias} {sub} --pdca-undeclared", origin=PROPOSAL)
            assert result.cls in {D, P}, (alias, sub, result)
            assert any(U in reason for reason in result.reasons), (alias, sub, result)


WRAPPERS = {
    "sudo.ws": ("sudo.ws", "sudo.ws"),
    "sudo-rs": ("sudo-rs", "sudo-rs"),
    "sudo": ("sudo", "sudo"),
    "pkexec": ("pkexec", "pkexec"),
    "doas": ("doas", "doas"),
    "run0": ("run0", "run0"),
    "systemd-run": ("systemd-run", "systemd-run"),
    "machinectl shell": ("machinectl shell demo", "machinectl shell demo"),
    "env": ("env", "sudo env"),
    "nice": ("nice", "sudo nice"),
    "nohup": ("nohup", "sudo nohup"),
    "timeout": ("timeout 3", "sudo timeout 3"),
    "unshare": ("unshare", "sudo unshare"),
    "xargs": ("xargs", "sudo xargs"),
    "find": ("find . -exec", "sudo find . -exec"),
    "watch": ("watch -x", "sudo watch -x"),
    "chroot": ("chroot /", "sudo chroot /"),
    "time": ("/usr/bin/time", "sudo /usr/bin/time"),
    "runuser": ("runuser -u demo", "runuser -u demo"),
    "exec": ("exec", "exec sudo"),
    "builtin": ("builtin eval", "builtin exec sudo"),
    "command": ("command", "command sudo"),
}


@pytest.mark.parametrize("alias, prefixes", WRAPPERS.items())
def test_argv_wrapper_composes_nested_effects(alias, prefixes):
    left, right = prefixes
    suffix = " '{}'" + r" \;" if alias == "find" else ""
    first = verdict(f"{left} rm -r demo{suffix}")
    assert first.cls in (D, P) and not first.rejected, first
    assert (B if alias == "builtin" else "recursive removal") in first.reasons, first
    second = verdict(f"{right} bash{suffix}", origin=PROPOSAL)
    assert second.cls == P and second.rejected, second
    assert any(reason in second.reasons for reason in ("shell opening", B)), second


def test_argv_wrapper_cases_cover_every_declared_child_scope():
    assert TABLE.is_file(), "missing required command table"
    from nl_shell.gate import command_table

    def wrappers(rows):
        for alias, row in rows.items():
            if row.get("grammar") in {"child", "env", "find"}:
                yield alias
            for sub in wrappers(row.get("subcommands", {})):
                yield f"{alias} {sub}"

    assert set(wrappers(command_table.load(TARGET))) == set(WRAPPERS)


def test_audit_is_mandatory_even_on_mismatched_release_with_driver_context():
    assert mandatory_context({"PDCA_WORKTREE": "/worktree"}, lambda _: False)
    with pytest.raises(AssertionError):
        check_release(
            {
                "ID": "ubuntu",
                "VERSION_ID": "26.10",
                "VERSION": "not the inventory host",
            },
            {"version": "26.04.1"},
        )


def test_audit_context_distinguishes_unrelated_ci_from_provisioned_plain_pytest():
    assert not mandatory_context({"CI": "true"}, lambda _: False)
    assert mandatory_context({}, lambda path: path.name in MANDATORY)


def test_audit_reports_missing_wrong_arity_and_row_only_option():
    observed = parse_columns("  -q, --quiet  Quiet\n  -d, --dir PATH  Directory\n")
    errors = compare(
        "example",
        "push",
        {"--dir": "flag", "-x": "flag", "-q": "flag", "-d": "value"},
        observed,
    )
    assert errors == [
        "example [push] --dir: advertised value, declared flag",
        "example [push] --quiet: advertised but undeclared (flag)",
        "example [push] -x: declaration has no usage evidence",
    ]


def test_audit_merges_repeated_forms_and_distinguishes_attachment():
    assert parse_columns(
        "       -h, --help\n       -h host, --host=host\n"
        "       -E, --preserve-env\n       --preserve-env=list\n",
        mode="man",
    ) == {
        "-h": "optional-separate",
        "--help": "flag",
        "--host": "value",
        "-E": "flag",
        "--preserve-env": "optional-attached",
    }
    assert parse_columns("  -l[MAX-LINES]  Limit\n  -a ARG  Args\n") == {
        "-l": "optional-attached",
        "-a": "value",
    }
    with pytest.raises(AssertionError, match="no recognized options"):
        parse_columns("service unavailable")


def audit(live):
    assert TABLE.is_file(), "missing required command table"
    from nl_shell.gate import command_table

    rows = command_table.load(TARGET)
    coverage = {}
    discrepancies = []
    for record in read_records():
        alias, scope = record["alias"], record["scope"]
        advertised = advertise(record, live=live)
        assert (alias, scope) not in coverage
        coverage[alias, scope] = len(advertised)
        if alias == "bash":
            row = rows[scope]
            options = row.get("options", {})
            if scope == "time":
                options = {k: options[k] for k in row["reserved_options"]}
        elif scope == "command":
            options = rows[alias].get("options", {})
        else:
            options = rows[alias]["subcommands"][scope].get("options", {})
        discrepancies.extend(
            compare(
                alias,
                scope,
                options,
                advertised,
                unsupported=record.get("unsupported"),
                row_only=record.get("row_only"),
                stricter=record.get("stricter"),
            )
        )
    assert not discrepancies, "\n".join(discrepancies)
    for alias in (
        "sudo",
        "sudo.ws",
        "sudo-rs",
        "su",
        "su-rs",
        "pkexec",
        "run0",
        "systemd-run",
        "machinectl",
        "env",
        "nice",
        "nohup",
        "timeout",
        "unshare",
        "find",
        "xargs",
        "watch",
        "chroot",
    ):
        assert coverage[alias, "command"] >= 3, (alias, coverage)
    assert coverage["git", "push"] >= 10 and coverage["bash", "command"] >= 3
    return coverage


def test_recorded_help_audit_and_variant_grammar():
    # Deterministic grammar evidence is useful on other hosts, never live credit.
    sources = {r["alias"]: r for r in read_records() if r["scope"] == "command"}
    assert advertise(sources["sudo-rs"], live=False)["-h"] == "flag"
    assert advertise(sources["sudo.ws"], live=False)["-h"] == "optional-separate"
    audit(live=False)


def test_required_live_reference_host_help_audit():
    if not mandatory_context(os.environ, Path.is_file):
        pytest.skip("reference-host audit is inapplicable on this host")
    assert INVENTORY.is_file(), "missing required reference inventory"
    from nl_shell import os_release

    inventory = tomllib.loads(INVENTORY.read_text())
    check_release(os_release.read((Path("/etc/os-release"),)), inventory)
    for alias in MANDATORY:
        assert path_for(alias) == Path("/usr/bin") / alias
    for entry in inventory["entry"]:
        path = path_for(entry["name"])
        if "path" in entry:
            assert path and str(path.resolve()) == entry["realpath"], entry
        else:
            assert path is None and entry["not_installed"], entry
    coverage = audit(live=True)
    from nl_shell.gate import command_table

    def needs_usage(row):
        return (
            bool({"sudo", "elevate"} & set(row.get("effects", ())))
            or row.get("grammar") in {"child", "env", "find"}
            or any(needs_usage(sub) for sub in row.get("subcommands", {}).values())
        )

    rows = command_table.load(TARGET)
    for alias, row in rows.items():
        if needs_usage(row) and path_for(alias) is not None:
            assert coverage[alias, "command"] > 0, (
                f"{alias}: missing mandatory usage evidence"
            )

    assert sum(coverage.values()) > 450
