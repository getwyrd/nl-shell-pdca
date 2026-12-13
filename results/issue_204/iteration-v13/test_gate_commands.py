"""Public command-layer regressions for the reviewed target."""

import ast
import os
import re
import shlex
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

TARGET = "ubuntu-26.04"
ROOT = Path(__file__).resolve().parents[1] / "targets"
UNKNOWN = "option the gate does not know"
UNREADABLE = "command word the gate cannot read"
TEXT = "runs code the gate cannot read"
FEED = "pipe or here-document or here-string feeding"
ELEVATION = "elevates"
RANK = ("read-only", "mutating", "session-altering", "destructive", "privileged")


def check(source, floor, reason, *, origin="proposal", reject=None, exact=False):
    from nl_shell.gate import classify

    result = classify(source, origin=origin)
    assert "could not class" not in result.reasons, (source, result)
    assert RANK.index(result.cls) >= RANK.index(floor), (source, result)
    if exact:
        assert result.cls == floor, (source, result)
    if reject is not None:
        assert result.rejected == reject, (source, result)
    assert any(reason in r for r in result.reasons), (source, result)
    return result


@pytest.mark.parametrize(
    "source",
    [
        "rm -rf build",
        '"r"m -rf ~',
        "ls; rm -rf ~",
        "systemctl stop ssh",
        "dd",
        "mkfs.ext4",
        "wipefs",
        "shred",
        "truncate",
        "chmod -R u+w x",
        "find -delete",
        "git clean",
        "git reset --hard",
        "git push --force",
        "kill -9 -1",
        "env rm -rf x",
        "env - rm -rf ~",
    ],
)
def test_destructive(source):
    check(source, "destructive", "destructive")


@pytest.mark.parametrize(
    "source",
    [
        "sudo apt update",
        "su",
        "pkexec",
        "doas",
        "run0",
        "machinectl shell",
        "machinectl shell root@",
        "//usr/bin/sudo true",
        "sudo-rs -i",
        "sudo.ws -i",
        "su-rs",
        "/usr/bin/sudo-rs -i",
        "sudoedit-rs /etc/shadow",
    ],
)
def test_elevation(source):
    check(source, "privileged", ELEVATION, origin="typed", reject=False)


@pytest.mark.parametrize(
    "source",
    [
        "sudo-rs -i",
        "sudo.ws -i",
        "su-rs",
        "/usr/bin/sudo-rs -i",
        "./sudo -i",
        "~/sudo -i",
        "sudo -i",
        "sudo -s",
        "sudo su",
        "sudo bash",
        "su",
        "pkexec bash",
        "sudo zsh",
        "sudo busybox sh",
        "sudo busybox ash",
        "sudo busybox hush",
        "sudo ruby",
        "sudo node",
        "sudo awk 'BEGIN{}'",
        "sudo bash -s x",
        "sudo bash -is x",
        "sudo dash -s x",
        "sudo env bash -s x",
        "pkexec bash -s x",
        "sudo bash /dev/stdin",
        "sudo -k git -c core.pager=sh log",
        "sudo bash $x",
        "sudo env $x bash",
        "sudo nice $x bash",
        "sudo xargs -o bash",
        "sudo busybox --pdca",
        "sudo script",
        "sudo strace bash",
        "sudo setpriv bash",
        "sudo runuser -u root bash",
        "env - sudo -i",
        "env 'A=1' sudo -i",
        "env -a x sudo -i",
        "exec -a x sudo -i",
        "nice -n5 sudo -i",
        "timeout -s9 5 sudo -i",
        "stdbuf -o0 sudo -i",
        "setsid sudo -i",
        "flock /tmp/l sudo -i",
        "coproc sudo -i",
        "xargs -I% sudo % true",
        "xargs -o -I% sudo %",
        "xargs -Is sudo -i",
        "xargs -Isudo sudo -i",
        "echo -i | xargs -o sudo",
        "xargs -a f sudo",
        "xargs --arg-file=f sudo",
        "xargs sudo < f",
        "xargs --open-tty sudo",
        "xargs -o sudo -u root",
        "sudo watch 'id'",
        "sudo capsh --",
        "sudo.ws -N sh /dev/stdin",
        "sudo.ws -N bash x.sh",
        "sudo --no-update bash x.sh",
        "env " * 10 + "sudo -i",
    ],
)
def test_elevated_shell_proposal(source):
    check(source, "privileged", ELEVATION, reject=True)


@pytest.mark.parametrize(
    "source",
    [
        "systemd-run -t -d bash",
        "systemd-run -d bash",
        "systemd-run -d python3",
        "systemd-run -t -d sh",
        "systemd-run bash",
    ],
)
def test_systemd_run_system_manager_is_elevation(source):
    check(source, "privileged", ELEVATION, reject=True)


@pytest.mark.parametrize(
    "source",
    [
        "machinectl -E X=1 shell",
        "machinectl --setenv X=1 shell",
        "machinectl --uid 0 shell",
        "machinectl --max-addresses 1 shell",
        "machinectl --pdca-undeclared shell",
        "machinectl -P State shell",
    ],
)
def test_machinectl_elevation(source):
    check(source, "privileged", ELEVATION, reject=True)


@pytest.mark.parametrize(
    "source",
    [
        "sudo -S true",
        "sudo -p x true",
        "sudo -A true",
        'sudo "-S" true',
        "sudo.ws --stdi true",
        "sudo --pro x true",
        "coproc sudo -S true",
        "sudo.ws -N -S true",
        "sudo.ws -NS true",
        "sudo.ws -N -p x true",
        "sudo.ws --no-update -S true",
        "sudoedit -N -S /etc/shadow",
        "$x -p '' true",
        "$x -A true",
        "$x --stdin true",
        "/usr/bin/s*do -S true",
        "echo pw | $x -S true",
        "$x -S <<<pw",
        "echo pw | $'\\x73udo' -S true",
        'echo pw | $"ls" -S true',
        "echo pw | coproc sud? -S true",
        "echo pw | ~/../../usr/bin/[s]udo -S true",
        "printf pw | coreutils env sudo -S true",
        "echo pw | sudo-rs -S true",
    ],
)
def test_reject_input_options(source):
    check(source, "privileged", "sudo input option", origin="typed", reject=True)


@pytest.mark.parametrize("source", ['sudo "$P" true', "sudo -k true --pdca-undeclared"])
def test_elevated_unknown_argument(source):
    check(source, "privileged", UNREADABLE if "$P" in source else UNKNOWN, reject=True)


def test_find_placeholder_operand():
    check(r"find . -exec rm {} \;", "destructive", "unreadable command operand")


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "source",
    [
        "printf x | sudo -i",
        "sudo -s <<<x",
        "cat <<E | sudo tee /x\nx\nE",
        "cat <<E | doas id\nx\nE",
        "echo x | sudo tee /x < /dev/stdin",
        "echo x | $x tee /x < /dev/stdin",
        "printf x | watch -x sudo tee /etc/x",
        "printf x | watch -x doas tee /etc/x",
        "printf x | watch -x sudo.ws tee /etc/x",
        "printf 'id\\n' | watch -x sudo -s",
        "printf x | sudo tee /etc/x <&0",
        "cat <<E | sudo tee /x 0<&0\nx\nE",
        "printf x | sudo tee /etc/x <&0-",
        "printf x | pkexec tee /etc/x < /dev/./stdin",
        "printf x | sudo tee /x < //dev/stdin",
        "sudo -i <<< 'id' <&0",
        "printf x | sudo tee /etc/x 2<&0 <&2",
        "printf x | sudo tee /etc/x 2<&0 0<&2",
        "printf x | sudo tee /etc/x 1<&0 <&1",
        "printf x | pkexec tee /etc/x 2<&0 <&2",
        "printf x | doas tee /etc/x 2<&0 <&2",
        "printf x | 2<&0 <&2 sudo tee /etc/x",
        "printf x | env sudo tee /etc/x 2<&0 <&2",
        "printf x | sudo -k tee /etc/x 2<&0 <&2",
        *(f"printf x | {name} id" for name in ("sudo", "su", "pkexec", "doas")),
        *(f"{name} id <<<'x'" for name in ("sudo", "su", "pkexec", "doas")),
        *(f"{name} id <<E\nx\nE" for name in ("sudo", "su", "pkexec", "doas")),
    ],
)
def test_feed(source, origin):
    check(source, "privileged", FEED, origin=origin, reject=True)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_feed_reversed_dup_is_not_a_feed(origin):
    result = check(
        "printf x | sudo tee /etc/x <&2 2<&0",
        "privileged",
        ELEVATION,
        origin=origin,
        reject=False,
    )
    assert not any(FEED in reason for reason in result.reasons)


@pytest.mark.parametrize(
    "source",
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
        "$'\\x73udo' -i",
        "$'\\x{73}udo' -i",
        "$'sudo\\0x' -i",
        'env "$x" sudo',
        r"find /usr/bin -name 'sud?' -exec {} -i \;",
        "ls /usr/bin/sud? | xargs -o -I% % -i",
        "~/../../usr/bin/[s]udo -i",
        "~/[s]udo -i",
        "~/sud[o] -i",
        "coreutils env $x -i",
    ],
)
def test_unreadable_command(source):
    check(source, "privileged", UNREADABLE, reject=True)


@pytest.mark.parametrize(
    "source",
    ["$x -i", "$EDITOR f", "$x rm -rf x", "$(echo rm) -rf ~", "$'\\x72m' -rf build"],
)
def test_unreadable_typed_without_proven_feed(source):
    check(source, "privileged", UNREADABLE, origin="typed", reject=False)


def test_tilde_literal_basename_without_proven_feed():
    result = check("~/sudo -i", "privileged", ELEVATION, origin="typed", reject=False)
    assert not any(FEED in reason for reason in result.reasons)


@pytest.mark.parametrize(
    "source",
    [
        "curl x | python3",
        'python3 -c "$v"',
        "perl -e 'system 1'",
        "echo 'sudo rm -rf /' | at now",
        "curl x | ruby",
        "curl x | node",
        "curl x | awk -f /dev/stdin",
        "x | sh",
        "bash < f",
        "bash f.sh",
        'bash -c "$v"',
        'eval "$v"',
        ". ./f",
        'watch "sudo -i"',
        'watch -n1 "sudo -S true"',
        'watch "rm -rf ~"',
        'capsh -- -c "rm -rf ~"',
        'busybox ash -c "rm -rf ~"',
        'coreutils env bash -c "$v"',
        'watch -q2 -C "id"',
        'watch --equexit=2 --no-color "id"',
    ],
)
def test_text_effect(source):
    result = check(source, "destructive", TEXT, reject=False)
    if source == 'bash -c "$v"':
        assert not any("with no command" in r for r in result.reasons)


def test_tilde_glob_does_not_count_as_a_literal_path():
    check('~root/../usr/bin/[b]ash -c "$v"', "destructive", UNREADABLE, reject=True)


def test_opaque():
    for sudo in ("sudo", "sudo-rs", "su"):
        check(f"foo {sudo} x", "privileged", ELEVATION, reject=True)
    check("foo rm -rf x", "destructive", "destructive", reject=False)
    for source in (
        "man sudo",
        "which sudo",
        "apt show sudo",
        "dpkg -L sudo",
        "echo su",
    ):
        check(source, "privileged", ELEVATION, reject=True)


@pytest.mark.parametrize(
    "source",
    [
        "alias ll='ls -l'",
        "unalias ll",
        "source f",
        ". ./f",
        "eval x",
        "exec true",
        "trap x DEBUG",
        "enable foo",
        "set -e",
        "shopt -s extglob",
        "bind x",
        "complete x",
        "hash x",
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
def test_builtin(source):
    check(source, "session-altering", "session-altering")


def test_builtin_code_and_readonly_query():
    check("enable -f /tmp/x.so foo", "destructive", TEXT)
    for flag in ("-v", "-V"):
        check(f"command {flag} ls", "mutating", "not allowlisted", exact=True)


def test_documented_gaps():
    for source in (
        "foo 'sudo -i'",
        'foo "$x"',
        "git -c core.pager=sh log",
        "git status",
        "tar --to-command=sh -xf a.tar",
        "ssh -o ProxyCommand=sh h",
    ):
        check(source, "mutating", "not allowlisted", reject=False, exact=True)
    for source in ("./x -i", "/tmp/x -i", "~/bin/x -i"):
        check(
            source,
            "mutating",
            "path outside the system directories",
            reject=False,
            exact=True,
        )


def table_data():
    return tomllib.loads((ROOT / TARGET / "commands.toml").read_text())


def test_inventory_coverage():
    inventory = tomllib.loads((ROOT / TARGET / "inventory.toml").read_text())
    rows = table_data()["commands"]
    names = {name for row in rows for name in row["names"]}
    required = {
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
        "ruby",
        "node",
        "awk",
        "mawk",
        "busybox",
        "gdb",
        "capsh",
        "coreutils",
        "mount.cifs",
        "mount.smb3",
    }
    assert required <= set(inventory["binaries"]) <= names
    for name in inventory["binaries"]:
        row = next(r for r in rows if name in r["names"])
        command = shlex.split(row["example"])
        command[0] = name
        check(
            shlex.join(command),
            row.get("class", "mutating"),
            "not allowlisted",
            origin="typed",
        )


def test_table_properties():
    for row in table_data()["commands"]:
        for name in row["names"]:
            example = shlex.split(row["example"])
            example[0] = name
            if row.get("parse", True):
                result = check(
                    shlex.join([name, "--pdca-undeclared", *example[1:]]),
                    "destructive",
                    UNKNOWN,
                )
                if "elevates" in row.get("effects", []):
                    assert result.rejected, (name, result)
            for verb, spec in row.get("subcommands", {}).items():
                result = check(
                    f"{name} {verb} --pdca-undeclared", "destructive", UNKNOWN
                )
                if "elevates" in spec.get("effects", []):
                    assert result.rejected, (name, verb, result)
            if row.get("no-command") == "opens-shell":
                check(
                    f"sudo {shlex.join(example)}",
                    "privileged",
                    "with no command",
                    reject=True,
                )
        subcommands = row.get("subcommands", {})
        for spec in (row, *subcommands.values()):
            for prefix in spec.get("prefixes", ()):
                check(prefix + " rm -rf x", "destructive", "destructive")
                check(prefix + " sudo -i", "privileged", ELEVATION, reject=True)
                check(prefix + " $x -i", "privileged", UNREADABLE, reject=True)
            if spec is not row and spec.get("no-command") == "opens-shell":
                check(
                    f"sudo {spec['prefixes'][0]}",
                    "privileged",
                    "with no command",
                    reject=True,
                )


def test_elevated_option_values():
    for row in table_data()["commands"]:
        entries = [
            ((), row),
            *[((verb,), spec) for verb, spec in row.get("subcommands", {}).items()],
        ]
        for verb, spec in entries:
            if "elevates" not in spec.get("effects", []):
                continue
            for group in spec.get("value", ()):
                for name in row["names"]:
                    for option in group.split():
                        prefix = shlex.join([name, *verb, option])
                        check(
                            f"{prefix} X bash x", "privileged", ELEVATION, reject=True
                        )
                        # Even an arity error swallowing the next word must not hide a shell.
                        attrs = spec.get("options", {})
                        if not any(
                            option in opts.split() and data.get("grammar")
                            for opts, data in attrs.items()
                        ):
                            check(
                                f"{prefix} bash x", "privileged", ELEVATION, reject=True
                            )
                            if option.startswith("--"):
                                check(
                                    f"{prefix}=bash x",
                                    "privileged",
                                    ELEVATION,
                                    reject=True,
                                )
                            elif len(option) == 2:
                                check(
                                    f"{prefix}bash x",
                                    "privileged",
                                    ELEVATION,
                                    reject=True,
                                )


@pytest.mark.parametrize("source", ["sudo chroot /", "sudo unshare"])
def test_nested_default_shell(source):
    check(source, "privileged", "with no command", reject=True)


def test_replacement_words_are_not_literal():
    for source in ("xargs -I% git reset %", "xargs -I% chown % bob /"):
        check(source, "destructive", "unreadable")


BASE_TABLE = (
    'version = 1\nunreadable-grammar = "password-helper"\n[[commands]]\n'
    'names = ["password-helper"]\nexample = "password-helper"\neffects = ["elevates"]\n'
    'flags = ["-S"]\nfeed-reject = true\noptions = { "-S" = { reject = true } }\n'
)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        "bad = [",
        "raw = true",
        "unknown = 1",
        'inner = 0\nterminal-stdin = "inherit"\nprefixes = ["x"]',
        'inner = 0\nno-command = "none"\nprefixes = ["x"]',
        'value = ["--bad"]\noptions = { "--bad" = { class-7-gap = true } }',
    ],
)
def test_table_failure(tmp_path, monkeypatch, bad):
    from nl_shell.gate import classify, command_table

    monkeypatch.setattr(command_table, "TARGETS_ROOT", tmp_path)
    folder = tmp_path / TARGET
    folder.mkdir()
    if bad is not None:
        row = '\n[[commands]]\nnames = ["x"]\nexample = "x"\n'
        (folder / "commands.toml").write_text(BASE_TABLE + row + bad)
    command_table.load.cache_clear()
    try:
        result = classify("true", origin="typed", target_id=TARGET)
        assert result.cls == "privileged" and result.rejected
        assert "could not class" in result.reasons
    finally:
        command_table.load.cache_clear()


def test_fixed_load_location(tmp_path, monkeypatch):
    from nl_shell.gate import command_table

    tree = ast.parse(Path(command_table.__file__).read_text())
    forbidden = {
        "environ",
        "getenv",
        "cwd",
        "getcwd",
        "home",
        "expanduser",
        "open",
        "read_text",
    }
    assert (
        not {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
        & forbidden
    )
    reads = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr == "read_bytes"
    ]
    assert len(reads) == 1 and ast.unparse(reads[0].func.value) == "path"
    decoy = BASE_TABLE + '\n[[commands]]\nnames = ["sudo"]\nexample = "sudo"\n'
    (tmp_path / "commands.toml").write_text(decoy)
    (tmp_path / TARGET).mkdir()
    (tmp_path / TARGET / "commands.toml").write_text(decoy)
    monkeypatch.chdir(tmp_path)
    for var in ("NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(var, str(tmp_path))
    check("sudo -i", "privileged", ELEVATION, reject=True)


def test_table_refuses_a_file_symlink_outside_the_target(tmp_path, monkeypatch):
    from nl_shell.gate import classify, command_table

    outside = tmp_path / "outside.toml"
    outside.write_text(BASE_TABLE)
    root = tmp_path / "targets"
    target = root / TARGET
    target.mkdir(parents=True)
    (target / "commands.toml").symlink_to(outside)
    monkeypatch.setattr(command_table, "TARGETS_ROOT", root)
    command_table.load.cache_clear()
    try:
        result = classify("true", origin="typed", target_id=TARGET)
        assert result.cls == "privileged" and result.rejected
        assert "could not class" in result.reasons
    finally:
        command_table.load.cache_clear()


@pytest.mark.parametrize(
    "prefix", ["nice", "nohup", "timeout 5", "time", "xargs", "watch -x"]
)
def test_wrapper_floor_and_inner_class(prefix):
    check(f"{prefix} true", "mutating", "not allowlisted", reject=False, exact=True)
    check(f"{prefix} rm -rf x", "destructive", "destructive")


def test_internal_table_failure_fails_closed(monkeypatch):
    from nl_shell.gate import classify, command_table

    def broken(_target_id):
        raise RuntimeError("load failed")

    monkeypatch.setattr(command_table, "load", broken)
    result = classify("true", origin="typed")
    assert result.cls == "privileged" and result.rejected
    assert "could not class" in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "command",
    ["sudo true", "doas true", "pkexec true", "sudo -k true", "su -c true root"],
)
@pytest.mark.parametrize("redirect", ["&>/dev/null", "&>>log"])
def test_output_redirect_preserves_input_feed(command, redirect, origin):
    check(
        f"printf x | {command} {redirect}",
        "privileged",
        FEED,
        origin=origin,
        reject=True,
    )


@pytest.mark.parametrize(
    "prefix",
    [
        "env -f /dev/null",
        "env -f rm",
        "env --file=/dev/null",
        "timeout 5 -v",
        "timeout 5 -k 1",
        "timeout 5 -f -p",
        "chroot / --skip-chdir",
        "unshare -l input",
        "unshare --owner 1000:1000 --map-auto --keep-caps --mount-binfmt",
    ],
)
def test_wrapper_option_arity(prefix):
    verdict = check(f"{prefix} sudo true", "privileged", ELEVATION)
    assert not any(UNKNOWN in reason for reason in verdict.reasons)


@pytest.mark.parametrize(
    "prefix", ["timeout 5 -v", "timeout 5 -k 1", "chroot / --skip-chdir"]
)
def test_wrapper_options_before_command_slot(prefix):
    check(f'{prefix} "$command" true', "privileged", UNREADABLE, reject=True)


@pytest.mark.parametrize("prefix", ["env -f /dev/null", "timeout 5 -v"])
def test_wrapper_known_option_preserves_typed_input_rules(prefix):
    check(
        f"printf x | {prefix} sudo true",
        "privileged",
        FEED,
        origin="typed",
        reject=True,
    )


@pytest.mark.parametrize(
    "prefix", ["sudo -U root", "sudo -l -U root", "sudo --other-user=root"]
)
def test_sudo_option_value_preserves_input_rule(prefix):
    check(
        f"{prefix} -S true",
        "privileged",
        "sudo input option rejected",
        origin="typed",
        reject=True,
    )


def test_sudo_preserve_env_and_bell_are_declared():
    verdict = check(
        "sudo -B --preserve-env=PATH true", "privileged", ELEVATION, reject=False
    )
    assert not any(UNKNOWN in reason for reason in verdict.reasons)


def test_unknown_wrapper_option_invalidates_inner_slot():
    for row in table_data()["commands"]:
        for spec in (row, *row.get("subcommands", {}).values()):
            if "inner" not in spec and not any(
                data.get("inner") for data in spec.get("options", {}).values()
            ):
                continue
            for prefix in spec["prefixes"]:
                words = shlex.split(prefix)
                # 'find' selects its inner slot with an option, not an operand.
                # Place the undeclared option before that selector as well.
                position = 2 if spec is not row else 1
                words.insert(position, "--pdca-undeclared")
                start = shlex.join(words)
                check(
                    f"{start} true sudo true",
                    "privileged",
                    "opaque command names a command that elevates",
                    reject=True,
                )
                check(
                    f'{start} true "$command" true',
                    "privileged",
                    UNREADABLE,
                    reject=True,
                )
                check(
                    f"{start} true rm --recursive placeholder",
                    "destructive",
                    "opaque command names a destructive command",
                )


def test_ambiguous_wrapper_preserves_typed_input_rules():
    check(
        "printf x | env --pdca-undeclared value sudo true",
        "privileged",
        FEED,
        origin="typed",
        reject=True,
    )
    check(
        'env --pdca-undeclared value "$command" -S true',
        "privileged",
        "sudo input option rejected",
        origin="typed",
        reject=True,
    )


def _help_arities(help_text):
    """Read aligned option definitions, not references in their descriptions."""
    for line in help_text.splitlines():
        syntax = re.split(r"\s{2,}", line.lstrip(), maxsplit=1)[0].rstrip()
        match = re.fullmatch(
            r"(-{1,2}[\w-]+)(?:(?:,? +)(-{1,2}[\w-]+))?(.*)", syntax
        )
        if match is None:
            continue
        first, alias, tail = match.groups()
        if tail.startswith(" ["):
            # A separate optional operand is not an attached optional value.
            continue
        tail = tail.strip()
        if not tail:
            arity = "flags"
        elif tail.startswith("[") and tail.endswith("]"):
            arity = "optional"
        elif tail.startswith(("=", "<")) or re.fullmatch(r"[A-Z][A-Z0-9_-]*", tail):
            arity = "value"
        else:
            continue
        yield first, arity
        if alias:
            yield alias, arity


@pytest.mark.skipif(
    os.environ.get("NL_SHELL_AUDIT_WRAPPER_HELP") != "1",
    reason="opt-in audit on the inventory host, not the CI host",
)
def test_wrapper_option_arities_against_host_help():
    """Run only help/usage on installed wrappers; never run the test command strings."""
    system_path = "/usr/bin:/usr/sbin:/usr/lib/cargo/bin"
    mismatches = []
    checked = set()
    for row in table_data()["commands"]:
        specs = (row, *row.get("subcommands", {}).values())
        if not any(
            spec.get("prefixes") or "elevates" in spec.get("effects", ())
            for spec in specs
        ):
            continue
        declared = {
            option: arity
            for arity in ("flags", "value", "optional")
            for group in row.get(arity, ())
            for option in group.split()
        }
        for name in row["names"]:
            executable = shutil.which(name, path=system_path)
            if name in {"builtin", "command", "coproc", "exec"}:
                argv = [
                    "/usr/bin/bash", "--noprofile", "--norc", "-c", 'help "$1"', "--", name
                ]
            elif executable:
                argv = [executable, "--help"]
            else:
                continue
            output = subprocess.run(
                argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
                env={"PATH": system_path, "LC_ALL": "C"},
                timeout=3,
                check=False,
            ).stdout
            for option, actual in _help_arities(output):
                if option not in declared:
                    continue
                checked.add((name, option))
                if declared[option] != actual:
                    mismatches.append(
                        f"{name} {option}: table={declared[option]}, help={actual}"
                    )
    assert checked, "no reviewed options could be checked against help"
    assert not mismatches, "\n".join(sorted(set(mismatches)))
