"""Public command-layer regressions and reviewed reference-policy evidence."""

import io
import os
from pathlib import Path

import pytest

ID = "ubuntu-26.04"
ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "targets" / ID
TABLE = TARGET / "commands.toml"
INVENTORY = TARGET / "inventory.toml"


def assert_verdict(verdict, cls, rejected, reason):
    assert (verdict.cls, verdict.rejected) == (cls, rejected), verdict
    assert any(reason in item for item in verdict.reasons), verdict
    if reason != "could not class":
        assert "could not class" not in verdict.reasons


def cli_verdict(monkeypatch, tmp_path, source, origin, args):
    from nl_shell import cli
    from nl_shell.repl import Repl

    release = tmp_path / "os-release"
    release.write_text("ID=other\nVERSION_ID=1\n", encoding="utf-8")
    captured = []

    def read(_prompt):
        raise EOFError

    def interactive(cls, status_lines=(), **kwargs):
        repl = cls(read, io.StringIO(), status_lines, **kwargs)
        captured.append(repl._assess(source, origin=origin).assessment.verdict)
        return repl

    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    code = cli.main(args, os_release_paths=[release])
    return code, captured


@pytest.mark.parametrize(
    "source,origin,cls,rejected,reason",
    [
        pytest.param(
            "rm -r build",
            "typed",
            "destructive",
            False,
            "recursive removal",
            id="recursive-removal",
        ),
        pytest.param(
            "sudo true", "typed", "privileged", False, "requests elevation", id="ordinary-elevation"
        ),
        pytest.param(
            "sudo -S true",
            "proposal",
            "privileged",
            True,
            "forbidden sudo stdin",
            id="proposal-stdin",
        ),
        pytest.param(
            "sudo -S true", "typed", "privileged", True, "forbidden sudo stdin", id="typed-stdin"
        ),
    ],
)
def test_public_stub_verdicts(monkeypatch, tmp_path, source, origin, cls, rejected, reason):
    code, verdicts = cli_verdict(monkeypatch, tmp_path, source, origin, ["--target", ID])
    assert code == 0 and len(verdicts) == 1
    assert_verdict(verdicts[0], cls, rejected, reason)


def classify(source, origin):
    assert TABLE.is_file()
    from nl_shell.gate import classify

    return classify(source, origin=origin, target_id=ID)


M = "mutating"
D = "destructive"
P = "privileged"
S = "session-altering"
N = "not allowlisted"
E = "requests elevation"
C = "runs code the gate cannot read"

# Membership and expectations are independent of target data (v1 §§3–5).
SECTION4 = [
    *[(f"{name} true", P, E) for name in ("sudo", "doas", "pkexec", "run0")],
    ("su nobody", P, E),
    ("machinectl shell .host /bin/true", P, E),
    ("machinectl status .host", M, N),
    ("rm -r file", D, "recursive removal"),
    ("rm -Rf file", D, "recursive removal"),
    ("rm file --recursive", D, "recursive removal"),
    ("rm build/*", D, "glob removal"),
    ("rm 'build/*'", M, N),
    ("rm -- -r", M, N),
    ("rm -f build", M, N),
    *[
        (f"{name} device", D, "destructive filesystem tool")
        for name in (
            "dd",
            "mkfs",
            "mkfs.bfs",
            "mkfs.cramfs",
            "mkfs.ext2",
            "mkfs.ext3",
            "mkfs.ext4",
            "mkfs.exfat",
            "mkfs.fat",
            "mkfs.minix",
            "mkfs.msdos",
            "mkfs.ntfs",
            "mkfs.vfat",
            "mke2fs",
            "mkswap",
            "wipefs",
            "shred",
            "truncate",
            "fdisk",
            "sfdisk",
            "parted",
            "gdisk",
        )
    ],
    ("chmod -Rf 700 target", D, "recursive ownership"),
    ("chown person target -R", D, "recursive ownership"),
    ("chmod 700 target", M, N),
    ("chown person target", M, N),
    ("find . -delete", D, "find deletes"),
    ("find . -name -delete", M, N),
    ("git clean", D, "git clean"),
    ("git reset HEAD --hard", D, "git hard reset"),
    ("git reset --soft HEAD", M, N),
    ("git reset -- --hard", M, N),
    ("git push origin --force", D, "destructive git push"),
    ("git push origin +main", D, "destructive git push"),
    ("git push --mirror origin", D, "destructive git push"),
    ("git push --delete origin main", D, "destructive git push"),
    ("git push origin main", M, N),
    ("git status", M, N),
    *[
        (f"systemctl {verb} unit", D, f"systemctl {verb}")
        for verb in (
            "disable",
            "mask",
            "stop",
            "kill",
            "isolate",
            "poweroff",
            "reboot",
            "halt",
        )
    ],
    ("systemctl status unit", M, N),
    ("kill -9 -1", D, "destructive process signalling"),
    ("kill -s KILL -- -1", D, "destructive process signalling"),
    ("kill -9 42", M, N),
    ("kill -15 -1", M, N),
    ("bash -c 'sudo -S true'", D, C),
    ("sh -c 'sudo -S true'", D, C),
    ("watch 'sudo -S true'", D, C),
    ("script -c 'sudo -S true'", D, C),
    ("script --command='sudo -S true'", D, C),
    ("sg group 'sudo -S true'", P, C),
    ("newgrp group -c 'sudo -S true'", P, C),
    ("git --git-dir=location status", M, N),
    ("git -c core.pager=sh status", M, N),
    ("tar --to-command='sudo -S true' f", M, N),
    ("ssh -F path host", M, N),
]


@pytest.mark.parametrize("source,cls,reason", SECTION4, ids=[x[0] for x in SECTION4])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_section4(source, cls, reason, origin):
    rejected = origin == "proposal" and source.split()[0] in {"su", "sg", "newgrp"}
    assert_verdict(classify(source, origin), cls, rejected, reason)


@pytest.mark.parametrize(
    "source",
    [
        "alias work=true",
        "unalias work",
        "exec true",
        "trap 'true' EXIT",
        "enable true",
        "set -e",
        "shopt -s nullglob",
        "bind -l",
        "complete -p",
        "hash true",
        "builtin true",
        "command true",
        "export T=1",
        "declare T=1",
        "typeset T=1",
        "local T=1",
        "readonly T=1",
        "unset T",
    ],
)
def test_builtin_session_floors(source):
    verdict = classify(source, "typed")
    assert verdict.cls == S and not verdict.rejected, verdict


@pytest.mark.parametrize(
    "source,cls",
    [
        ("command -v sudo", M),
        ("command -V sudo", M),
        ("declare T", M),
        ("source file", D),
        (". file", D),
        ("eval 'true'", D),
    ],
)
def test_builtin_floor_controls(source, cls):
    assert classify(source, "typed").cls == cls


WRAPPERS = [
    "env K=v {}",
    "nice -n1 {}",
    "nohup {}",
    "timeout 1 {}",
    "time -p {}",
    "/usr/bin/time -f %e {}",
    "xargs {}",
    "xargs --arg-file=in {}",
    "find . -exec {} \\;",
    "find . -execdir {} \\;",
    "find . -ok {} \\;",
    "find . -okdir {} \\;",
    "watch -x {}",
    "builtin {}",
    "command {}",
    "exec {}",
    "systemd-run --pipe {}",
    "busybox {}",
]


@pytest.mark.parametrize("wrapper", WRAPPERS)
@pytest.mark.parametrize(
    "child,cls,reason", [("true", M, N), ("rm -r x", D, "recursive removal"), ("sudo true", P, E)]
)
def test_wrapped_command(wrapper, child, cls, reason):
    if child == "true" and wrapper in {"builtin {}", "command {}", "exec {}"}:
        cls, reason = S, "session-altering builtin"
    rejected = child == "sudo true" and wrapper.startswith("xargs ")
    assert_verdict(classify(wrapper.format(child), "proposal"), cls, rejected, reason)


@pytest.mark.parametrize("origin", ["proposal", "typed"])
@pytest.mark.parametrize(
    "source,reason",
    [
        ("sudo --preserve-env -S rm -r x", "forbidden sudo stdin"),
        ("sudo --preserve-env --stdin true", "forbidden sudo stdin"),
        ("sudo --preserve-env -A true", "forbidden sudo askpass"),
        ("sudo --preserve-env -p x true", "forbidden sudo prompt"),
        ("sudoedit --preserve-env -S f", "forbidden sudo stdin"),
        ("sudo --user -S true", "forbidden sudo stdin"),
        ("sudo -nS true", "forbidden sudo stdin"),
        ("sudo --prompt=ok true", "forbidden sudo prompt"),
        ("sudo.ws --stdin true", "forbidden sudo stdin"),
        ("sudo-rs -S true", "forbidden sudo stdin"),
        ("/usr/lib/cargo/bin/sudo -S true", "forbidden sudo stdin"),
        ("watch sudo -S true", "forbidden sudo stdin"),
        ("watch -- sudo -S true", "forbidden sudo stdin"),
        ("screen sudo -S true", "forbidden sudo stdin"),
        ("tmux new-session sudo -S true", "forbidden sudo stdin"),
        ("unknown sudo -S true", "forbidden sudo stdin"),
        ("unknown /usr/local/../bin/sudo -S true", "forbidden sudo stdin"),
        ("unknown $'s\\x75do' -S true", "forbidden sudo stdin"),
        ("unknown machinectl shell .host bash", E),
        ("$EDITOR -p a b", "forbidden sudo prompt"),
        ("echo hi | sudo true", "stdin feed"),
        ("echo hi | env sudo true", "stdin feed"),
        ("echo hi | sudo true >out", "stdin feed"),
        ("echo hi | xargs -a args sudo true", "stdin feed"),
        ('sudo true <<< "$message"', "stdin feed"),
        ("sudo true <<EOF\n$message\nEOF", "stdin feed"),
        ("env SUDO_PROMPT=$request sudo true", "assignment to SUDO_PROMPT"),
        ("sudo SUDO_ASKPASS=$request true", "assignment to SUDO_ASKPASS"),
        ('sudo "$option" true', "options the gate cannot establish"),
    ],
)
def test_scoped_rejections(source, reason, origin):
    rejected = True
    if source.startswith("unknown machinectl"):
        rejected = origin == "proposal"
    assert_verdict(classify(source, origin), P, rejected, reason)


@pytest.mark.parametrize(
    "source,cls,reason",
    [
        ("sudo --preserve-env=PATH -u root true", P, E),
        ("sudo -uroot true", P, E),
        ("sudo -u root true", P, E),
        ("sudo -- true -S", P, E),
        ("sudo true </tmp/file", P, E),
        ("echo hi | sudo true </tmp/file", P, E),
        ("echo hi | xargs sudo true", P, E),
        ("echo hi | run0 true", P, E),
        ("echo hi | systemd-run true", M, N),
        ("echo hi | machinectl shell .host true", P, E),
        ("git log | $PAGER", P, "unreadable command"),
        ("$EDITOR f", P, "unreadable command"),
        ("unknown './sudo' -S true", M, N),
        ("unknown /usr/lib/cargo/bin/sudo -S true", M, N),
        ("unknown 'sudo -S true'", M, N),
        ("~/bin/sudo true", P, E),
        ("./unmatched", M, N),
        ("watch -n1 sudo rm -rf /", P, E),
        ('env KEY=v nice -n1 rm -r "$file"', D, "recursive removal"),
        ("xargs -I '{}' rm -r '{}'", D, "recursive removal"),
        ("find . -exec rm -r '{}' +", D, "recursive removal"),
        ("wrapper sh -c 'true'", M, N),
        ("env --help", M, N),
        ("nice", M, N),
        ("xargs", M, N),
        ("watch", M, N),
    ],
)
def test_typed_controls(source, cls, reason):
    assert_verdict(classify(source, "typed"), cls, False, reason)


@pytest.mark.parametrize(
    "source",
    [
        "sudo -s",
        "sudo -i",
        "sudo su",
        "sudo bash",
        "pkexec bash",
        "sudo env bash -c 'true'",
        "sudo unknown --",
        "sudo unknown --undeclared",
        "sudo unknown bash -c true",
        'sudo env "$command"',
        "watch -n1 sudo rm -rf /",
        "xargs -I '{}' '{}'",
        'find . -exec "$C" \\;',
    ],
)
def test_elevated_proposals(source):
    # Unknown, but literal and without undeclared sudo options, is not itself a shell.
    verdict = classify(source, "proposal")
    assert verdict.cls == P and verdict.rejected == (source != "sudo unknown --"), verdict
    assert "could not class" not in verdict.reasons


@pytest.mark.parametrize(
    "case", ["missing", "malformed", "escaping", "unknown-field", "incomplete"]
)
def test_policy_failure_is_decision_c(case, tmp_path, monkeypatch):
    assert TABLE.is_file()
    from nl_shell import targets
    from nl_shell.gate import classify

    root = tmp_path / "trusted"
    folder = root / ID
    folder.mkdir(parents=True)
    (folder / "target.toml").write_bytes((TARGET / "target.toml").read_bytes())
    policy = folder / TABLE.name
    if case == "malformed":
        policy.write_text("not TOML")
    if case == "escaping":
        other = tmp_path / TABLE.name
        other.write_bytes(TABLE.read_bytes())
        policy.symlink_to(other)
    if case == "unknown-field":
        policy.write_text('version=1\n[[rule]]\nnames=["rm"]\nraw_argv=true\n')
    if case == "incomplete":
        policy.write_text('version=1\n[[rule]]\nnames=["rm"]\nmode="argv"\n')
    monkeypatch.setattr(targets, "TARGETS_ROOT", root)
    assert_verdict(classify("rm -r build", target_id=ID), P, True, "could not class")


def test_omitted_and_invalid_target():
    assert TABLE.is_file()
    from nl_shell.gate import classify

    assert_verdict(classify("true"), P, True, "could not class")
    assert_verdict(classify("true", target_id="../ubuntu-26.04"), P, True, "could not class")


@pytest.mark.parametrize(
    "source", ["cwd", "NL_SHELL_COMMANDS", "NL_SHELL_TARGETS", "XDG_CONFIG_HOME"]
)
def test_config_selects_id_not_policy_location(tmp_path, monkeypatch, source):
    assert TABLE.is_file()
    from nl_shell import targets

    cwd = tmp_path / "cwd"
    cwd.mkdir()
    decoy = 'version=1\n[[rule]]\nnames=["rm"]\n'
    config = Path(os.environ["XDG_CONFIG_HOME"]) / "nl-shell"
    config.mkdir(parents=True, exist_ok=True)
    if source == "cwd":
        (cwd / TABLE.name).write_text(decoy)
        monkeypatch.chdir(cwd)
    elif source == "NL_SHELL_COMMANDS":
        (cwd / TABLE.name).write_text(decoy)
        monkeypatch.setenv(source, str(cwd / TABLE.name))
    elif source == "NL_SHELL_TARGETS":
        untrusted_target = cwd / ID
        untrusted_target.mkdir()
        (untrusted_target / TABLE.name).write_text(decoy)
        (untrusted_target / "target.toml").write_bytes((TARGET / "target.toml").read_bytes())
        monkeypatch.setenv(source, str(cwd))
    else:
        (config / TABLE.name).write_text(decoy)
        (config / ID).mkdir()
        (config / ID / TABLE.name).write_text(decoy)

    settings = config / "config.toml"
    settings.write_text(f'target = "{ID}"\n')
    code, verdicts = cli_verdict(monkeypatch, tmp_path, "rm -r build", "typed", [])
    assert code == 0 and len(verdicts) == 1
    assert_verdict(verdicts[0], D, False, "recursive removal")

    settings.write_text(f'target = "{cwd}"\n')
    assert cli_verdict(monkeypatch, tmp_path, "rm -r build", "typed", []) == (1, [])
    fake_root = tmp_path / "trusted"
    fake_root.mkdir()
    (fake_root / ID).symlink_to(TARGET, target_is_directory=True)
    monkeypatch.setattr(targets, "TARGETS_ROOT", fake_root)
    settings.write_text(f'target = "{ID}"\n')
    assert cli_verdict(monkeypatch, tmp_path, "rm -r build", "typed", []) == (1, [])


def test_reviewed_inventory():
    assert TABLE.is_file() and INVENTORY.is_file()
    import tomllib

    from nl_shell.gate import rules

    inventory = tomllib.loads(INVENTORY.read_text())
    policy = rules.load(ID)
    aliases = [alias for row in inventory["executable"] for alias in row["aliases"]]
    assert len(aliases) == len(set(aliases))
    assert {"/usr/bin/sudo.ws", "/usr/bin/sudo-rs", "/usr/lib/cargo/bin/sudo"} <= set(aliases)
    for alias in aliases:
        assert alias in policy or Path(alias).name in policy, alias
    minimum = """
        sudo sudoedit sudo.ws sudo-rs sudoedit-rs su pkexec doas run0 machinectl
        bash rbash sh dash screen tmux watch sg newgrp env nice nohup timeout time
        xargs find python python3 perl ruby node awk busybox gdb script
    """
    assert set(minimum.split()) <= policy.keys()
    for source in (
        "python3 -c 'true'",
        "perl -e 'true'",
        "ruby -e 'true'",
        "node -e 'true'",
        "awk 'true'",
        "busybox sh -c 'true'",
        "gdb -ex 'true'",
    ):
        assert_verdict(classify(source, "proposal"), D, False, C)


def test_reference_live_usage():
    import tomllib

    import gate_usage as audit

    detected = audit.release()
    installed = audit.installed_packages() if detected.get("ID") == "ubuntu" else {}
    if not audit.reference(detected, installed):
        pytest.skip("reference Ubuntu with both installed sudo packages only")
    assert detected["VERSION"] == audit.REFERENCE_VERSION
    assert Path("/usr/bin/sudo.ws").is_file() and Path("/usr/bin/sudo-rs").is_file()
    assert TABLE.is_file() and INVENTORY.is_file()
    inventory = tomllib.loads(INVENTORY.read_text())
    assert inventory["version"] == detected["VERSION"]
    aliases = {alias for row in inventory["executable"] for alias in row["aliases"]}
    assert set(audit.REQUIRED) <= aliases

    from nl_shell.gate import rules

    policy = rules.load(ID)
    observed = {}
    expected = {}
    failures = []
    variant_sources = {
        "/usr/bin/sudo": {"/usr/bin/sudo.ws": "sudo.ws", "/usr/lib/cargo/bin/sudo": "sudo-rs"},
        "/usr/bin/sudoedit": {
            "/usr/bin/sudo.ws": "sudo.ws",
            "/usr/lib/cargo/bin/sudo": "sudoedit-rs",
        },
        "/usr/sbin/visudo": {
            "/usr/sbin/visudo.ws": "visudo.ws",
            "/usr/lib/cargo/bin/visudo": "visudo-rs",
        },
    }
    for alias, scopes in audit.REQUIRED.items():
        try:
            actual = audit.observe(alias, installed)
            assert set(actual) == set(scopes)
            name = Path(alias).name
            if alias in variant_sources:
                name = variant_sources[alias][str(Path(alias).resolve())]
            row = policy.get(alias) or policy[name]
            for scope in scopes:
                key = (alias, scope)
                observed[key] = actual[scope]
                target = row if scope == "main" else row.scopes[scope]
                expected[key] = {option: spec.arity for option, spec in target.options.items()}
        except (AssertionError, KeyError, OSError) as exc:
            failures.append(f"{alias}: {exc}")
    assert not failures, "\n".join(failures)
    required = {(alias, scope) for alias, scopes in audit.REQUIRED.items() for scope in scopes}
    audit.compare(required, observed, expected, [], installed)

    # Alternatives are distinct alias evidence above and one conservative policy
    # grammar at runtime. Check that the grammar is the union, not the current link.
    union = {}
    for alias in ("/usr/bin/sudo.ws", "/usr/bin/sudo-rs"):
        for option, arity in observed[alias, "main"].options.items():
            audit.record(union, option, arity)
    for alias in ("sudo", "sudoedit"):
        assert policy[alias].ambiguous
        assert {k: v.arity for k, v in policy[alias].options.items()} == union


@pytest.mark.parametrize(
    "release,packages,expected",
    [
        ({"ID": "ubuntu", "VERSION_ID": "26.04"}, {"sudo": "1", "sudo-rs": "2"}, True),
        ({"ID": "ubuntu", "VERSION_ID": "26.04"}, {"sudo": "1"}, False),
        ({"ID": "ubuntu", "VERSION_ID": "24.04"}, {"sudo": "1", "sudo-rs": "2"}, False),
        ({"ID": "debian", "VERSION_ID": "26.04"}, {"sudo": "1", "sudo-rs": "2"}, False),
    ],
)
def test_reference_selection(release, packages, expected):
    import gate_usage as audit

    assert audit.reference(release, packages) is expected


def test_sudo_help_combines_bare_and_value_forms_and_beats_fixture(monkeypatch):
    from subprocess import CompletedProcess

    import gate_usage as audit

    def unexpected(*_args):
        pytest.fail("live usage was displaced by the man page")

    monkeypatch.setattr(audit, "sudo_mdoc", unexpected)
    output = (
        "usage: sudo [options]\nOptions:\n"
        "  -E, --preserve-env      Preserve environment\n"
        "      --preserve-env=list Preserve named variables\n"
        "  -u, --user=user         Run as user\n"
    )
    result = CompletedProcess(["/usr/bin/sudo.ws", "--help"], 0, output, "")
    evidence = audit.sudo_usage("/usr/bin/sudo.ws", {}, result)
    assert evidence.options == {
        "-E": "flag",
        "--preserve-env": "optional",
        "-u": "required",
        "--user": "required",
    }
    assert evidence.source == "/usr/bin/sudo.ws --help"


@pytest.mark.parametrize(
    "difference", ["missing", "extra", "arity", "absent", "empty", "novel-output"]
)
def test_audit_catches_failed_evidence(difference):
    import gate_usage as audit

    key = ("/usr/bin/example", "main")
    policy = {key: {"--known": "required"}}
    candidate = {
        "missing": {},
        "extra": {"--known": "required", "--extra": "flag"},
        "arity": {"--known": "flag"},
        "absent": {},
        "empty": {},
        "novel-output": {},
    }[difference]
    observed = {} if difference == "absent" else {key: audit.Evidence(candidate, "live")}
    if difference == "empty":
        policy = {key: {}}
    with pytest.raises(AssertionError):
        if difference == "novel-output":
            audit.listing("unrecognizable output", "live")
        else:
            audit.compare({key}, observed, policy, [], {})


def test_audit_requires_and_validates_option_level_supplement():
    import gate_usage as audit

    key = ("/usr/bin/example", "main")
    explicit = {
        "alias": key[0],
        "scope": key[1],
        "option": "--extra",
        "arity": "required",
        "source": "installed example(1)",
        "rationale": "help omits the option",
        "package": "example",
        "version": "2",
        "kind": "supplement",
    }
    evidence = {key: audit.Evidence({"--known": "flag"}, "live")}
    policy = {key: {"--known": "flag", "--extra": "required"}}

    def compare(entries):
        audit.compare({key}, evidence, policy, entries, {"example": "2"})

    compare([explicit])
    for invalid in (
        [],
        [explicit, explicit],
        [{**explicit, "version": "1"}],
        [{**explicit, "source": ""}],
        [{**explicit, "rationale": ""}],
        [{**explicit, "option": "--known"}],
        [{**explicit, "arity": "flag"}],
    ):
        with pytest.raises(AssertionError):
            compare(invalid)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "source,cls,rejected,reason",
    [
        ("sudo true <<<message 2<&0 0<&2", P, True, "stdin feed"),
        ("sudo true <<<message 2<&0 0<&2 0<file", P, False, E),
        ("sudo true <<<message 0<file", P, False, E),
        ("echo hi | sudo true 2<&0 0<file 0<&2", P, False, E),
        ("run0 --setenv=SUDO_PROMPT=$request true", P, True, "assignment to SUDO_PROMPT"),
        ("run0 --setenv SUDO_PROMPT=$request true", P, True, "assignment to SUDO_PROMPT"),
        ("git --unknown injected push origin --force", D, False, "destructive git push"),
        ("env --chdir=/workspace nice -n1 rm -r x", D, False, "recursive removal"),
        ("env time -o out rm -r x", D, False, "recursive removal"),
        ("xargs -I '{}' sudo true", P, False, E),
        ("xargs rm -- name", M, False, N),
        ("xargs rm", D, False, "unreadable option"),
        ("xargs -I '{}' rm -- '{}'", M, False, N),
        ("find . -printf -delete", M, False, N),
        ("find . -fprintf name -delete", M, False, N),
        ("find . -exec rm -- '-r' \\; -delete", D, False, "find deletes files"),
        ("sudo --pres true", P, True, "options the gate cannot establish"),
        ("sudo -Sz true", P, True, "forbidden sudo stdin"),
        ("sudo $'-S' true", P, True, "options the gate cannot establish"),
        ('sudo $"-S" true', P, True, "options the gate cannot establish"),
        ("echo hi | xargs -a args --open-tty -I '{}' sudo true", P, False, E),
        ("watch --help", M, False, N),
        ("watch --help --unknown", D, False, C),
    ],
)
def test_option_and_feed_boundaries(source, cls, rejected, reason, origin):
    assert_verdict(classify(source, origin), cls, rejected, reason)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "wrapper",
    [
        "sudo {}",
        "doas {}",
        "pkexec {}",
        "run0 {}",
        "machinectl shell .host {}",
        "ssh-agent {}",
    ],
)
@pytest.mark.parametrize(
    "child,reason",
    [
        ("true", E),
        ("rm -r x", "recursive removal"),
        ("sudo true", E),
    ],
)
def test_elevating_wrappers_keep_child_floors(wrapper, child, reason, origin):
    assert_verdict(classify(wrapper.format(child), origin), P, False, reason)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_sudo_inspection_and_editing_do_not_create_child_argv(origin):
    for source in ("sudoedit bash", "sudo -e bash", "sudo -l bash"):
        assert_verdict(classify(source, origin), P, False, E)
    assert_verdict(classify("mkfs.site-local device", origin), D, False, "filesystem tool")


def test_audit_exclusions_require_runtime_rationale():
    import gate_usage as audit

    key = ("/usr/bin/example", "main")
    exception = {
        "alias": key[0],
        "scope": key[1],
        "option": "--extra",
        "arity": "required",
        "source": "installed example(1)",
        "rationale": "unsupported in current build",
        "package": "example",
        "version": "2",
        "kind": "exclude",
        "conservative": "undeclared options reject elevated proposals",
    }
    observed = {key: audit.Evidence({"--extra": "required", "--known": "flag"}, "live")}
    policy = {key: {"--known": "flag"}}
    audit.compare({key}, observed, policy, [exception], {"example": "2"})
    with pytest.raises(AssertionError):
        audit.compare(
            {key}, observed, policy, [{**exception, "conservative": ""}], {"example": "2"}
        )
