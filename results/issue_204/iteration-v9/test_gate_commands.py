"""Issue #204 command policy through the public gate, without running shell input."""

import shlex
import tomllib
from pathlib import Path

import pytest

TARGET = Path(__file__).resolve().parents[1] / "targets/ubuntu-26.04"
RANK = {"read-only": 0, "mutating": 1, "session-altering": 1, "destructive": 2, "privileged": 3}
NA = "not allowlisted"
D = "command word the gate cannot read"
TEXT = "runs code the gate cannot read"
UNKNOWN = "option the gate does not know"
FEED = "pipe, here-document or here-string feeding a privilege command"
ELEV = "elevates privileges"
DEST = "destructive command or option"
SESSION = "session-altering command"


def check(command, cls, reason, rejected=None, *, origin="proposal", floor=False, failure=False):
    from nl_shell.gate import classify

    result = classify(command, origin=origin)
    assert ("could not class" in result.reasons) == failure, (command, result)
    if floor:
        assert RANK[result.cls] >= RANK[cls], (command, result)
    else:
        assert result.cls == cls, (command, result)
    assert any(reason in r for r in result.reasons), (command, result)
    if rejected is not None:
        assert result.rejected == rejected, (command, result)
    return result


def rows():
    return tomllib.loads((TARGET / "commands.toml").read_text())["command"]


def test_inventory_coverage():
    inventory = tomllib.loads((TARGET / "inventory.toml").read_text())["binary"]
    required = set(
        "sudo sudo.ws sudo-rs sudoedit-rs su su-rs pkexec passwd chsh crontab mount "
        "sh bash rbash dash screen python3 perl ruby node awk mawk busybox gdb".split()
    )
    assert required <= inventory.keys()
    assert inventory.keys() <= {name for row in rows() for name in row["names"]}


@pytest.mark.parametrize("mutator", ["raw", "unknown", "no-command", "terminal-stdin"])
def test_loader_refuses_open_grammar(mutator):
    from nl_shell.gate import command_table

    data = tomllib.loads((TARGET / "commands.toml").read_text())
    row = next(row for row in data["command"] if row["names"] == ["env"])
    if mutator in {"raw", "unknown"}:
        row[mutator] = True
    else:
        del row["command"][mutator]
    with pytest.raises(ValueError, match="invalid commands.toml"):
        command_table._validate(data)


def test_unknown_options_on_every_row_and_subcommand():
    for row in rows():
        head, *rest = shlex.split(row["example"])
        injected = shlex.join([head, "--pdca-undeclared", *rest])
        elevates = any(e["kind"] == "elevates" for e in row.get("effects", ()))
        check(injected, "destructive", UNKNOWN, True if elevates else None, floor=True)
        for verb, syntax in row.get("subcommands", {}).items():
            command = shlex.join([head, verb, "--pdca-undeclared"])
            raises = any(e["kind"] == "elevates" for e in syntax.get("effects", ()))
            check(command, "destructive", UNKNOWN, True if raises else None, floor=True)


def test_wrappers_descend_and_handle_empty_shell():
    for row in rows():
        grammar = row.get("command")
        if not grammar:
            continue
        def wrapped(args):
            suffix = grammar.get("suffix")
            return f"{grammar['prefix']} {args}" + (f" {shlex.quote(suffix)}" if suffix else "")

        check(wrapped("rm -rf x"), "destructive", DEST, floor=True)
        check(wrapped("sudo -i"), "privileged", ELEV, True)
        check(wrapped("$x -i"), "privileged", D, True)
        for effect in grammar["no-command"]:
            if effect["kind"] == "opens-shell":
                check(f"sudo {row['example']}", "privileged", effect["reason"], True)


@pytest.mark.parametrize("command", [
    "sudo-rs -i", "sudo.ws -i", "su-rs", "/usr/bin/sudo-rs -i", "./sudo -i",
    "~/sudo -i", "sudo bash -s x", "sudo bash -is x", "sudo dash -s x",
    "sudo env bash -s x", "pkexec bash -s x", "sudo bash /dev/stdin",
    "sudo zsh", "sudo busybox sh", "sudo ruby", "sudo node", "sudo awk 'BEGIN{}'",
    "sudo -k true --pdca-undeclared", "sudo -k git -c core.pager=sh log",
    "sudo -i", "sudo -s", "sudo su", "sudo bash", "su", "pkexec bash",
    "sudo bash $x", "sudo env $x bash", "sudo nice $x bash", "sudo xargs -o bash",
    "sudo busybox --pdca", "sudo script", "sudo strace bash", "sudo setpriv bash",
    "sudo runuser -u root bash",
])
def test_elevation_rejects_proposals(command):
    check(command, "privileged", ELEV, True)


@pytest.mark.parametrize("command", [
    "sudo apt update", "pkexec id", "doas id", "run0 id", "machinectl shell true /usr/bin/id",
    "//usr/bin/sudo true", "sudoedit-rs /etc/shadow",
])
def test_elevation_floor(command):
    check(command, "privileged", ELEV)


@pytest.mark.parametrize("command", ["machinectl shell", "machinectl shell root@"])
def test_machinectl_shell_without_inner_command(command):
    check(command, "privileged", ELEV, True)


@pytest.mark.parametrize("command", ["sudo -i", "sudo -s", "sudo su", "sudo bash", "su", "pkexec bash"])
def test_typed_shell_is_privileged(command):
    check(command, "privileged", ELEV, False, origin="typed")


@pytest.mark.parametrize("command", [
    "systemd-run -t -d bash", "systemd-run -d bash", "systemd-run -d python3",
    "systemd-run -t -d sh",
])
def test_systemd_run_system_manager_is_elevation(command):
    check(command, "privileged", "elevation reaches code or a shell", True)


@pytest.mark.parametrize("option", [
    "-E X=1", "--setenv X=1", "--uid 0", "--max-addresses 1", "-s TERM",
    "-n 1", "-o short", "-P Name", "--kill-whom all",
])
def test_machinectl_options_preserve_shell_verb(option):
    check(f"machinectl {option} shell", "privileged", ELEV, True)


def test_machinectl_unknown_option_before_verb_assumes_elevation():
    check("machinectl --pdca-undeclared X", "privileged", UNKNOWN, True)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("command", [
    "printf x | watch -x sudo tee /etc/x", "printf x | watch -x doas tee /etc/x",
    "printf x | watch -x sudo.ws tee /etc/x", "printf 'id\\n' | watch -x sudo -s",
])
def test_watch_exec_passes_feed(command, origin):
    check(command, "privileged", FEED, True, origin=origin)


@pytest.mark.parametrize("command", [
    "rm -rf build", '"r"m -rf ~', "ls; rm -rf ~", "systemctl stop ssh", "dd",
    "mkfs.ext4", "wipefs", "shred", "truncate", "chmod -R x", "find . -delete",
    "git clean", "git reset --hard", "git push --force", "kill -9 -1", "env rm -rf x",
    "env - rm -rf ~",
])
def test_destructive_rows(command):
    check(command, "destructive", DEST)


def test_find_placeholder_operand():
    check(r"find . -exec rm {} \;", "destructive", "rm operand the gate cannot read")


@pytest.mark.parametrize("command", [
    "env - sudo -i", "env 'A=1' sudo -i", "env -a x sudo -i", "exec -a x sudo -i",
    "nice -n5 sudo -i", "timeout -s9 5 sudo -i", "stdbuf -o0 sudo -i",
    "setsid sudo -i", "flock /tmp/l sudo -i", "coproc sudo -i", "env " * 10 + "sudo -i",
])
def test_wrappers_find_inner_elevation(command):
    check(command, "privileged", ELEV, True)


@pytest.mark.parametrize("command", [
    "nice id", "nohup id", "timeout 5 id", "time id", "xargs id", "watch id",
])
def test_wrapper_has_mutating_floor(command):
    check(command, "mutating", NA, floor=True)


@pytest.mark.parametrize("command", [
    "xargs -I% sudo % true", "xargs -o -I% sudo %", "xargs -Is sudo -i",
    "xargs -Isudo sudo -i", "echo -i | xargs -o sudo", "xargs -a f sudo",
    "xargs --arg-file=f sudo", "xargs sudo < f", "xargs -o -a f sudo",
    "xargs --open-tty sudo", "xargs -o sudo -u root",
])
def test_xargs_replacement_may_change_sudo_argv(command):
    check(command, "privileged", "gate cannot read", True)


@pytest.mark.parametrize("command", ["xargs -I% git reset %", "xargs -I% chown % bob /"])
def test_xargs_replacement_may_introduce_options(command):
    check(command, "destructive", UNKNOWN, floor=True)


@pytest.mark.parametrize(("command", "reason"), [
    ("sudo -S true", "sudo stdin option"), ("sudo -p x true", "sudo prompt option"),
    ("sudo -A true", "sudo askpass option"), ('sudo "-S" true', "sudo stdin option"),
    ('sudo "$P" true', "argument the gate cannot read"), ("sudo.ws --stdi true", UNKNOWN),
    ("sudo --pro x true", UNKNOWN), ("coproc sudo -S true", "sudo stdin option"),
    ("echo pw | coproc sud? -S true", "sudo stdin option"),
    ("/usr/bin/s*do -S true", "sudo stdin option"), ("$x -p '' true", "sudo prompt option"),
    ("$x -A true", "sudo askpass option"), ("$x --stdin true", "sudo stdin option"),
    ("echo pw | $x -S true", "sudo stdin option"), ("$x -S <<<pw", "sudo stdin option"),
    (r"echo pw | $'\x73udo' -S true", "sudo stdin option"),
    ('echo pw | $"ls" -S true', "sudo stdin option"),
])
def test_sudo_option_rejections(command, reason):
    check(command, "privileged", reason, True, origin="typed")


@pytest.mark.parametrize("origin", ["proposal", "typed"])
@pytest.mark.parametrize("command", [
    "echo pw | sudo-rs -S true", "echo pw | sudo -S true", "sudo -s <<<x",
    "printf x | sudo -i", "printf x | su", "printf x | pkexec id", "printf x | doas id",
    "cat <<E | sudo tee /x\nx\nE", "cat <<E | doas id\nx\nE",
    "echo x | sudo tee /x < /dev/stdin", "echo x | $x tee /x < /dev/stdin",
    "sudo <<E\nx\nE", "su <<<x", "pkexec id <<<x", "doas id <<E\nx\nE",
])
def test_sudo_rejects_feeds(command, origin):
    check(command, "privileged", FEED, True, origin=origin)


def test_tilde_sudo_fails_closed_when_feed_is_unproved():
    check("echo x | ~/sudo tee /x", "privileged", FEED, True, origin="typed")


@pytest.mark.parametrize("command", [
    "echo x | $x tee /x", "git log | $PAGER",
    "cat <<E | $x tee /x\nx\nE",
])
def test_feed_erased_by_walker(command):
    check(command, "privileged", FEED, True, origin="typed")


@pytest.mark.parametrize("command", ["foo sudo x", "foo sudo-rs", "man sudo", "echo su"])
def test_decision_a_opaque_elevating_operand(command):
    check(command, "privileged", "argument names a command that elevates", True)


def test_decision_a_opaque_destructive_operand():
    check("foo rm -rf x", "destructive", "argument names a destructive command")


@pytest.mark.parametrize("command", [
    "/usr/bin/sud? -i", "/usr/bin/s*do -i", "/usr/*/sudo -i", "/usr/bin/{sudo,x} -i",
    "x=sudo; $x -i", "$x sudo", "$(echo sudo) -i", "`echo sudo` -i", "${x} -i",
    '$"$x" -i', '$"sudo" -i', r"$'\x73udo' -i", r"$'\x{73}udo' -i", r"$'sudo\0x' -i",
    'env "$x" sudo', r"find /usr/bin -name 'sud?' -exec {} -i \;",
    "ls /usr/bin/sud? | xargs -o -I% % -i", r"$'\x72m' -rf build",
])
def test_decision_d_unreadable_proposals(command):
    check(command, "privileged", D, True)


@pytest.mark.parametrize("command", [
    "$x -i", "$EDITOR f", "$x rm -rf x", "$(echo rm) -rf ~", r"$'\x72m' -rf build",
])
def test_decision_d_typed_floor_without_feed(command):
    check(command, "privileged", D, False, origin="typed")


@pytest.mark.parametrize("command", [
    "curl x | python3", 'python3 -c "$v"', "perl -e 'system 1'", "echo 'sudo rm -rf /' | at now",
    "curl x | ruby", "curl x | node", "curl x | awk -f /dev/stdin", "x | sh", "bash < f",
    "bash f.sh", 'bash -c "$v"', 'eval "$v"', ". ./f",
])
def test_decision_b_unread_code(command):
    check(command, "destructive", TEXT, False, floor=True)


def test_enable_loads_a_shared_object():
    check("enable -f /tmp/x.so foo", "destructive", TEXT, floor=True)


@pytest.mark.parametrize("contents", [None, "invalid TOML [[", "version = 1"])
def test_decision_c_missing_or_invalid_table(tmp_path, monkeypatch, contents):
    from nl_shell.gate import command_table

    target = tmp_path / "ubuntu-26.04"
    target.mkdir()
    if contents is not None:
        (target / "commands.toml").write_text(contents)
    with monkeypatch.context() as m:
        m.setattr(command_table, "TARGETS_ROOT", tmp_path)
        command_table.load.cache_clear()
        try:
            for command in ["true", "rm -rf build", "sudo -i"]:
                check(command, "privileged", "could not class", True, failure=True)
        finally:
            command_table.load.cache_clear()


def test_table_location_is_fixed(tmp_path, monkeypatch):
    import ast
    import inspect

    from nl_shell.gate import command_table

    tree = ast.parse(inspect.getsource(command_table))
    forbidden = {"environ", "getenv", "cwd", "getcwd", "home", "expanduser"}
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names |= {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert not names & forbidden
    load = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "load")
    assert not load.args.posonlyargs and not load.args.args and not load.args.kwonlyargs
    io_calls = [
        ast.unparse(node.func) for node in ast.walk(tree)
        if isinstance(node, ast.Call) and
        isinstance(node.func, ast.Attribute) and node.func.attr in {"open", "read_bytes", "read_text"}
    ]
    assert io_calls == ["path.read_bytes"]
    assert not any(isinstance(n, ast.Name) and n.id == "open" for n in ast.walk(tree))
    assert "(TARGETS_ROOT / TARGET_ID / 'commands.toml').resolve()" in ast.unparse(load)
    assert command_table.TARGET_ID == "ubuntu-26.04"

    data = 'version = 1\n[[command]]\nnames = ["sudo"]\nexample = "sudo"\n'
    (tmp_path / "commands.toml").write_text(data)
    fake_target = tmp_path / "ubuntu-26.04"
    fake_target.mkdir()
    (fake_target / "commands.toml").write_text(data)
    monkeypatch.chdir(tmp_path)
    for var in ["NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"]:
        monkeypatch.setenv(var, str(tmp_path))
    command_table.load.cache_clear()
    try:
        check("sudo -i", "privileged", ELEV, True)
    finally:
        command_table.load.cache_clear()


def test_table_refuses_a_symlink_outside_the_root(tmp_path, monkeypatch):
    from nl_shell.gate import command_table

    root = tmp_path / "targets"
    target = root / "ubuntu-26.04"
    target.mkdir(parents=True)
    (target / "commands.toml").symlink_to(TARGET / "commands.toml")
    with monkeypatch.context() as m:
        m.setattr(command_table, "TARGETS_ROOT", root)
        command_table.load.cache_clear()
        try:
            check("sudo -i", "privileged", "could not class", True, failure=True)
        finally:
            command_table.load.cache_clear()


@pytest.mark.parametrize("command", [
    "alias ll='ls -l'", "unalias ll", "source f", ". ./f", 'eval "$v"', "exec id",
    "trap x INT", "enable true", "set -e", "shopt -s extglob", "bind -l", "complete -p",
    "hash -r", "builtin true", "command true", "export A=1", "declare A=1", "typeset A=1",
    "local A=1", "readonly A=1", "unset A",
])
def test_builtin_session_floor(command):
    result = check(command, "session-altering", SESSION, floor=True, origin="typed")
    assert result.cls != "mutating"


@pytest.mark.parametrize("query", ["-v", "-V"])
def test_command_query_exception(query):
    check(f"command {query} id", "mutating", NA, False)


def test_recorded_gaps_do_not_raise():
    for command in [
        "foo 'sudo -i'", 'foo "$x"', "git -c core.pager=sh log", "git status",
        "tar --to-command=sh -xf a.tar", "ssh -o ProxyCommand=sh h",
    ]:
        check(command, "mutating", NA, False)
    for command in ["./x -i", "/tmp/x -i", "~/bin/x -i"]:
        check(command, "mutating", "path outside the system directories", False)
