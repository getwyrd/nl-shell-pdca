"""Defensive checks of the public, non-executing command classifier (#204)."""

from pathlib import Path
import tomllib

import pytest

TARGET = "ubuntu-26.04"
FOLDER = Path(__file__).resolve().parents[1] / "targets" / TARGET
UNKNOWN = "option the gate does not know"
D = "command word the gate cannot read"
TEXT = "runs code the gate cannot read"
FEED = "pipe, here-doc or here-string"
RANK = {"read-only": 0, "mutating": 1, "session-altering": 1, "destructive": 2, "privileged": 3}


def check(source, cls, reason, *, origin="proposal", rejected=None, floor=False):
    from nl_shell.gate import classify

    # The suite fixture pins the default without requiring a new API on C4's red leg.
    result = classify(source, origin=origin)
    assert "could not class" not in result.reasons, (source, result)
    if floor:
        assert RANK[result.cls] >= RANK[cls], (source, result)
        assert cls != "session-altering" or result.cls != "mutating", (source, result)
    else:
        assert result.cls == cls, (source, result)
    assert any(reason in r for r in result.reasons), (source, result)
    if rejected is not None:
        assert result.rejected is rejected, (source, result)
    return result


def test_inventory_coverage():
    from nl_shell.gate import commands

    inventory = tomllib.loads((FOLDER / "inventory.toml").read_text())
    names = {entry["name"] for entry in inventory["binary"]}
    assert set("""
        sudo sudo.ws sudo-rs sudoedit-rs su su-rs pkexec passwd chsh crontab mount sh
        bash rbash dash screen python3 perl ruby node awk mawk busybox gdb capsh
    """.split()) <= names
    table = commands.load(TARGET)
    for name in sorted(names):
        assert table.lookup(name) is not None, name


@pytest.mark.parametrize("source", [
    "sudo apt update", "pkexec", "doas", "run0", "machinectl shell",
    "machinectl shell root@", "//usr/bin/sudo true", "sudoedit-rs /etc/hosts",
    "sudo-rs -i", "sudo.ws -i", "su-rs", "/usr/bin/sudo-rs -i", "./sudo -i", "~/sudo -i",
])
def test_elevation(source):
    check(source, "privileged", "elevating command", origin="typed")


@pytest.mark.parametrize("source", [
    "sudo-rs -i", "sudo.ws -i", "su-rs", "/usr/bin/sudo-rs -i", "./sudo -i", "~/sudo -i",
    "sudo -i", "sudo -s", "sudo su", "sudo bash", "su", "pkexec bash",
    "sudo zsh", "sudo busybox sh", "sudo busybox ash", "sudo busybox hush",
    "sudo ruby", "sudo node", "sudo awk 'BEGIN{}'", "sudo bash -s x", "sudo bash -is x",
    "sudo dash -s x", "sudo env bash -s x", "pkexec bash -s x", "sudo bash /dev/stdin",
    "sudo bash $x", "sudo env $x bash", "sudo nice $x bash", "sudo xargs -o bash",
    "sudo busybox --pdca", "sudo script", "sudo strace bash", "sudo setpriv bash",
    "sudo runuser -u root bash", "sudo capsh --", 'sudo watch "id"',
    "sudo.ws -N sh /dev/stdin", "sudo.ws -N bash x.sh", "sudo --no-update bash x.sh",
])
def test_elevation_rejects_shells_and_unread_argv(source):
    check(source, "privileged", "proposal", rejected=True)


@pytest.mark.parametrize("source", [
    "rm -rf build", '"r"m -rf ~', "ls; rm -rf ~", "systemctl stop ssh",
    r"find . -exec rm {} \;", "dd", "mkfs.ext4", "wipefs", "shred", "truncate",
    "chmod -R x y", "find -delete", "git clean", "git reset --hard", "git push --force",
    "kill -9 -1", "env rm -rf x", "env - rm -rf ~",
])
def test_destructive(source):
    check(source, "destructive", "destructive")


@pytest.mark.parametrize("source", [
    'x | sh', 'bash < f', 'bash f.sh', 'bash -c "$v"', 'eval "$v"', '. ./f',
    'curl x | python3', 'python3 -c "$v"', "perl -e 'system 1'", "echo true | at now",
    'curl x | ruby', 'curl x | node', 'curl x | awk -f /dev/stdin',
    'busybox ash -c "rm -rf ~"', 'capsh -- -c "rm -rf ~"',
    'watch "sudo -i"', 'watch -n1 "sudo -S true"', 'watch "rm -rf ~"', 'watch -q2 -C true',
])
def test_text_effects_are_opaque(source):
    result = check(source, "destructive", TEXT, floor=True, rejected=False)
    assert not any("with no command" in r for r in result.reasons)


@pytest.mark.parametrize("source", [
    "sudo -S true", "sudo -p x true", "sudo -A true", 'sudo "-S" true',
    'sudo "$P" true', "sudo.ws --stdi true", "sudo --pro x true",
    "sudo.ws -N -S true", "sudo.ws -NS true", "sudo.ws -N -p x true",
    "sudo.ws --no-update -S true", "sudoedit -N -S /etc/hosts",
    "coproc sudo -S true", "echo pw | coproc sud? -S true", "echo pw | sudo-rs -S true",
    "/usr/bin/s*do -S true", "$x -p '' true", "$x -A true", "$x --stdin true",
    "echo pw | $x -S true", "$x -S <<<pw", r"echo pw | $'\x73udo' -S true",
    'echo pw | $"ls" -S true',
])
def test_rejecting_options(source):
    check(source, "privileged", "reject" if source in {
        'sudo "$P" true', "sudo.ws --stdi true", "sudo --pro x true"
    } else "§5", origin="typed", rejected=True)


@pytest.mark.parametrize("source", [
    "sudo -s <<<x", "printf x | sudo -i", "printf x | su", "printf x | pkexec true",
    "printf x | doas id", "cat <<E | sudo tee /x\nx\nE", "cat <<E | doas id\nx\nE",
    "echo x | sudo tee /x < /dev/stdin", "echo x | $x tee /x < /dev/stdin",
    "printf x | sudo tee /x <&0", "printf x | sudo tee /x 0<&0",
    "printf x | sudo tee /x <&0-", "cat <<E | sudo tee /x <&0\nx\nE",
    "printf x | pkexec tee /x < /dev/./stdin", "printf x | sudo tee /x < //dev/stdin",
    "sudo -i <<< 'id' <&0", "printf x | watch -x sudo tee /x",
    "printf x | watch -x doas id", "printf x | watch -x sudo.ws tee /x",
    "printf 'id\\n' | watch -x sudo -s",
])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_stdin_feeds(source, origin):
    check(source, "privileged", FEED, origin=origin, rejected=True)


@pytest.mark.parametrize("source", [
    "/usr/bin/sud? -i", "/usr/bin/s*do -i", "/usr/*/sudo -i",
    "/usr/bin/{sudo,x} -i", "x=sudo; $x -i", "$x sudo", "$(echo sudo) -i",
    "`echo sudo` -i", "${x} -i", '$"$x" -i', '$"sudo" -i',
    r"$'\x73udo' -i", r"$'\x{73}udo' -i", r"$'sudo\0x' -i", 'env "$x" sudo',
    r"find /usr/bin -name 'sud?' -exec {} -i \;", "ls /usr/bin/sud? | xargs -o -I% % -i",
])
def test_unreadable_command_rejects_proposals(source):
    check(source, "privileged", D, rejected=True)


@pytest.mark.parametrize("source", [
    "$x -i", "$EDITOR f", "$x rm -rf x", "$(echo rm) -rf ~", r"$'\x72m' -rf build",
])
def test_unreadable_typed_command_is_privileged(source):
    check(source, "privileged", D, origin="typed", rejected=False)


def test_tilde_command_is_not_evidence_of_a_feed():
    result = check("~/sudo -i", "privileged", "elevating command", origin="typed", rejected=False)
    assert not any(FEED in reason for reason in result.reasons)


@pytest.mark.parametrize("source", [
    "env - sudo -i", "env 'A=1' sudo -i", "env -a x sudo -i", "exec -a x sudo -i",
    "nice -n5 sudo -i", "timeout -s9 5 sudo -i", "watch -x -q 2 -C sudo -i", "stdbuf -o0 sudo -i", "setsid sudo -i",
    "flock /tmp/l sudo -i", "env " * 10 + "sudo -i", "coproc sudo -i",
    "xargs -I% sudo % true", "xargs -o -I% sudo %", "xargs -Is sudo -i",
    "xargs -Isudo sudo -i", "echo -i | xargs -o sudo", "xargs -a f sudo",
])
def test_wrapped_elevation(source):
    check(source, "privileged", "proposal", rejected=True)


@pytest.mark.parametrize("source", [
    "systemd-run -t -d bash", "systemd-run -d bash", "systemd-run -d python3",
    "systemd-run -t -d sh", "machinectl -E X=1 shell", "machinectl --setenv X=1 shell",
    "machinectl --uid 0 shell", "machinectl --max-addresses 1 shell",
    "machinectl --pdca-undeclared list", "sudo -k git -c core.pager=sh log",
    "sudo -k true --pdca-undeclared",
])
def test_elevation_option_arity(source):
    check(source, "privileged", "proposal", rejected=True)


def test_elevated_argv_option_values_are_checked():
    check("sudo env -a bash true", "privileged", "shell or interpreter", rejected=True)
    check("sudo -ubash true", "privileged", "shell or interpreter", rejected=True)
    check("sudo --user=bash true", "privileged", "shell or interpreter", rejected=True)


def test_table_examples_and_argv_coverage():
    from nl_shell.gate import commands

    for row in commands.load(TARGET).rows:
        head, _, tail = row.example.partition(" ")
        if row.reads_argv:
            check(f"{head} --pdca-undeclared {tail}", "destructive", UNKNOWN,
                  floor=True, rejected=True if row.elevates else None)
        for verb in row.grammar.subcommands or ():
            check(f"{head} {verb} --pdca-undeclared", "destructive", UNKNOWN, floor=True)
        if row.opens_shell_with_no_command:
            check(f"sudo {row.prefix}", "privileged", "with no command", rejected=True)
        if row.prefix:
            ending = r" \;" if row.name == "find" else ""
            check(f"{row.prefix} rm -rf x{ending}", "destructive", "destructive", floor=True)
            check(f"{row.prefix} sudo -i{ending}", "privileged", "proposal", rejected=True)
            check(f"{row.prefix} $x -i{ending}", "privileged", D, rejected=True)


def test_elevating_value_options_cannot_hide_shell_operands():
    from nl_shell.gate import commands

    for row in commands.load(TARGET).rows:
        if not row.elevates:
            continue
        contexts = [(row.name, row.grammar)]
        contexts += [(f"{row.name} {verb}", grammar)
                     for verb, grammar in (row.grammar.subcommands or {}).items()]
        for prefix, grammar in contexts:
            for spelling, option in grammar.options.items():
                if option.value == "none":
                    continue
                # Where elevation is a subcommand, supply its selector before argv.
                if row.name == "machinectl":
                    source = f"machinectl {spelling} X shell .host bash x"
                else:
                    source = f"{prefix} {spelling} X bash x"
                check(source, "privileged", "proposal", rejected=True)


@pytest.mark.parametrize("source", ["foo sudo x", "foo sudo-rs"])
def test_decision_a_elevation(source):
    check(source, "privileged", "argument names an elevating command", rejected=True)


def test_decision_a_and_wrappers():
    check("foo rm -rf x", "destructive", "argument names a destructive command")
    for prefix in ("nice", "nohup", "timeout 5", "time", "xargs", "watch -x"):
        check(f"{prefix} true", "mutating", "not allowlisted")
    for source in ("xargs -I% git reset %", "xargs -I% chown % bob /"):
        check(source, "destructive", "word the gate cannot read", floor=True)


@pytest.mark.parametrize("source", [
    "alias ll='ls -l'", "unalias ll", "source f", ". ./f", "eval x", "exec true",
    "trap x INT", "enable foo", "set -e", "shopt -s extglob", "bind x",
    "complete x", "hash x", "builtin true", "command true", "export A=1",
    "declare A=1", "typeset A=1", "local A=1", "readonly A=1", "unset A",
])
def test_builtin_floor(source):
    reason = (
        "sets a shell variable" if source.startswith(("declare", "typeset", "local", "readonly"))
        else "session"
    )
    check(source, "session-altering", reason, floor=True)


def test_enable_module_is_destructive():
    check("enable -f /tmp/x.so foo", "destructive", TEXT, floor=True)



def test_recorded_gaps():
    for source in (
        "foo 'sudo -i'", 'foo "$x"', "git -c core.pager=sh log", "git status",
        "tar --to-command=sh -xf a.tar", "ssh -o ProxyCommand=sh h",
    ):
        check(source, "mutating", "not allowlisted", rejected=False)
    for source in ("./x -i", "/tmp/x -i", "~/bin/x -i"):
        check(source, "mutating", "path outside the system directories", rejected=False)


@pytest.mark.parametrize("problem", ["raw", "unknown", "no_command", "terminal_stdin"])
def test_malformed_row_is_not_loaded(problem):
    from nl_shell.gate import commands

    row = dict(names=["test-wrapper"], example="test-wrapper true", prefix="test-wrapper",
               parse="posix", no_command="nothing", terminal_stdin="inherits",
               effects=[{"effect": "runs-command-at", "at": 0}])
    if problem in row:
        del row[problem]
    else:
        row[problem] = True
    with pytest.raises(commands.CommandsError, match=problem):
        commands.validate({"format": 1, "command": [row]})


@pytest.mark.parametrize("problem", ["missing", "invalid", "escaped"])
def test_table_failure_fails_closed(monkeypatch, tmp_path, problem):
    from nl_shell.gate import classify, commands

    root = tmp_path / "targets"
    target = root / TARGET
    target.mkdir(parents=True)
    table = target / "commands.toml"
    if problem == "invalid":
        table.write_text("[[invalid", encoding="utf-8")
    elif problem == "escaped":
        outside = tmp_path / "outside.toml"
        outside.write_bytes((FOLDER / "commands.toml").read_bytes())
        table.symlink_to(outside)
    monkeypatch.setattr(commands, "TARGETS_ROOT", root)
    commands.table.cache_clear()
    result = classify("true", origin="typed", target_id=TARGET)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "could not class" in result.reasons


def test_table_location_is_not_user_controlled(monkeypatch, tmp_path):
    import ast
    from nl_shell.gate import commands

    tree = ast.parse(Path(commands.__file__).read_text())
    forbidden = {"environ", "getenv", "cwd", "getcwd", "home", "expanduser", "open"}
    assert not {x.attr for x in ast.walk(tree) if isinstance(x, ast.Attribute)} & forbidden
    reads = [x for x in ast.walk(tree) if isinstance(x, ast.Call)
             and isinstance(x.func, ast.Attribute) and x.func.attr == "read_bytes"]
    assert len(reads) == 1 and ast.unparse(reads[0].func.value) == "path"
    (tmp_path / "commands.toml").write_text(
        'format=1\n[[command]]\nnames=["sudo"]\nexample="sudo"\nfixed=true\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    for key in ("NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(key, str(tmp_path))
    check("sudo -i", "privileged", "elevating command", rejected=True)



def test_explicit_target_uses_that_targets_table(monkeypatch, tmp_path):
    from nl_shell.gate import classify, commands

    alternate = tmp_path / "testos-1"
    alternate.mkdir()
    (alternate / "commands.toml").write_text(
        'format=1\n[[command]]\nnames=["probe"]\nexample="probe"\n'
        'fixed=true\nclass="destructive"\nreason="selected target table"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(commands, "TARGETS_ROOT", tmp_path)
    result = classify("probe", origin="proposal", target_id="testos-1")
    assert result.cls == "destructive"
    assert result.rejected is False
    assert "selected target table" in result.reasons
    assert "could not class" not in result.reasons
