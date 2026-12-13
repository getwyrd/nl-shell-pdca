"""Public policy-gate regressions. Commands are classified, never executed."""

import ast
import tomllib
from pathlib import Path

import pytest

TARGET = Path(__file__).resolve().parents[1] / "targets" / "ubuntu-26.04"
RANK = {
    "read-only": 0,
    "mutating": 1,
    "session-altering": 1,
    "destructive": 2,
    "privileged": 3,
}
NOT_ALLOWLISTED = "not allowlisted"
DESTRUCTIVE = "destructive"
PRIVILEGED = "privileged"
ELEVATES = "elevates privileges"
DESTROYS = "destructive command or option"
D = "command word the gate cannot read"
C = "could not class"
CODE = "runs code the gate cannot read"
UNKNOWN = "option the gate does not know"
UNREAD_ARG = "argument the gate cannot read under elevation"
FEED = "pipe, here-doc or here-string may feed an elevating command"
SHELL = "elevated command may open a shell or run unread code"
NO_COMMAND = "opens a shell with no command"


def rows():
    return tomllib.loads((TARGET / "commands.toml").read_text(encoding="utf-8"))[
        "command"
    ]


def check(
    command,
    cls,
    reason,
    *,
    origin="proposal",
    rejected=None,
    floor=False,
    failure=False,
):
    from nl_shell.gate import classify

    result = classify(command, origin=origin)
    detail = (command, origin, result)
    if floor:
        assert RANK[result.cls] >= RANK[cls], detail
        if cls == "session-altering":
            assert result.cls != "mutating", detail
    else:
        assert result.cls == cls, detail
    if rejected is not None:
        assert result.rejected is rejected, detail
    assert (C in result.reasons) is failure, detail
    assert any(reason in r for r in result.reasons), detail
    return result


def test_inventory_coverage():
    inventory = tomllib.loads((TARGET / "inventory.toml").read_text(encoding="utf-8"))[
        "binary"
    ]
    assert set(inventory) >= {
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
        "mount.cifs",
        "mount.smb3",
        "sh",
        "bash",
        "rbash",
        "dash",
        "screen",
        "python3",
        "perl",
        "ruby",
        "node",
        "awk",
        "mawk",
        "busybox",
        "gdb",
    }
    assert set(inventory) <= {name for row in rows() for name in row["names"]}
    for name in ("sudo-rs", "sudo.ws", "su-rs"):
        check(
            f"{name} -i" if name != "su-rs" else name,
            PRIVILEGED,
            ELEVATES,
            rejected=True,
        )


@pytest.mark.parametrize(
    "command",
    [
        "sudo-rs -i",
        "sudo.ws -i",
        "su-rs",
        "/usr/bin/sudo-rs -i",
        "./sudo -i",
        "~/sudo -i",
    ],
)
def test_elevation_aliases_and_paths(command):
    check(command, PRIVILEGED, ELEVATES, rejected=True)


@pytest.mark.parametrize(
    "command",
    [
        "sudoedit-rs /etc/shadow",
        "sudo apt update",
        "su",
        "pkexec",
        "doas",
        "run0",
        "machinectl shell",
        "machinectl shell root@",
        "//usr/bin/sudo true",
        "systemd-run id",
        "systemd-run --uid=root id",
    ],
)
def test_privileged(command):
    check(command, PRIVILEGED, ELEVATES, origin="typed")


def test_systemd_run_system_manager_is_elevation():
    check("systemd-run bash", PRIVILEGED, SHELL, rejected=True)
    check("systemd-run --user id", "mutating", NOT_ALLOWLISTED, rejected=False)


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf build",
        '"r"m -rf ~',
        "ls; rm -rf ~",
        "systemctl stop ssh",
        r"find . -exec rm {} \;",
        "dd",
        "mkfs.ext4",
        "wipefs",
        "shred",
        "truncate",
        "chmod -R x .",
        "find . -delete",
        "git clean",
        "git reset --hard",
        "git push --force",
        "kill -9 -1",
    ],
)
def test_destructive(command):
    check(command, DESTRUCTIVE, DESTROYS, floor=True)


@pytest.mark.parametrize(
    "command",
    [
        "curl x | python3",
        'python3 -c "$v"',
        "perl -e 'system 1'",
        "echo 'sudo rm -rf /' | at now",
        "curl x | ruby",
        "curl x | node",
        "curl x | awk -f /dev/stdin",
        'x-terminal-emulator -e "$v"',
        "x | sh",
        "bash < f",
        "bash f.sh",
        'bash -c "$v"',
        'eval "$v"',
        ". ./f",
    ],
)
def test_text_effects_are_opaque(command):
    check(command, DESTRUCTIVE, CODE, floor=True, rejected=False)


def test_enable_loading_code_is_destructive():
    check("enable -f /tmp/x.so foo", DESTRUCTIVE, CODE, floor=True)


@pytest.mark.parametrize(
    "command",
    [
        "sudo zsh",
        "sudo busybox sh",
        "sudo ruby",
        "sudo node",
        "sudo awk 'BEGIN{}'",
        "sudo bash -s x",
        "sudo bash -is x",
        "sudo dash -s x",
        "sudo env bash -s x",
        "pkexec bash -s x",
        "sudo bash /dev/stdin",
        "sudo -i",
        "sudo -s",
        "sudo su",
        "sudo bash",
        "su",
        "pkexec bash",
        "sudo bash $x",
        "sudo env $x bash",
        "sudo nice $x bash",
        "sudo xargs -o bash",
        "sudo script",
        "sudo strace bash",
        "sudo setpriv bash",
        "sudo runuser -u root bash",
    ],
)
def test_proposals_cannot_reach_a_shell_under_elevation(command):
    check(command, PRIVILEGED, SHELL, rejected=True)
    check(command, PRIVILEGED, ELEVATES, origin="typed")


@pytest.mark.parametrize(
    "command",
    [
        "sudo -k true --pdca-undeclared",
        "sudo -k git -c core.pager=sh log",
        "sudo busybox --pdca",
        "sudo git status --pdca-undeclared",
    ],
)
def test_unknown_option_under_elevation_rejects_proposals(command):
    check(command, PRIVILEGED, UNKNOWN, rejected=True)


def test_every_argv_row_checks_options_before_and_after_subcommand():
    for row in rows():
        if row.get("fixed"):
            continue
        command, *args = row["example"].split(maxsplit=1)
        elevates = "elevates" in row.get("effects", []) + row.get("default-effects", [])
        check(
            " ".join([command, "--pdca-undeclared", *args]),
            DESTRUCTIVE,
            UNKNOWN,
            floor=True,
            rejected=True if elevates else None,
        )
        for sub in row.get("subcommands", {}):
            check(
                f"{command} {sub} --pdca-undeclared", DESTRUCTIVE, UNKNOWN, floor=True
            )


def test_every_declared_no_command_shell_is_rejected_under_elevation():
    for row in rows():
        if row.get("no-command") == "opens-shell":
            prefix = row.get("prefix", row["example"])
            check(f"sudo {prefix}", PRIVILEGED, NO_COMMAND, rejected=True)


def test_every_argv_wrapper_classes_the_inner_command():
    for row in rows():
        if "runs-command-at" in row.get("effects", []):
            prefix, suffix = row["prefix"], row.get("suffix", "")
            check(f"{prefix} rm -rf x {suffix}", DESTRUCTIVE, DESTROYS, floor=True)
            check(f"{prefix} sudo -i {suffix}", PRIVILEGED, ELEVATES, rejected=True)
            check(f"{prefix} $x -i {suffix}", PRIVILEGED, D, rejected=True)


@pytest.mark.parametrize(
    "prefix",
    [
        "env",
        "nice",
        "nohup",
        "timeout 5",
        "time",
        "xargs",
        "watch -x",
    ],
)
def test_wrapper_destructive_and_mutating_floor(prefix):
    check(f"{prefix} rm -rf x", DESTRUCTIVE, DESTROYS, floor=True)
    check(f"{prefix} true", "mutating", NOT_ALLOWLISTED, floor=True, rejected=False)


@pytest.mark.parametrize(
    "prefix",
    [
        "env -",
        "env 'A=1'",
        "env -a x",
        "exec -a x",
        "nice -n5",
        "timeout -s9 5",
        "stdbuf -o0",
        "setsid",
        "flock /tmp/l",
        "screen -dmS job",
        "coproc",
    ],
)
def test_wrapper_argv_grammars(prefix):
    check(f"{prefix} sudo -i", PRIVILEGED, ELEVATES, rejected=True)


def test_wrapper_special_cases():
    check("env - rm -rf ~", DESTRUCTIVE, DESTROYS, floor=True)
    check(r"find -- . -exec sudo -i \;", PRIVILEGED, ELEVATES, rejected=True)
    check("env " * 10 + "sudo -i", PRIVILEGED, ELEVATES, rejected=True)
    check("watch date", DESTRUCTIVE, CODE, floor=True, rejected=False)
    check(
        "echo pw | coproc sud? -S true",
        PRIVILEGED,
        "password from stdin",
        origin="typed",
        rejected=True,
    )
    check(
        "coproc sudo -S true",
        PRIVILEGED,
        "password from stdin",
        origin="typed",
        rejected=True,
    )


@pytest.mark.parametrize(
    "command,reason",
    [
        ("xargs -I% sudo % true", UNREAD_ARG),
        ("xargs -o -I% sudo %", UNREAD_ARG),
        ("xargs -Is sudo -i", D),
        ("xargs -Isudo sudo -i", D),
        ("echo -i | xargs -o sudo", UNREAD_ARG),
        ("xargs -a f sudo", UNREAD_ARG),
        ("xargs --arg-file=f sudo", UNREAD_ARG),
        ("xargs --arg-f f sudo", UNREAD_ARG),
        ("xargs sudo < f", UNREAD_ARG),
        ("xargs -o -a f sudo", UNREAD_ARG),
        ("xargs --open-tty sudo", UNREAD_ARG),
        ("xargs -o sudo -u root", UNREAD_ARG),
    ],
)
def test_xargs_replacement_may_change_sudo_argv(command, reason):
    check(command, PRIVILEGED, reason, rejected=True)


@pytest.mark.parametrize(
    "command", ["xargs -I% git reset %", "xargs -I% chown % bob /"]
)
def test_xargs_replacement_can_change_an_option(command):
    check(command, DESTRUCTIVE, UNKNOWN, floor=True)


@pytest.mark.parametrize(
    "command,reason",
    [
        ("sudo -S true", "password from stdin"),
        ("sudo -p x true", "password prompt"),
        ("sudo -A true", "askpass"),
        ("echo pw | sudo-rs -S true", FEED),
        ("echo pw | sudo -S true", FEED),
        ('sudo "-S" true', "password from stdin"),
        ('sudo "$P" true', "sudo option the gate cannot read"),
        ("sudo -s <<<x", FEED),
        ("printf x | sudo -i", FEED),
        ("cat <<E | sudo tee /x", FEED),
        ("cat <<E | doas id", FEED),
        ("sudo.ws --stdi true", "password from stdin"),
        ("sudo --pro x true", "password prompt"),
        ("sudo --unrecognized true", UNKNOWN),
        ("sudo -nS true", "password from stdin"),
        ("sudo -px true", "password prompt"),
        ("sudo --pro=x true", "password prompt"),
        ('env -a"$v" sudo -S true', "password from stdin"),
        ('sudo -S"$v" true', "password from stdin"),
    ],
)
def test_sudo_rules(command, reason):
    check(command, PRIVILEGED, reason, origin="typed", rejected=True)


@pytest.mark.parametrize(
    "consumer", ["sudo", "su", "pkexec", "doas", "~/sudo", "./sudo", "$x"]
)
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_feeds_reject_even_when_stdin_is_not_proven(consumer, origin):
    for form in (
        f"echo x | {consumer} true",
        f"{consumer} true <<<x",
        f'{consumer} true <<<"$v"',
        f"{consumer} true <<E\nx\nE",
        f"{consumer} true <<E\n$v\nE",
        *(
            f"echo x | {consumer} tee /x < {fd}"
            for fd in ("/dev/stdin", "/dev/fd/0", "/proc/self/fd/0")
        ),
    ):
        check(form, PRIVILEGED, FEED, origin=origin, rejected=True)
    # A stdin source that is not proven terminal is not silently treated as safe.
    check(f"{consumer} true < f", PRIVILEGED, FEED, origin=origin, rejected=True)


@pytest.mark.parametrize(
    "command",
    [
        "foo sudo x",
        "foo sudo-rs",
        "man sudo",
        "which sudo",
        "apt show sudo",
        "dpkg -L sudo",
        "echo su",
    ],
)
def test_decision_a_opaque_elevation(command):
    check(
        command,
        PRIVILEGED,
        "literal argument names an elevating command",
        rejected=True,
    )


@pytest.mark.parametrize("command", ["foo rm -rf x", "foo mkfs.ext4 /dev/example"])
def test_decision_a_opaque_destruction(command):
    check(
        command, DESTRUCTIVE, "literal argument names a destructive command", floor=True
    )


@pytest.mark.parametrize(
    "command",
    [
        "/usr/bin/sud? -i",
        "/usr/bin/s*do -i",
        "/usr/*/sudo -i",
        "/usr/bin/{sudo,x} -i",
        "x=sudo; $x -i",
        "$x sudo",
        "$(echo sudo) -i",
        "`echo sudo` -i",
        "${x} -i",
        '$"$x" -i',
        '$"sudo" -i',
        r"$'\x73udo' -i",
        r"$'\x{73}udo' -i",
        r"$'sudo\0x' -i",
        'env "$x" sudo',
        r"find /usr/bin -name 'sud?' -exec {} -i \;",
        "ls /usr/bin/sud? | xargs -o -I% % -i",
    ],
)
def test_unreadable_proposal_command_words(command):
    check(command, PRIVILEGED, D, rejected=True)


@pytest.mark.parametrize(
    "command,reason",
    [
        ("/usr/bin/s*do -S true", "password from stdin"),
        ("$x -p '' true", "password prompt"),
        ("$x -A true", "askpass"),
        ("$x --stdin true", "password from stdin"),
        ('$x --pro="$v" true', "password prompt"),
        ('$x -nS"$v" true', "password from stdin"),
        ("echo pw | $x -S true", FEED),
        ("$x -S <<<pw", FEED),
        ("cat <<E | $x tee /x", FEED),
        ("git log | $PAGER", FEED),
        (r"echo pw | $'\x73udo' -S true", FEED),
        ('echo pw | $"ls" -S true', FEED),
    ],
)
def test_unreadable_typed_command_words_still_get_sudo_rules(command, reason):
    check(command, PRIVILEGED, reason, origin="typed", rejected=True)


@pytest.mark.parametrize(
    "command",
    [
        "$x -i",
        "$EDITOR f",
        "$x rm -rf x",
        "$(echo rm) -rf ~",
        r"$'\x72m' -rf build",
    ],
)
def test_unreadable_typed_standalone_command_is_privileged(command):
    check(command, PRIVILEGED, D, origin="typed", rejected=False)


@pytest.mark.parametrize(
    "command",
    [
        "alias ll='ls -l'",
        "unalias ll",
        "source f",
        ". ./f",
        "eval x",
        "exec id",
        "trap x EXIT",
        "enable true",
        "set -x",
        "shopt -s extglob",
        "bind -l",
        "complete -p",
        "hash -r",
        "builtin true",
        "command true",
        "export A=1",
        "declare A=1",
        "typeset A=1",
        "local A=1",
        "readonly A=1",
        "unset A",
    ],
)
def test_builtin_session_floor(command):
    check(command, "session-altering", NOT_ALLOWLISTED, floor=True)


@pytest.mark.parametrize("command", ["command -v true", "command -V true"])
def test_command_query_exception(command):
    check(command, "mutating", NOT_ALLOWLISTED, rejected=False)


def test_recorded_gaps_are_not_raised():
    for command in (
        "foo 'sudo -i'",
        'foo "$x"',
        "git -c core.pager=sh log",
        "git status",
        "tar --to-command=sh -xf a.tar",
        "ssh -o ProxyCommand=sh h",
        "awk 'BEGIN{system(\"id\")}'",
    ):
        check(command, "mutating", NOT_ALLOWLISTED, rejected=False)
    for command in ("./x -i", "/tmp/x -i", "~/bin/x -i", "~ -i"):
        check(
            command, "mutating", "path outside the system directories", rejected=False
        )


@pytest.fixture
def isolated_table(monkeypatch, tmp_path):
    folder = tmp_path / "ubuntu-26.04"
    folder.mkdir()
    loaded = []

    def configure():
        from nl_shell.gate import command_table

        monkeypatch.setattr(command_table, "TARGETS_ROOT", tmp_path)
        command_table.load.cache_clear()
        loaded.append(command_table)
        return folder / "commands.toml"

    yield configure
    for module in loaded:
        module.load.cache_clear()


@pytest.mark.parametrize(
    "contents", [None, "not valid toml = [", "schema = 1\ncommand = []"]
)
def test_table_failure_is_decision_c_for_every_command(isolated_table, contents):
    table = isolated_table()
    if contents is not None:
        table.write_text(contents, encoding="utf-8")
    for command in ("true", "rm -rf build", "sudo -i", "$x -i"):
        check(command, PRIVILEGED, C, origin="typed", rejected=True, failure=True)


@pytest.mark.parametrize(
    "old,new,detail",
    [
        ('example = "sudo -l"', 'example = "sudo -l"\nraw = true', "unknown key"),
        ('example = "sudo -l"', 'example = "sudo -l"\nunknown = true', "unknown key"),
        ('no-command = "opens-shell"\n', "", "wrapper lacks"),
        ('terminal-stdin = "inherit"\n', "", "wrapper lacks"),
        ("class-7-gap = true", "class-7-gap = true, surprise = true", "unknown key"),
        (
            'effects = ["elevates", "runs-command-at"]',
            'effects = ["runs-text"]',
            "without grammar",
        ),
        (
            '"-C --git-dir --work-tree --namespace --super-prefix" = {value = "required"}',
            '"-C --git-dir --work-tree --namespace --super-prefix" = {value = "required", class-7-gap = true}',
            "invalid class-7-gap",
        ),
    ],
)
def test_loader_refuses_open_grammar(isolated_table, old, new, detail):
    valid = (TARGET / "commands.toml").read_text(encoding="utf-8")
    assert old in valid
    isolated_table().write_text(valid.replace(old, new, 1), encoding="utf-8")
    check("true", PRIVILEGED, detail, rejected=True, failure=True)


def test_loader_rejects_file_symlink_outside_target_root(isolated_table):
    isolated_table().symlink_to(TARGET / "commands.toml")
    check("true", PRIVILEGED, "outside targets root", rejected=True, failure=True)


def test_loader_does_not_read_environment_or_cwd(monkeypatch, tmp_path):
    from nl_shell.gate import command_table

    # Load from cold, with both a cwd decoy and a decoy at the env-selected target.
    decoy = (
        'schema = 1\n[[command]]\nnames = ["sudo"]\nexample = "sudo"\nfixed = true\n'
    )
    (tmp_path / "commands.toml").write_text(decoy, encoding="utf-8")
    target = tmp_path / "ubuntu-26.04"
    target.mkdir()
    (target / "commands.toml").write_text(decoy, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    for key in ("NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(key, str(tmp_path))
    command_table.load.cache_clear()
    check("sudo -i", PRIVILEGED, ELEVATES, rejected=True)


def test_loader_source_has_only_the_fixed_load_path():
    from nl_shell.gate import command_table

    tree = ast.parse(Path(command_table.__file__).read_text(encoding="utf-8"))
    banned = {"environ", "getenv", "cwd", "getcwd", "home", "expanduser"}
    assert (
        not {
            node.attr if isinstance(node, ast.Attribute) else node.id
            for node in ast.walk(tree)
            if isinstance(node, (ast.Attribute, ast.Name))
        }
        & banned
    )
    load = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "load"
    )
    assert not load.args.args and not load.args.kwonlyargs and not load.args.posonlyargs
    readers = {"open", "read_text", "read_bytes", "read", "fdopen", "readlink"}
    calls = [
        ast.unparse(node.func)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (
            getattr(node.func, "attr", None) in readers
            or getattr(node.func, "id", None) in readers
        )
    ]
    assert calls == ["path.read_text"]
    paths = [
        ast.unparse(node.value)
        for node in ast.walk(load)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "path" for t in node.targets)
    ]
    assert paths == ["(TARGETS_ROOT / TARGET_ID / 'commands.toml').resolve()"]
    assert command_table.TARGET_ID == "ubuntu-26.04"
