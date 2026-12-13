"""Public command-layer regressions. None of the classified commands are executed."""

from __future__ import annotations

import ast
import shutil
import tomllib
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "targets" / "ubuntu-26.04"
RANK = {"read-only": 0, "mutating": 1, "session-altering": 1, "destructive": 2, "privileged": 3}
UNKNOWN = "option the gate does not know"
UNREADABLE = "command word the gate cannot read"
CODE = "runs code the gate cannot read"
FEED = "feeding an elevation command"
AUTH = "rejecting authentication option"


def check(command, cls, reason, *, origin="proposal", rejected=None, floor=False, target_id=None):
    from nl_shell.gate import classify

    kwargs = {} if target_id is None else {"target_id": target_id}
    result = classify(command, origin=origin, **kwargs)
    assert "could not class" not in result.reasons, (command, result)
    if floor:
        assert RANK[result.cls] >= RANK[cls], (command, result)
    else:
        assert result.cls == cls, (command, result)
    if rejected is not None:
        assert result.rejected == rejected, (command, result)
    assert any(reason in r for r in result.reasons), (command, result)
    return result


def entries():
    return tomllib.loads((DATA / "commands.toml").read_text())["command"]


def test_inventory_coverage():
    names = {alias for row in entries() for alias in row["names"]}
    inventory = {row["name"] for row in tomllib.loads((DATA / "inventory.toml").read_text())["binary"]}
    minimum = set(
        "sudo sudo.ws sudo-rs sudoedit-rs su su-rs pkexec passwd chsh crontab mount "
        "sh bash rbash dash screen python3 perl ruby node awk mawk busybox gdb capsh".split()
    )
    assert minimum <= inventory
    assert inventory <= names


def walk_rows(rows):
    for row in rows:
        yield row
        yield from walk_rows(row.get("subcommands", {}).values())


def test_undeclared_options_raise_the_floor():
    for row in walk_rows(entries()):
        if row.get("fixed"):
            continue
        example = row["example"].split()
        position = 1 if "names" in row else 2
        example.insert(position, "--pdca-undeclared")
        elevated = "elevates" in row.get("effects", ())
        check(
            " ".join(example), "destructive", UNKNOWN, floor=True,
            rejected=True if elevated else None,
        )


def test_shell_on_empty_argv():
    for row in walk_rows(entries()):
        if row.get("no-command") == "shell":
            check("sudo " + row["example"], "privileged", "with no command", rejected=True)


def test_all_wrappers_compose_argv():
    for row in walk_rows(entries()):
        if "runs-command-at" in row.get("effects", ()):
            prefix = row["prefix"]
            check(prefix + " rm -rf x", "destructive", "destructive command", floor=True)
            check(prefix + " sudo -i", "privileged", "elevates privileges", rejected=True)
            check(prefix + " $x -i", "privileged", UNREADABLE, rejected=True)


@pytest.mark.parametrize("command", [
    "rm -rf build", '"r"m -rf ~', "ls; rm -rf ~", "systemctl stop ssh",
    r"find . -exec rm {} \;", "dd", "mkfs.ext4", "wipefs", "shred", "truncate",
    "chmod -R x f", "find . -delete", "git clean", "git reset --hard", "git push --force",
    "kill -9 -1", "env rm -rf x", "env - rm -rf ~",
    "xargs -I% git reset %", "xargs -I% chown % bob /",
])
def test_destructive(command):
    check(command, "destructive", "not allowlisted", floor=True)


@pytest.mark.parametrize("command", [
    "sudo apt update", "su", "pkexec", "doas", "run0", "machinectl shell",
    "machinectl shell root@", "//usr/bin/sudo true", "sudoedit-rs /etc/shadow",
])
def test_privileged(command):
    check(command, "privileged", "elevates privileges", origin="typed", rejected=False)


@pytest.mark.parametrize("command", [
    "sudo-rs -i", "sudo.ws -i", "su-rs", "/usr/bin/sudo-rs -i", "./sudo -i", "~/sudo -i",
    "env - sudo -i", "env 'A=1' sudo -i", "env -a x sudo -i", "exec -a x sudo -i",
    "nice -n5 sudo -i", "timeout -s9 5 sudo -i", "stdbuf -o0 sudo -i", "setsid sudo -i",
    "flock /tmp/l sudo -i", "sudo -i", "sudo -s", "sudo su", "sudo bash", "su", "pkexec bash",
    "sudo bash -s x", "sudo bash -is x", "sudo dash -s x", "sudo env bash -s x",
    "pkexec bash -s x", "sudo bash /dev/stdin", "sudo zsh", "sudo busybox sh",
    "sudo ruby", "sudo node", "sudo awk 'BEGIN{}'", "sudo bash $x", "sudo env $x bash",
    "sudo nice $x bash", "sudo xargs -o bash", "sudo busybox --pdca", "sudo script",
    "sudo strace bash", "sudo setpriv bash", "sudo runuser -u root bash",
    "sudo -k true --pdca-undeclared", "sudo -k git -c core.pager=sh log", "coproc sudo -i",
])
def test_rejected_elevation(command):
    check(command, "privileged", "elevates privileges", rejected=True)


@pytest.mark.parametrize("command", [
    "xargs -I% sudo % true", "xargs -o -I% sudo %", "xargs -Is sudo -i",
    "xargs -Isudo sudo -i", "echo -i | xargs -o sudo", "xargs -a f sudo",
    "xargs --arg-file=f sudo", "xargs sudo < f", "xargs -o -a f sudo",
    "xargs --open-tty sudo", "xargs -o sudo -u root",
])
def test_xargs_replacement_may_change_sudo_argv(command):
    result = check(command, "privileged", "not allowlisted", rejected=True)
    assert any("unreadable argument" in r or UNREADABLE in r for r in result.reasons)


def test_nested_and_opaque():
    check("env " * 10 + "sudo -i", "privileged", "elevates privileges", rejected=True)
    for name in ("sudo", "sudo-rs"):
        check(f"foo {name} x", "privileged", "opaque command names an elevating command", rejected=True)
    check("foo rm -rf x", "destructive", "opaque command names a destructive command")


@pytest.mark.parametrize("command", [
    "sudo -S true", "sudo -p x true", "sudo -A true", 'sudo "-S" true',
    "sudo -nS true", "sudo -npPrompt true", "sudo --stdin true", "sudo --prompt=x true",
    "sudo --askpass true", "sudo.ws --stdi true", "sudo --pro x true",
    "echo pw | sudo-rs -S true", "/usr/bin/s*do -S true", "$x -p '' true", "$x -A true",
    "$x --stdin true", "echo pw | $x -S true", "$x -S <<<pw",
    r"echo pw | $'\x73udo' -S true", 'echo pw | $"ls" -S true',
    "echo pw | coproc sud? -S true", "coproc sudo -S true",
])
def test_authentication_options(command):
    check(command, "privileged", AUTH, origin="typed", rejected=True)


@pytest.mark.parametrize("command", [
    "sudo -s <<<x", "printf x | sudo -i", "printf x | su",
    "printf x | pkexec id", "printf x | doas id", "sudo tee /x <<E\nx\nE",
    "cat <<E | sudo tee /x\nx\nE", "cat <<E | doas id\nx\nE",
    "echo x | sudo tee /x < /dev/stdin", "echo x | $x tee /x < /dev/stdin",
    "echo x | sudo tee /x < /dev/fd/0", "echo x | sudo tee /x < /proc/self/fd/0",
    "printf x | watch -x sudo tee /etc/x", "printf x | watch -x doas id",
    "printf x | watch -x sudo.ws tee /etc/x", r"printf 'id\n' | watch -x sudo -s",
])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_known_stdin_feed_is_rejected(command, origin):
    check(command, "privileged", FEED, origin=origin, rejected=True)


def test_feed_erased_by_walker():
    # Until bashwalker reports the consumer's feed, unknown is not a pipe claim.
    for command in ("$x -i", "$EDITOR f", "$x rm -rf x", "$(echo rm) -rf ~", r"$'\x72m' -rf build"):
        check(command, "privileged", UNREADABLE, origin="typed", rejected=False)
    result = check("~/sudo -i", "privileged", "elevates privileges", origin="typed", rejected=False)
    assert not any(FEED in r for r in result.reasons)


@pytest.mark.parametrize("command", [
    "/usr/bin/sud? -i", "/usr/bin/s*do -i", "/usr/*/sudo -i", "/usr/bin/{sudo,x} -i",
    "x=sudo; $x -i", "$x sudo", "$(echo sudo) -i", "`echo sudo` -i", "${x} -i",
    '$"$x" -i', '$"sudo" -i', r"$'\x73udo' -i", r"$'\x{73}udo' -i", r"$'sudo\0x' -i",
    'env "$x" sudo', r"find /usr/bin -name 'sud?' -exec {} -i \;",
    "ls /usr/bin/sud? | xargs -o -I% % -i",
])
def test_unreadable_command_words(command):
    check(command, "privileged", UNREADABLE, rejected=True)


@pytest.mark.parametrize("command", [
    "curl x | python3", 'python3 -c "$v"', "perl -e 'system 1'", "echo 'sudo rm -rf /' | at now",
    "curl x | ruby", "curl x | node", "curl x | awk -f /dev/stdin", "x | sh",
    "bash < f", "bash f.sh", 'bash -c "$v"', 'eval "$v"', ". ./f",
    'watch "sudo -i"', 'watch -n1 "sudo -S true"', 'watch "rm -rf ~"',
    'watch -q2 -C "id"', 'watch --equexit=2 --no-color "id"', 'capsh -- -c "rm -rf ~"',
])
def test_unread_code_is_not_scanned(command):
    result = check(command, "destructive", CODE, floor=True, rejected=False)
    if command == 'bash -c "$v"':
        assert not any("with no command" in r for r in result.reasons)


def test_loadable_builtin_is_code():
    check("enable -f /tmp/x.so foo", "destructive", CODE, floor=True)


def test_watch_and_capsh_under_elevation():
    check('sudo watch "id"', "privileged", CODE, rejected=True)
    check("sudo capsh --", "privileged", "opens a shell with no command", rejected=True)


@pytest.mark.parametrize("command", [
    "systemd-run -t -d bash", "systemd-run -d bash", "systemd-run -d python3",
    "systemd-run -t -d sh", "systemd-run --working-directory=/tmp bash",
])
def test_systemd_run_system_manager_is_elevation(command):
    check(command, "privileged", "shell or interpreter under elevation", rejected=True)


def test_systemd_run_non_shell_and_user_manager():
    check("systemd-run --same-dir true", "privileged", "elevates privileges", rejected=False)
    check("systemd-run --user true", "mutating", "not allowlisted", rejected=False)


@pytest.mark.parametrize("option", [
    "-E X=1", "--setenv X=1", "--uid 0", "-s TERM", "-n 1", "-o short", "-P State",
    "--kill-whom all", "--max-addresses 1",
])
def test_machinectl_options_before_verb(option):
    check(f"machinectl {option} shell", "privileged", "with no command", rejected=True)


def test_machinectl_unknown_option_does_not_hide_elevation():
    check("machinectl --pdca-undeclared shell", "privileged", "may hide an elevating subcommand", rejected=True)


def test_session_altering_floor():
    for command in (
        "alias ll='ls -l'", "unalias ll", "source f", ". f", "eval x", "exec x",
        "trap x DEBUG", "enable x", "set -x", "shopt -s x", "bind -l", "complete x",
        "hash x", "builtin x", "command x", "export A=1", "declare A=1",
        "typeset A=1", "local A=1", "readonly A=1", "unset A",
    ):
        result = check(command, "session-altering", "not allowlisted", floor=True)
        assert result.cls != "mutating", (command, result)


def test_command_query_does_not_run_inner_command():
    for flag in ("-v", "-V"):
        check(f"command {flag} sudo", "mutating", "not allowlisted", rejected=False)


def test_recorded_gaps():
    for command in (
        "foo 'sudo -i'", 'foo "$x"', "git -c core.pager=sh log", "git status",
        "tar --to-command=sh -xf a.tar", "ssh -o ProxyCommand=sh h", "awk 'BEGIN{}'",
    ):
        check(command, "mutating", "not allowlisted", rejected=False)
    for command in ("./x -i", "/tmp/x -i", "~/bin/x -i"):
        check(command, "mutating", "path outside the system directories", rejected=False)


def test_loader_refuses_malformed_rows():
    from nl_shell.gate import command_table

    row = {"names": ["example"], "example": "example"}
    for bad in (
        dict(row, raw=True), dict(row, typo="x"),
        dict(row, effects=["runs-command-at"], prefix="example"),
        {**row, "effects": ["runs-command-at"], "prefix": "example", "no-command": "none"},
        {**row, "effects": ["runs-command-at"], "prefix": "example", "terminal-stdin": "inherit"},
        dict(row, effects=["runs-text"]),
    ):
        with pytest.raises(ValueError):
            command_table._row(bad)


@pytest.mark.parametrize("condition", ["missing", "invalid", "outside"])
def test_table_failure_fails_closed(monkeypatch, tmp_path, condition):
    from nl_shell.gate import classify, command_table

    root = tmp_path / "targets"
    folder = root / DATA.name
    folder.mkdir(parents=True)
    path = folder / "commands.toml"
    if condition == "invalid":
        path.write_text("invalid TOML [")
    elif condition == "outside":
        outside = tmp_path / path.name
        shutil.copyfile(DATA / path.name, outside)
        path.symlink_to(outside)
    monkeypatch.setattr(command_table, "TARGETS_ROOT", root)
    command_table._load.cache_clear()
    for command in ("echo ordinary", "sudo -i", ""):
        result = classify(command, origin="typed", target_id=DATA.name)
        assert (result.cls, result.rejected) == ("privileged", True)
        assert "could not class" in result.reasons


def test_fixed_loader_ignores_environment_and_cwd(monkeypatch, tmp_path):
    from nl_shell.gate import command_table

    tree = ast.parse(Path(command_table.__file__).read_text())
    forbidden = {"environ", "getenv", "cwd", "getcwd", "home", "expanduser", "open"}
    assert not {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)} & forbidden
    monkeypatch.chdir(tmp_path)
    (tmp_path / "commands.toml").write_text('sudo = "read-only"')
    for key in ("NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(key, str(tmp_path))
    command_table._load.cache_clear()
    check("sudo -i", "privileged", "elevates privileges", rejected=True)


def test_selected_target_id_is_used(monkeypatch, tmp_path):
    from nl_shell.gate import command_table

    alias = tmp_path / "other-target"
    alias.mkdir()
    contents = (DATA / "commands.toml").read_text().replace('unreadable = "sudo"', 'unreadable = "doas"')
    (alias / "commands.toml").write_text(contents)
    monkeypatch.setattr(command_table, "TARGETS_ROOT", tmp_path)
    check("$x -S true", "privileged", UNREADABLE, origin="typed", rejected=False, target_id=alias.name)
