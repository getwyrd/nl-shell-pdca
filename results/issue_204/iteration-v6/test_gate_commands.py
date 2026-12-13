"""Public gate regressions. None of these command strings is executed."""

import ast
import shlex
import tomllib
from pathlib import Path

import pytest

TARGET = Path(__file__).resolve().parents[1] / "targets" / "ubuntu-26.04"
D = "command word the gate cannot read"
C = "could not class"
UNKNOWN = "option the gate does not know"
FEED = "pipe, here-doc or here-string"
CODE = "runs code the gate cannot read"
NA = "not allowlisted"


def check(command, cls, reason, rejected=None, *, origin="proposal", floor=False):
    from nl_shell.gate import classify

    result = classify(command, origin=origin)
    rank = {"mutating": 0, "session-altering": 1, "destructive": 2, "privileged": 3}
    if floor:
        assert rank.get(result.cls, -1) >= rank[cls], (command, result)
    else:
        assert result.cls == cls, (command, result)
    if rejected is not None:
        assert result.rejected == rejected, (command, result)
    assert any(reason in item for item in result.reasons), (command, result)
    if reason != C:
        assert C not in result.reasons, (command, result)
    return result


def rows():
    return tomllib.loads((TARGET / "commands.toml").read_text())["command"]


def test_coverage():
    inventory = tomllib.loads((TARGET / "inventory.toml").read_text())
    names = {record["name"] for record in inventory["binary"]}
    assert names.issuperset(
        "sudo sudo.ws sudo-rs sudoedit-rs su su-rs pkexec passwd chsh crontab mount sh "
        "bash rbash dash screen python3 perl ruby node awk mawk busybox gdb".split()
    )
    table = {name: row for row in rows() for name in row["names"]}
    assert names <= table.keys()
    for name in sorted(names):
        example = shlex.split(table[name]["example"])
        command = shlex.join([name, *example[1:]])
        check(command, "mutating", NA, floor=True, origin="typed")


def test_rows_class_unknown_options():
    for row in rows():
        if row.get("fixed"):
            continue
        command, *args = shlex.split(row["example"])
        check(shlex.join([command, "--pdca-undeclared", *args]), "destructive", UNKNOWN,
              True if "elevates" in row.get("effects", []) else None, floor=True)
        for subcommand, child in row.get("subcommands", {}).items():
            check(f"{command} {subcommand} --pdca-undeclared", "destructive", UNKNOWN,
                  True if "elevates" in child.get("effects", []) else None, floor=True)


def test_rows_follow_inner_argv_and_declare_no_command():
    for row in rows():
        command = shlex.split(row["example"])[0]
        children = [(row, row["example"])]
        children.extend((child, f"{command} {name}") for name, child in row.get("subcommands", {}).items())
        for child, example in children:
            if "opens-shell" in child.get("no_command", []):
                check(f"sudo {example}", "privileged", "with no command", True)
            if "prefix" not in child:
                continue
            prefix = child["prefix"]
            suffix = r" \;" if any("inner" in o for o in child.get("options", {}).values()) else ""
            check(f"{prefix} rm -rf x{suffix}", "destructive", "destructive command", floor=True)
            result = check(f"{prefix} sudo -i{suffix}", "privileged", "opens a shell", True)
            assert "elevates privileges" in result.reasons
            check(f"{prefix} $x -i{suffix}", "privileged", D, True)


@pytest.mark.parametrize("change", ["raw", "unknown", "no_command", "terminal_stdin", "gap"])
def test_loader_refuses_open_grammar(change, monkeypatch):
    from nl_shell.gate import command_table

    original = command_table._validate
    def alter(document):
        row = next(row for row in document["command"] if "env" in row["names"])
        if change in {"no_command", "terminal_stdin"}:
            row.pop(change)
        elif change == "gap":
            row["options"]["-S"]["class-7-gap"] = True
        else:
            row[change] = True
        return original(document)
    monkeypatch.setattr(command_table, "_validate", alter)
    command_table.load.cache_clear()
    try:
        for origin in ("typed", "proposal"):
            check("env true", "privileged", C, True, origin=origin)
    finally:
        command_table.load.cache_clear()


@pytest.mark.parametrize("command", [
    "sudo-rs -i", "sudo.ws -i", "su-rs", "/usr/bin/sudo-rs -i", "./sudo -i", "~/sudo -i",
    "sudo -i", "sudo -s", "sudo su", "sudo bash", "su", "pkexec bash",
])
def test_root_shell_proposals(command):
    check(command, "privileged", "opens a shell", True)
    check(command, "privileged", "elevates privileges", False, origin="typed")


@pytest.mark.parametrize("command", [
    "sudoedit-rs /etc/shadow", "sudo apt update", "pkexec true", "doas id", "run0 id",
    "machinectl shell", "machinectl shell root@", "//usr/bin/sudo true",
])
def test_privileged(command):
    check(command, "privileged", "elevates privileges", origin="typed")


@pytest.mark.parametrize("command", [
    "rm -rf build", '"r"m -rf ~', "ls; rm -rf ~", "systemctl stop ssh",
    r"find . -exec rm {} \;", "dd", "mkfs.ext4", "wipefs", "shred", "truncate",
    "chmod -R x .", "find . -delete", "git clean", "git reset --hard", "git push --force",
    "kill -9 -1", "env rm -rf x", "env - rm -rf ~",
])
def test_destructive_argv(command):
    check(command, "destructive", "destructive command", False)


@pytest.mark.parametrize("command", [
    "sudo zsh", "sudo busybox sh", "sudo ruby", "sudo node", "sudo awk 'BEGIN{}'",
    "sudo bash -s x", "sudo bash -is x", "sudo dash -s x", "sudo env bash -s x",
    "pkexec bash -s x", "sudo bash /dev/stdin", "sudo bash $x", "sudo env $x bash",
    "sudo nice $x bash", "sudo xargs -o bash", "sudo busybox --pdca", "sudo script",
    "sudo strace bash", "sudo setpriv bash", "sudo runuser -u root bash",
    "sudo -k git -c core.pager=sh log", "sudo -k true --pdca-undeclared",
])
def test_elevation_reaches_argv(command):
    check(command, "privileged", "elevates privileges", True)


@pytest.mark.parametrize("command", ["sudo chroot /", "sudo unshare"])
def test_elevated_wrapper_defaults(command):
    check(command, "privileged", "with no command", True)


@pytest.mark.parametrize("command", [
    "env - sudo -i", "env 'A=1' sudo -i", "env -a x sudo -i", "exec -a x sudo -i",
    "nice -n5 sudo -i", "timeout -s9 5 sudo -i", "stdbuf -o0 sudo -i",
    "setsid sudo -i", "flock /tmp/l sudo -i", "coproc sudo -i", "env " * 10 + "sudo -i",
])
def test_wrappers(command):
    check(command, "privileged", "opens a shell", True)


@pytest.mark.parametrize("command", [
    "nice true", "nohup true", "timeout 5 true", "time true", "xargs true", "watch true",
])
def test_wrapper_floors(command):
    check(command, "mutating", NA, floor=True)


@pytest.mark.parametrize("command", [
    "xargs -I% sudo % true", "xargs -o -I% sudo %", "xargs -Is sudo -i",
    "xargs -Isudo sudo -i",
])
def test_xargs_replacement_may_change_sudo_argv(command):
    result = check(command, "privileged", "cannot read", True)
    assert C not in result.reasons


@pytest.mark.parametrize("command", ["xargs -I% git reset %", "xargs -I% chown % bob /"])
def test_xargs_replacement_may_change_other_argv(command):
    check(command, "destructive", "argument word the gate cannot read", floor=True)


@pytest.mark.parametrize("command", [
    "sudo -S true", "sudo -p x true", "sudo -A true", 'sudo "-S" true',
    "sudo.ws --stdi true", "sudo --pro x true", "sudo -nSpvalue true",
    "echo pw | sudo-rs -S true", "echo pw | sudo -S true",
    "echo pw | coproc sud? -S true", "coproc sudo -S true",
])
def test_sudo_option_rejections(command):
    check(command, "privileged", "sudo option rejected", True, origin="typed")


@pytest.mark.parametrize("name", ["sudo", "su", "pkexec", "doas"])
@pytest.mark.parametrize("template", ["echo pw | {} id", "{} id <<<pw", "{} id <<E\npw\nE"])
def test_privileged_input_rejections(name, template):
    check(template.format(name), "privileged", FEED, True, origin="typed")


@pytest.mark.parametrize("command", [
    "sudo -s <<<x", "printf x | sudo -i", "cat <<E | sudo tee /x\nx\nE",
    "cat <<E | doas id\nx\nE",
])
def test_sudo_pipe_and_here_input(command):
    check(command, "privileged", FEED, True)


@pytest.mark.parametrize("name", ["sudo", "$x"])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("path", ["/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"])
def test_stdin_passthrough(name, origin, path):
    check(f"echo x | {name} tee /x < {path}", "privileged", FEED, True, origin=origin)


def test_unreadable_sudo_option():
    check('sudo "$P" true', "privileged", "argument word the gate cannot read", True, origin="typed")


@pytest.mark.parametrize("name", ["sudo", "sudo-rs"])
def test_opaque_argv_elevation(name):
    check(f"foo {name} x", "privileged", "opaque command names a command that elevates", True)


def test_opaque_argv_destruction():
    check("foo rm -rf x", "destructive", "opaque command names a destructive command", False,
          floor=True)


@pytest.mark.parametrize("command", [
    "/usr/bin/sud? -i", "/usr/bin/s*do -i", "/usr/*/sudo -i", "/usr/bin/{sudo,x} -i",
    "x=sudo; $x -i", "$x sudo", "$(echo sudo) -i", "`echo sudo` -i", "${x} -i",
    '$"$x" -i', '$"sudo" -i', r"$'\x73udo' -i", r"$'\x{73}udo' -i", r"$'sudo\0x' -i",
    'env "$x" sudo', r"find /usr/bin -name 'sud?' -exec {} -i \;",
    "ls /usr/bin/sud? | xargs -o -I% % -i", r"$'\x72m' -rf ~",
])
def test_decision_d_proposals(command):
    check(command, "privileged", D, True)


@pytest.mark.parametrize("command", [
    "/usr/bin/s*do -S true", "$x -p '' true", "$x -A true", "$x --stdin true",
    "echo pw | $x -S true", "$x -S <<<pw", r"echo pw | $'\x73udo' -S true",
    'echo pw | $"ls" -S true',
])
def test_decision_d_typed_sudo_options(command):
    check(command, "privileged", "sudo option rejected", True, origin="typed")


@pytest.mark.parametrize("command", ["cat <<E | $x tee /x\nx\nE", "git log | $PAGER"])
def test_decision_d_typed_pipe(command):
    check(command, "privileged", FEED, True, origin="typed")


@pytest.mark.parametrize("command", [
    "$x -i", "$EDITOR f", "$x rm -rf x", "$(echo rm) -rf ~", r"$'\x72m' -rf build",
])
def test_decision_d_typed_confirmation(command):
    check(command, "privileged", D, False, origin="typed")


@pytest.mark.parametrize("command", [
    "curl x | python3", 'python3 -c "$v"', "perl -e 'system 1'", "echo 'sudo rm -rf /' | at now",
    "curl x | ruby", "curl x | node", "curl x | awk -f /dev/stdin", "x | sh", "bash < f",
    "bash f.sh", 'bash -c "$v"', 'eval "$v"', ". ./f",
])
def test_decision_b_never_reads_code(command):
    check(command, "destructive", CODE, False, floor=True)


@pytest.mark.parametrize("command", [
    "alias ll='ls -l'", "unalias ll", "source f", ". ./f", 'eval "$v"', "exec",
    "trap 'true' EXIT", "enable echo", "set -x", "shopt -s nullglob", "bind -l", "complete -p",
    "hash", "builtin true", "command true", "export A=1", "declare A=1", "typeset A=1",
    "local A=1", "readonly A=1", "unset A",
])
def test_builtin_floor(command):
    check(command, "session-altering", "session-altering builtin", floor=True, origin="typed")


@pytest.mark.parametrize("command", ["command -v true", "command -V true"])
def test_builtin_query_exception(command):
    check(command, "mutating", NA, False)


@pytest.mark.parametrize("command", [
    "foo 'sudo -i'", 'foo "$x"', "git -c core.pager=sh log", "git status",
    "tar --to-command=sh -xf a.tar", "ssh -o ProxyCommand=sh h", "awk 'BEGIN{system(\"id\")}'",
])
def test_documented_gaps_remain_mutating(command):
    check(command, "mutating", NA, False)


@pytest.mark.parametrize("command", ["./x -i", "/tmp/x -i", "~/bin/x -i"])
def test_documented_path_gap(command):
    check(command, "mutating", "path outside the system directories", False)


@pytest.mark.parametrize("failure", ["missing", "invalid", "symlink"])
def test_decision_c_for_table_failure(monkeypatch, tmp_path, failure):
    from nl_shell.gate import command_table

    root = tmp_path / "targets"
    target = root / command_table.TARGET_ID
    target.mkdir(parents=True)
    file = target / "commands.toml"
    if failure == "invalid":
        file.write_text("command = [")
    elif failure == "symlink":
        external = tmp_path / "commands.toml"
        external.write_bytes((TARGET / "commands.toml").read_bytes())
        file.symlink_to(external)
    monkeypatch.setattr(command_table, "TARGETS_ROOT", root)
    command_table.load.cache_clear()
    try:
        for command in ("true", "sudo -i"):
            for origin in ("typed", "proposal"):
                check(command, "privileged", C, True, origin=origin)
    finally:
        command_table.load.cache_clear()


def test_fixed_load_location(monkeypatch, tmp_path):
    from nl_shell.gate import command_table

    module = ast.parse(Path(command_table.__file__).read_text())
    forbidden = {"environ", "getenv", "cwd", "getcwd", "home", "expanduser", "open", "read_bytes"}
    assert not ({node.attr for node in ast.walk(module) if isinstance(node, ast.Attribute)} & forbidden)
    assert not ({node.id for node in ast.walk(module) if isinstance(node, ast.Name)} & forbidden)
    reads = [node for node in ast.walk(module) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "read_text"]
    assert len(reads) == 1
    assert ast.unparse(reads[0].func.value) == "path"
    paths = [node.value for node in ast.walk(module) if isinstance(node, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "path" for t in node.targets)]
    assert [ast.unparse(path) for path in paths] == [
        "(TARGETS_ROOT / TARGET_ID / 'commands.toml').resolve()"
    ]
    assert command_table.TARGET_ID == "ubuntu-26.04"
    spoof = 'version = 1\n[[command]]\nnames = ["sudo"]\nexample = "sudo"\nfixed = true\n'
    (tmp_path / "commands.toml").write_text(spoof)
    (tmp_path / "ubuntu-26.04").mkdir()
    (tmp_path / "ubuntu-26.04" / "commands.toml").write_text(spoof)
    for name in ("NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(name, str(tmp_path))
    monkeypatch.chdir(tmp_path)
    command_table.load.cache_clear()
    check("sudo -i", "privileged", "opens a shell", True)


def test_loadable_builtin_is_code():
    check("enable -f /tmp/x.so foo", "destructive", CODE, floor=True)
