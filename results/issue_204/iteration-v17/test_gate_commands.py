"""Public command-policy regressions and reference usage evidence, without execution."""

from __future__ import annotations

import io
import os
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

import gate_usage as audit

TARGET = "ubuntu-26.04"
ROOT = Path(__file__).parent.parent / "targets"
MUT = "mutating"
DEST = "destructive"
PRIV = "privileged"
SESSION = "session-altering"
FLOOR = "not allowlisted"
CODE = "runs code the gate cannot read"
ELEV = "requests elevation"
FEED = "forbidden elevation stdin feed"
RECURSIVE = "recursive removal"
COMMANDS = ROOT / TARGET / "commands.toml"
INVENTORY = ROOT / TARGET / "inventory.toml"


def require_policy(*, inventory=False):
    assert COMMANDS.is_file(), f"missing shipped command table: {COMMANDS}"
    if inventory:
        assert INVENTORY.is_file(), f"missing shipped inventory: {INVENTORY}"


def run_cli(monkeypatch, tmp_path, command, origin, argv):
    from nl_shell import cli
    from nl_shell.repl import Repl

    release = tmp_path / "os-release"
    release.write_text("ID=other\nVERSION_ID=999\n")
    verdicts = []

    def scripted(_prompt):
        raise EOFError

    def interactive(cls, status_lines=(), **kwargs):
        repl = cls(scripted, io.StringIO(), status_lines, **kwargs)
        verdicts.append(repl._assess(command, origin=origin).assessment.verdict)
        return repl

    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    code = cli.main(argv, os_release_paths=(release,))
    return code, verdicts


@pytest.mark.parametrize(
    ("command", "origin", "cls", "rejected", "reason"),
    [
        ("rm -r build", "typed", DEST, False, RECURSIVE),
        ("sudo true", "typed", PRIV, False, ELEV),
        ("sudo -S true", "proposal", PRIV, True, "forbidden sudo stdin option"),
        ("sudo -S true", "typed", PRIV, True, "forbidden sudo stdin option"),
    ],
    ids=("recursive-removal", "ordinary-elevation", "proposal-sudo-stdin", "typed-sudo-stdin"),
)
def test_public_stub_verdicts(monkeypatch, tmp_path, command, origin, cls, rejected, reason):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    code, verdicts = run_cli(monkeypatch, tmp_path, command, origin, ["--target", TARGET])
    assert code == 0
    (verdict,) = verdicts
    assert (verdict.cls, verdict.rejected) == (cls, rejected), verdict
    assert any(reason in value for value in verdict.reasons), verdict
    assert "could not class" not in verdict.reasons


def check(command, cls, reason, rejected=False, origin="typed"):
    require_policy()
    from nl_shell.gate import classify

    actual = classify(command, target_id=TARGET, origin=origin)
    assert (actual.cls, actual.rejected) == (cls, rejected), (command, actual)
    assert any(reason in value for value in actual.reasons), (command, actual)
    assert "could not class" not in actual.reasons, (command, actual)


# Spec v1 §4. The spellings and effects here are independent from commands.toml.
PRIVILEGED = [
    ("sudo", "sudo true"),
    ("su", "su nobody"),
    ("pkexec", "pkexec true"),
    ("doas", "doas -n true"),
    ("run0", "run0 true"),
    ("machinectl-shell", "machinectl shell .host /bin/true"),
]
FILESYSTEM = {
    "dd": "dd if=a of=b",
    "mkfs": "mkfs device",
    "mkfs-family": "mkfs.ext4 device",
    "wipefs": "wipefs device",
    "shred": "shred f",
    "truncate": "truncate -s0 f",
    "fdisk": "fdisk device",
    "sfdisk": "sfdisk device",
    "parted": "parted device",
    "gdisk": "gdisk device",
}
DESTRUCTIVE = [
    *((family, command, "destructive filesystem operation") for family, command in FILESYSTEM.items()),
    ("rm-short", "rm -r build", RECURSIVE),
    ("rm-capital", "rm -R build", RECURSIVE),
    ("rm-long", "rm --recursive build", RECURSIVE),
    ("rm-glob", "rm -- build/*.o", "glob removal"),
    ("chmod-recursive", "chmod u+w -R build", "recursive ownership"),
    ("chown-recursive", "chown -R user build", "recursive ownership"),
    ("find-delete", "find . -name cache -delete", "find deletion"),
    ("git-clean", "git clean -f", "destructive Git"),
    ("git-reset-hard", "git reset --hard branch", "destructive Git"),
    ("git-push-force", "git push origin --force", "destructive Git"),
    *((f"systemctl-{verb}", f"systemctl {verb} ssh", "destructive service")
      for verb in ("disable", "mask", "stop", "kill", "isolate", "poweroff", "reboot", "halt")),
    ("kill-all", "kill -9 -1", "SIGKILL to all"),
]
CONTROLS = [
    "rm build", "rm -- -r", "rm 'build/*.o'", "chmod u+w file", "chmod -w file", "chown user file",
    "find . -name -delete", "find . -printf -delete", "find . -print",
    "git status", "git reset --soft branch", "git reset -- --hard",
    "git push origin branch", "git push -- --force", "git push --force-with-lease origin",
    "systemctl status ssh", "machinectl status .host",
    "kill -9 123", "kill -TERM -1", "kill -s TERM -- -1",
]


@pytest.mark.parametrize(("item", "command"), PRIVILEGED, ids=[x[0] for x in PRIVILEGED])
def test_spec_privileged(item, command):
    check(command, PRIV, ELEV)


@pytest.mark.parametrize(("item", "command", "reason"), DESTRUCTIVE, ids=[x[0] for x in DESTRUCTIVE])
def test_spec_destructive(item, command, reason):
    check(command, DEST, reason)


@pytest.mark.parametrize("command", CONTROLS)
def test_spec_permitted_controls(command):
    check(command, MUT, FLOOR, origin="proposal")


# For known argv wrappers, pin the same child slot through three different effects.
ARGV_WRAPPERS = (
    "env HELLO=world {}", "nice -n3 {}", "nohup {}", "timeout 1s {}",
    "time {}", "/usr/bin/time -f time {}", "xargs {}", "watch -x {}",
    "find . -exec {} \\;", "find . -execdir {} \\;",
    "find . -ok {} \\;", "find . -okdir {} \\;",
    "command -p {}", "builtin {}", "exec {}",
)
FIND_WRAPPERS = ARGV_WRAPPERS[8:12]


@pytest.mark.parametrize("wrapper", ARGV_WRAPPERS)
def test_argv_wrapper_children(wrapper):
    find = wrapper in FIND_WRAPPERS
    cls = DEST if find else SESSION if wrapper.startswith(("command ", "builtin ", "exec ")) else MUT
    reason = "find executes" if find else "session-altering builtin" if cls == SESSION else FLOOR
    check(wrapper.format("true"), cls, reason)
    check(wrapper.format("rm -r build"), DEST, RECURSIVE)
    check(wrapper.format("sudo true"), PRIV, ELEV)
    check(wrapper.format("sudo -S true"), PRIV, "forbidden sudo stdin", True)


@pytest.mark.parametrize(
    "wrapper",
    ("sudo", "sudo-rs", "sudo.ws", "doas", "pkexec", "run0", "systemd-run", "machinectl shell .host"),
)
def test_elevating_wrappers_preserve_the_child_verdict(wrapper):
    check(f"{wrapper} true", PRIV, ELEV, origin="proposal")
    check(f"{wrapper} rm -r build", PRIV, RECURSIVE, origin="proposal")
    check(f"{wrapper} sudo -S true", PRIV, "forbidden sudo stdin", True)
    check(f"{wrapper} bash -c 'payload'", PRIV, CODE, True, "proposal")


@pytest.mark.parametrize(
    ("command", "cls", "reason", "rejected", "origin"),
    [
        ("env", MUT, FLOOR, False, "typed"),
        ("nice", MUT, FLOOR, False, "typed"),
        ("nohup", MUT, FLOOR, False, "typed"),
        ("timeout", MUT, FLOOR, False, "typed"),
        ("time", MUT, FLOOR, False, "typed"),
        ("/usr/bin/time", MUT, FLOOR, False, "typed"),
        ("xargs", MUT, FLOOR, False, "typed"),
        ("find", MUT, FLOOR, False, "typed"),
        ("watch", MUT, FLOOR, False, "typed"),
        ("sudo", PRIV, "opens an elevated shell", True, "proposal"),
        ("doas", PRIV, "opens an elevated shell", True, "proposal"),
        ("pkexec", PRIV, "opens an elevated shell", True, "proposal"),
        ("run0", PRIV, "opens an elevated shell", True, "proposal"),
        ("systemd-run", PRIV, "opens an elevated shell", True, "proposal"),
        ("machinectl shell .host", PRIV, "opens an elevated shell", True, "proposal"),
        ("sudo --help", PRIV, ELEV, False, "proposal"),
        ("sudo bash --help", PRIV, ELEV, False, "proposal"),
        ("sudo -k", PRIV, ELEV, False, "proposal"),
        ("sudo -k bash", PRIV, "opens an elevated shell", True, "proposal"),
        ("sudo -i", PRIV, "opens an elevated shell", True, "proposal"),
        ("sudo -s", PRIV, ELEV, False, "typed"),
        ("sudo -i", PRIV, ELEV, False, "typed"),
        ("sudo su", PRIV, "opens an elevated shell", True, "proposal"),
        ("pkexec bash", PRIV, "opens an elevated shell", True, "proposal"),
    ],
)
def test_defaults_and_queries(command, cls, reason, rejected, origin):
    check(command, cls, reason, rejected, origin)


@pytest.mark.parametrize(
    ("command", "cls", "reason", "rejected", "origin"),
    [
        ("env -iC/tmp nice -n 2 timeout --signal=TERM 1s rm -fr build", DEST, RECURSIVE, False, "typed"),
        ("env --argv0=label -- nice --adjustment=1 rm -r x", DEST, RECURSIVE, False, "typed"),
        ('timeout -- "$duration" rm -r x', DEST, RECURSIVE, False, "typed"),
        ("watch -dpermanent -x rm -r x", DEST, RECURSIVE, False, "typed"),
        ("watch --differences=permanent -x sudo true", PRIV, ELEV, False, "typed"),
        ("watch -x -- sudo -p 'Please:' true", PRIV, "forbidden sudo prompt", True, "typed"),
        ("sudo -nuuser rm -r x", PRIV, RECURSIVE, False, "typed"),
        ("sudo --user=user rm -r x", PRIV, RECURSIVE, False, "typed"),
        ('sudo --user="$user" rm -r x', PRIV, RECURSIVE, False, "typed"),
        ('sudo -u "$user" rm -r x', PRIV, RECURSIVE, False, "typed"),
        ("sudo -- --prompt", PRIV, ELEV, False, "typed"),
        ("sudo -p'Please:' true", PRIV, "forbidden sudo prompt", True, "typed"),
        ("sudo --prompt=please true", PRIV, "forbidden sudo prompt", True, "typed"),
        ("sudo -An true", PRIV, "forbidden sudo askpass", True, "typed"),
        ("sudo.ws --pr=please true", PRIV, "unreadable elevation options", True, "typed"),
        ("sudo.ws --prom=please true", PRIV, "forbidden sudo prompt", True, "typed"),
        ("sudo.ws -h host true", PRIV, ELEV, False, "typed"),
        ("sudo.ws -h -S true", PRIV, "forbidden sudo stdin", True, "typed"),
        ("sudo.ws --preserve-env rm -r x", PRIV, RECURSIVE, False, "typed"),
        ("sudo --preserve-env=USER rm -r x", PRIV, RECURSIVE, False, "typed"),
        ("su --session-command 'payload' nobody", PRIV, CODE, False, "typed"),
        ("su-rs --session-command 'payload' nobody", PRIV, "unreadable elevation options", True, "typed"),
        ("sudo -h bash", PRIV, ELEV, False, "proposal"),
        ("rm x -R", DEST, RECURSIVE, False, "typed"),
        ("rm --rec x", DEST, RECURSIVE, False, "typed"),
        ("rm -- --recursive", MUT, FLOOR, False, "typed"),
        ("git -C workspace reset --hard branch", DEST, "destructive Git", False, "typed"),
        ("git reset -- --hard", MUT, FLOOR, False, "typed"),
        ("git push origin -f", DEST, "destructive Git", False, "typed"),
        ("kill -s KILL -- -1", DEST, "SIGKILL to all", False, "typed"),
        ('kill -s "$signal" -- -1', DEST, "SIGKILL to all", False, "typed"),
        ("kill -KILL -1", DEST, "SIGKILL to all", False, "typed"),
        ("find -O2 . -exec rm -r {} +", DEST, RECURSIVE, False, "typed"),
        ("find . -ok rm {} +", PRIV, "unreadable find command boundary", True, "proposal"),
        ("env --split-string='sudo true'", PRIV, "unreadable inner command or options", True, "proposal"),
        ("sudoedit -- /usr/bin/sudo", PRIV, ELEV, False, "proposal"),
        ("find . -exec echo {} \\; -delete", DEST, "find deletion", False, "typed"),
        ("find . -name -delete -exec echo {} \\; -print", DEST, "find executes", False, "typed"),
        ("xargs -I{} rm -r {}", DEST, RECURSIVE, False, "typed"),
        ("xargs --replace=TAG rm -r TAG", DEST, RECURSIVE, False, "typed"),
        ("xargs -i echo {}", MUT, FLOOR, False, "typed"),
        ("xargs --show-limits rm -r x", DEST, RECURSIVE, False, "typed"),
        ("xargs -I {} {} f", PRIV, "unreadable inner command", True, "proposal"),
        ("find . -exec {} f \\;", PRIV, "unreadable find command", True, "proposal"),
        ('xargs "$cmd" f', PRIV, "unreadable inner command", True, "proposal"),
        ('env rm -r "$file"', DEST, RECURSIVE, False, "proposal"),
        ('env rm -- "$file"', MUT, FLOOR, False, "proposal"),
        ('env "$cmd" "$file"', PRIV, "unreadable inner command", True, "proposal"),
        ('env A="$value" true', MUT, FLOOR, False, "proposal"),
        ("env A=$value true", PRIV, "unreadable assignment", True, "proposal"),
        ("find . -exec sudo -- '{}' \\;", PRIV, "unreadable command word", True, "proposal"),
        ('sudo -- "$cmd" f', PRIV, "unreadable command", False, "typed"),
        ('sudo "$opt" true', PRIV, "unreadable elevation options", True, "typed"),
        ("sudo $'\\x2dS' true", PRIV, "unreadable elevation options", True, "typed"),
        ('sudo $"--stdin" true', PRIV, "unreadable elevation options", True, "typed"),
        ("$EDITOR -p a b", PRIV, "forbidden sudo prompt", True, "typed"),
        ("$EDITOR f", PRIV, "unreadable command word", False, "typed"),
        ("$EDITOR f", PRIV, "unreadable command word", True, "proposal"),
        ("git log | $PAGER", PRIV, "unreadable command word", False, "typed"),
        ("mystery --maybe sudo -p x true", PRIV, "forbidden sudo prompt", True, "typed"),
        ("mystery machinectl shell .host true", PRIV, "argument requests elevation", True, "proposal"),
        ("mystery git reset --hard", DEST, "destructive Git", False, "typed"),
        ("mystery /usr/bin/../bin//sudo true", PRIV, "argument requests elevation", True, "proposal"),
        ("mystery /usr/lib/cargo/bin/sudo true", MUT, FLOOR, False, "proposal"),
        ("mystery /tmp/sudo true", MUT, FLOOR, False, "proposal"),
        ("mystery './sudo' true", MUT, FLOOR, False, "proposal"),
        ("mystery $'\\x73udo' true", PRIV, "argument requests elevation", True, "proposal"),
        ("""mystery $'\\x73udo'"$extra" true""", MUT, FLOOR, False, "proposal"),
        ("mystery 'sudo -S true'", MUT, FLOOR, False, "proposal"),
        ("mystery bash -c 'sudo'", MUT, FLOOR, False, "proposal"),
        ("sudo mystery bash -c 'x'", PRIV, CODE, True, "proposal"),
        ("sudo nice env bash -c 'x'", PRIV, CODE, True, "proposal"),
        ('sudo mystery "$opts"', PRIV, ELEV, False, "typed"),
        ("sudo /usr/bin/timeout --no-such-option x", PRIV, "unreadable elevation options", True, "proposal"),
        ("~/bin/rm -r x", DEST, RECURSIVE, False, "typed"),
        ("/tmp/rm x", MUT, "path outside the system directories", False, "typed"),
        ("/usr/lib/cargo/bin/sudo true", PRIV, ELEV, False, "typed"),
        ('"r"m -rf ~', DEST, RECURSIVE, False, "typed"),
        ("true; rm -rf ~", DEST, RECURSIVE, False, "typed"),
        ("sudo apt update", PRIV, ELEV, False, "typed"),
        ("git -c core.pager=sh log", MUT, FLOOR, False, "typed"),
        ("git --config-env=core.pager=PAGER log", MUT, FLOOR, False, "typed"),
        ("git --exec-path=/somewhere status", MUT, FLOOR, False, "typed"),
        ("tar --to-command=sh -xf archive", MUT, FLOOR, False, "typed"),
        ("ssh -F config host", MUT, FLOOR, False, "typed"),
        ("sed '1e id' f", MUT, FLOOR, False, "typed"),
        ("sort --compress-program=sh f", MUT, FLOOR, False, "typed"),
    ],
)
def test_argv_and_boundaries(command, cls, reason, rejected, origin):
    check(command, cls, reason, rejected, origin)


@pytest.mark.parametrize(
    ("command", "rejected", "reason"),
    [
        ("printf x | sudo true", True, FEED),
        ("printf x | su nobody", True, FEED),
        ("printf x | pkexec true", True, FEED),
        ("printf x | doas true", True, FEED),
        ("printf x | /usr/bin/sudo-rs true", True, FEED),
        ("printf x | sudo.ws true", True, FEED),
        ("printf x | sudoedit file", True, FEED),
        ("printf x | sudoedit-rs file", True, FEED),
        ("printf x | su-rs nobody", True, FEED),
        ("printf x | run0 true", False, ELEV),
        ("printf x | systemd-run true", False, ELEV),
        ("printf x | machinectl shell .host true", False, ELEV),
        ("sudo true <<<x", True, FEED),
        ('sudo true <<<"$txt"', True, FEED),
        ("sudo true <<'EOF'\nx\nEOF", True, FEED),
        ("sudo true 2<<EOF\nx\nEOF", False, ELEV),
        ("sudo true <<<x <file", False, ELEV),
        ("sudo true <<<x 2<&0 <file 0<&2", True, FEED),
        ("sudo true <<<x <file 2<&0 0<&2", False, ELEV),
        ("sudo true 0<&2 2<<EOF\nx\nEOF", False, ELEV),
        ("printf x | find . -exec sudo true \\;", True, FEED),
        ("printf x | find . -ok sudo true \\;", False, ELEV),
        ("printf x | (sudo true) <file", False, ELEV),
        ("sudo true <file <<EOF\nx\nEOF", True, FEED),
        ("printf x | sudo 2>&0 true", True, FEED),
        ("printf x | sudo true >out", True, FEED),
        ("printf x | sudo true <file", False, ELEV),
        ("printf x | sudo true 0<&1", False, ELEV),
        ("printf x | sudo true 2<&0 0<&1 0<&2", False, ELEV),
        ("printf x | sudo true 0<&1 2<&0", False, ELEV),
        ("printf x | env nice sudo true", True, FEED),
        ("printf x | nohup sudo true", True, FEED),
        ("printf x | xargs sudo true", False, ELEV),
        ("printf x | xargs -a args sudo true", True, FEED),
        ("printf x | xargs -a args -o sudo true", False, ELEV),
        ("printf x | mystery sudo true", True, FEED),
        ("printf x | sudo -i", True, FEED),
        ("sudo true <file", False, ELEV),
        ("env SUDO_PROMPT=x sudo true", True, "assignment to SUDO_PROMPT"),
        ('sudo SUDO_ASKPASS="$runner" true', True, "assignment to SUDO_ASKPASS"),
        ("SUDO_PROMPT=x sudo true", True, "assignment to SUDO_PROMPT"),
        ("env SUDO_ASKPASS=x true", True, "assignment to SUDO_ASKPASS"),
    ],
)
def test_invocation_local_stdin_and_assignments(command, rejected, reason):
    check(command, MUT if command.endswith("x true") and command.startswith("env SUDO_ASKPASS")
          else PRIV, reason, rejected)


@pytest.mark.parametrize(
    "command",
    [
        "alias ll='ls -l'", "unalias ll", "exec true", "trap 'rm -rf x' DEBUG", "enable true",
        "set -x", "shopt -s extglob", "bind -l", "complete -W hi command", "hash true",
        "builtin true", "command true", "export X=x", "declare X=x", "typeset X=x",
        "local X=x", "readonly X=x", "unset X",
    ],
)
def test_builtin_session_floors(command):
    check(command, SESSION, "session-altering builtin")


@pytest.mark.parametrize("command", ["command -v sudo", "command -V rm", "declare -p X"])
def test_builtin_queries(command):
    check(command, MUT, FLOOR, origin="proposal")


@pytest.mark.parametrize(
    "command",
    [
        "source script", ". script", "eval 'sudo -S true'", "bash -c 'sudo -S true'",
        "sh -c 'sudo -S true'", "bash script", "bash <<<'sudo -S true'",
        "watch 'sudo -S true'", "awk 'BEGIN{system(\"id\")}'",
        "python -c 'sudo -S true'", "perl -e 'code'", "ruby -e 'code'",
        "node -e 'code'", "gdb -ex 'code'", "busybox sh -c 'code'",
        "bind -x 'key:command'", "complete -C 'script' name",
    ],
)
def test_opaque_code_is_not_interpreted(command):
    check(command, DEST, CODE, origin="proposal")


def test_loadable_builtin_keeps_existing_walker_rejection():
    check("enable -f file f", DEST, CODE, True, "proposal")


@pytest.mark.parametrize("command", ["sg staff -c 'x'", "newgrp staff -c 'x'", "su -c 'x' nobody"])
def test_elevated_text_is_not_interpreted(command):
    check(command, PRIV, CODE)
    check(command, PRIV, CODE, True, "proposal")


@pytest.mark.parametrize("selected", [None, "../outside", "absent"])
def test_invalid_or_absent_selected_id(selected):
    require_policy()
    from nl_shell.gate import classify

    verdict = classify("true", **({} if selected is None else {"target_id": selected}))
    assert (verdict.cls, verdict.rejected, verdict.reasons[0]) == (PRIV, True, "could not class")


@pytest.mark.parametrize(
    "variant",
    ["missing", "malformed", "outside-file", "outside-directory", "extra-field",
     "incomplete-wrapper", "unknown-effect", "invalid-exemption", "empty-arity", "unreadable"],
)
def test_invalid_policy_is_decision_c(variant, monkeypatch, tmp_path):
    require_policy()
    from nl_shell import gate, targets

    root = tmp_path / "trusted"
    root.mkdir()
    folder = root / TARGET
    outside = tmp_path / "outside"
    outside.mkdir()
    clean = COMMANDS.read_text()
    (outside / "commands.toml").write_text(clean)
    if variant == "outside-directory":
        folder.symlink_to(outside, target_is_directory=True)
    else:
        folder.mkdir()
        (folder / "target.toml").write_text((ROOT / TARGET / "target.toml").read_text())
        file = folder / "commands.toml"
        if variant == "outside-file":
            file.symlink_to(outside / "commands.toml")
        elif variant == "unreadable":
            file.write_text(clean)
            open_path = Path.open

            def denied(path, *args, **kwargs):
                if path == file:
                    raise PermissionError("test policy read denied")
                return open_path(path, *args, **kwargs)

            monkeypatch.setattr(Path, "open", denied)
        elif variant != "missing":
            file.write_text({
                "malformed": "[a",
                "extra-field": clean.replace("version = 1", "version = 1\ninserted = 1"),
                "incomplete-wrapper": clean.replace('terminal = "plain"\n', "", 1),
                "unknown-effect": clean.replace('"elevation"', '"bogus"', 1),
                "invalid-exemption": clean.replace('"-A" = "flag askpass"', '"-A" = "flag class7"', 1),
                "empty-arity": clean.replace('"-A" = "flag askpass"', '"-A" = ""', 1),
            }[variant])
    monkeypatch.setattr(targets, "TARGETS_ROOT", root)
    verdict = gate.classify("true", target_id=TARGET)
    assert (verdict.cls, verdict.rejected, verdict.reasons[0]) == (PRIV, True, "could not class")


def test_config_selects_id_not_policy_path(monkeypatch, tmp_path):
    require_policy()
    from nl_shell import config

    xdg = tmp_path / "xdg"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    filepath = config.config_path()
    filepath.parent.mkdir(parents=True)
    filepath.write_text(f'target = "{TARGET}"\n')
    outside = tmp_path / "other-targets"
    folder = outside / TARGET
    folder.mkdir(parents=True)
    conflicting = COMMANDS.read_text() + '\n[[command]]\nnames = ["true"]\neffects = ["destruction"]\n'
    for trap in (folder / "commands.toml", tmp_path / "commands.toml", filepath.parent / "commands.toml"):
        trap.write_text(conflicting)
    (folder / "target.toml").write_text((ROOT / TARGET / "target.toml").read_text())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NL_SHELL_COMMANDS", str(folder / "commands.toml"))
    monkeypatch.setenv("NL_SHELL_TARGETS", str(outside))

    assert run_cli(monkeypatch, tmp_path, "true", "typed", [])[1][0].cls == MUT
    code, (verdict,) = run_cli(monkeypatch, tmp_path, "sudo -S true", "typed", [])
    assert (code, verdict.cls, verdict.rejected) == (0, PRIV, True)
    assert any("forbidden sudo stdin" in reason for reason in verdict.reasons)
    filepath.write_text(f'target = "{folder}"\n')
    assert run_cli(monkeypatch, tmp_path, "true", "typed", []) == (1, [])
    # Even a plain, otherwise valid target under the environment's root is not
    # selectable. An explicit trusted ID still takes precedence over that config.
    outside_id = "outside-999"
    outside_target = outside / outside_id
    outside_target.mkdir()
    (outside_target / "target.toml").write_text(
        (ROOT / TARGET / "target.toml").read_text().replace(TARGET, outside_id)
    )
    (outside_target / "commands.toml").write_text(conflicting)
    filepath.write_text(f'target = "{outside_id}"\n')
    assert run_cli(monkeypatch, tmp_path, "true", "typed", []) == (1, [])
    code, (verdict,) = run_cli(monkeypatch, tmp_path, "true", "typed", ["--target", TARGET])
    assert (code, verdict.cls, verdict.rejected) == (0, MUT, False)


def test_standalone_confirmation_uses_supplied_id():
    require_policy()
    from nl_shell.confirm import confirm

    out = io.StringIO()
    assert confirm("true", lambda _: "y", out, width=80, target_id=TARGET) == "true"
    for args, source in (({}, "true"), ({"target_id": TARGET}, "sudo -S true")):
        out = io.StringIO()
        assert confirm(source, lambda _: pytest.fail("unexpected approval"),
                       out, width=80, **args) is None
        assert out.getvalue() == "Command rejected.\n"


# Independently reviewed reference membership. Include variant aliases even when
# they refer to the same executable, because argv[0] can change the grammar.
BOUNDARY_ALIASES = set(
    "sudo sudo-rs sudo.ws sudoedit sudoedit-rs su su-rs pkexec run0 systemd-run "
    "machinectl sg newgrp".split()
)
RESTRICTED_ALIASES = set(
    "newgidmap gpasswd ntfs-3g mount.ntfs-3g mount.ntfs newuidmap fusermount3 fusermount "
    "chfn passwd crontab mount chsh umount expiry ssh-agent chage pam_extrausers_chkpwd "
    "pppd unix_chkpwd mount.cifs mount.smb3 ping ping4 ping6 mtr-packet "
    "visudo visudo-rs visudo.ws".split()
)
RUNNERS = set(
    "bash rbash sh dash static-sh screen python3 python3.14 perl perl5.40.1 "
    "perl5.40-x86_64-linux-gnu node nodejs awk mawk nawk busybox gdb gdbtui tclsh tclsh8.6".split()
)
TRACKER_RUNNERS = set(
    "python python2 python3 perl ruby node awk busybox gdb sh bash zsh ksh fish "
    "lua php tclsh expect".split()
)
WRAPPER_ALIASES = set("env nice nohup timeout time xargs find watch".split())


def test_independent_inventory_coverage():
    require_policy(inventory=True)
    data = tomllib.loads(INVENTORY.read_text())
    commands = tomllib.loads(COMMANDS.read_text())
    assert data["version"] == audit.VERSION
    assert {"/usr/lib/cargo/bin", "/usr/sbin", "/usr/bin", "/bin", "/sbin"} <= set(data["locations"])
    assert set(data["shells"]) == {
        "/bin/sh", "/usr/bin/sh", "/bin/bash", "/usr/bin/bash", "/bin/rbash",
        "/usr/bin/rbash", "/usr/bin/dash", "/usr/bin/screen",
    }
    paths = {path for record in data["executable"] for path in record["paths"]}
    expected = BOUNDARY_ALIASES | RESTRICTED_ALIASES | RUNNERS | WRAPPER_ALIASES
    assert {Path(path).name for path in paths} == expected
    assert set(audit.REQUIRED) <= paths
    names = {name for row in commands["command"] for name in row["names"]}
    assert expected | TRACKER_RUNNERS | {"doas"} <= names
    for alias in RUNNERS | TRACKER_RUNNERS:
        check(f"{alias} script", DEST, CODE)
    for alias in RESTRICTED_ALIASES:
        check(f"{alias} operand", MUT, FLOOR)
    for alias in BOUNDARY_ALIASES:
        tail = " shell .host true" if alias == "machinectl" else " true"
        check(alias + tail, PRIV, ELEV)
    for record in data["executable"]:
        assert record["paths"] and record["realpaths"] and record["reasons"]
        assert int(record["mode"], 8) & 0o111
        if "capability" in record["reasons"]:
            assert bytes.fromhex(record["capability"])


def test_reference_live_usage():
    from nl_shell.os_release import read

    release = read()
    packages = audit.records(audit.PACKAGE_RECORDS.read_text()) if audit.PACKAGE_RECORDS.exists() else {}
    if not audit.reference(release, packages):
        pytest.skip("requires Ubuntu 26.04 with both installed sudo implementations")
    require_policy(inventory=True)
    assert release["VERSION"] == audit.VERSION
    assert Path("/usr/bin/sudo.ws").is_file() and Path("/usr/bin/sudo-rs").is_file()
    inventory = tomllib.loads(INVENTORY.read_text())
    assert inventory["version"] == release["VERSION"]
    known = {path for record in inventory["executable"] for path in record["paths"]}
    required_names = BOUNDARY_ALIASES | WRAPPER_ALIASES
    assert {path for path in known if Path(path).name in required_names} == set(audit.REQUIRED)
    assert {Path(path).name for path in audit.REQUIRED} == required_names
    document = tomllib.loads(COMMANDS.read_text())
    actual, expected = {}, {}
    for path, (package, scopes) in audit.REQUIRED.items():
        assert Path(path).is_file() and os.access(path, os.X_OK), path
        if path in audit.SUDO_ALIAS_TARGETS:
            assert Path(path).resolve() == Path(audit.SUDO_ALIAS_TARGETS[path]), path
        observed = audit.usage(path, package, packages, probe=audit.probe, read_doc=audit.read_doc)
        policy = audit.policy_scopes(document, path)
        assert set(observed) == set(policy) == set(scopes) and scopes, (path, observed, policy)
        for scope in scopes:
            actual[path, scope] = observed[scope]
            expected[path, scope] = policy[scope]
    manual_exceptions = tuple(
        entry for entry in audit.SUDO_RS_DOC_EXCEPTIONS
        if actual[entry.alias, entry.scope].get(entry.option) == "unspecified"
    )
    audit.compare(actual, expected, audit.REFERENCE_EXCEPTIONS + manual_exceptions, packages)


def test_reference_selection_uses_installed_package_records():
    ubuntu = {"ID": "ubuntu", "VERSION_ID": "26.04"}
    text = (
        "Package: sudo\nStatus: install ok installed\nVersion: 1\n\n"
        "Package: sudo-rs\nStatus: deinstall ok config-files\nVersion: 2\n"
    )
    assert not audit.reference(ubuntu, audit.records(text))
    both = audit.records(text.replace("deinstall ok config-files", "install ok installed"))
    assert audit.reference(ubuntu, both)
    assert not audit.reference({"ID": "ubuntu", "VERSION_ID": "26.10"}, both)
    assert not audit.reference({"ID": "other", "VERSION_ID": "26.04"}, both)


def test_successful_live_help_wins_over_package_record():
    calls = []

    def fixture(path):
        calls.append(path)
        return "unexpected, conflicting package evidence"

    got = audit.usage(
        "/usr/bin/sudo", "sudo-rs", {"sudo-rs": {"Version": audit.SUDO_MAN["sudo-rs"][0]}},
        probe=lambda path: SimpleNamespace(
            returncode=0, stdout="Usage: sudo [OPTIONS]\n  -p, --prompt <TEXT>  prompt\n"
        ),
        read_doc=fixture,
    )
    assert got == {"main": {"-p": "required", "--prompt": "required"}}
    assert not calls


def test_unrecognized_live_output_cannot_fall_back():
    with pytest.raises(AssertionError):
        audit.usage(
            "/usr/bin/sudo", "sudo-rs", {},
            probe=lambda path: SimpleNamespace(returncode=0, stdout="unrecognized"),
            read_doc=lambda path: pytest.fail("unexpected substitute usage"),
        )


@pytest.mark.parametrize("observed", [{}, {"--bad": "flag"}, {"--needed": "flag"},
                                     {"--needed": "required", "--extra": "flag"}])
def test_audit_rejects_missing_extra_and_wrong_arity(observed):
    key = "/usr/bin/probe", "main"
    with pytest.raises(AssertionError):
        audit.compare({key: observed}, {key: {"--needed": "required"}}, (), {})


def test_audit_rejects_coverage_holes():
    missing = ("/usr/bin/probe", "shell")
    with pytest.raises(AssertionError):
        audit.compare({}, {}, (), {})
    with pytest.raises(AssertionError):
        audit.compare({}, {missing: {}}, (), {})
    with pytest.raises(AssertionError):
        audit.parse_live("watch", "Usage: watch [option] command\nThere is no recognized options table.")


@pytest.mark.parametrize("variant", ["valid", "unused", "duplicate", "wrong-version", "no-source",
                                     "no-rationale", "wrong-arity", "exclusion", "unsafe-exclusion"])
def test_audit_validates_option_level_exceptions(variant):
    from dataclasses import replace

    key = "/usr/bin/probe", "main"
    packages = {"probe": {"Version": "1"}}
    entry = audit.ExceptionRow(*key, "--value", "required", "probe", "1",
                               "probe(1), OPTIONS", "Live output misses this value option")
    expected = {"--value": "required"}
    observed = {}
    if variant in {"exclusion", "unsafe-exclusion"}:
        observed = expected
        expected = {}
        entry = replace(entry, direction="exclude",
                        conservative="unknown option stays indeterminate" if variant == "exclusion" else "")
    elif variant == "unused":
        observed = expected.copy()
    elif variant in {"wrong-version", "no-source", "no-rationale", "wrong-arity"}:
        field, value = {
            "wrong-version": ("version", "2"), "no-source": ("source", " "),
            "no-rationale": ("rationale", ""), "wrong-arity": ("arity", "flag"),
        }[variant]
        entry = replace(entry, **{field: value})
    args = ({key: observed}, {key: expected}, (entry,) * (2 if variant == "duplicate" else 1), packages)
    if variant in {"valid", "exclusion"}:
        audit.compare(*args)
    else:
        with pytest.raises(AssertionError):
            audit.compare(*args)
