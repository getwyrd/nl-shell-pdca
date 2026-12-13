"""Public command-policy regressions. Classifier inputs are never executed."""

import io

import pytest


TARGET = "ubuntu-26.04"


@pytest.mark.parametrize(
    ("source", "origin", "expected"),
    [
        pytest.param("rm -r build", "typed", ("destructive", False, "recursive removal"), id="rm"),
        pytest.param("sudo true", "typed", ("privileged", False, "requests elevation"), id="sudo"),
        pytest.param(
            "sudo -S true",
            "proposal",
            ("privileged", True, "forbidden sudo stdin option"),
            id="sudo-stdin-proposal",
        ),
        pytest.param(
            "sudo -S true",
            "typed",
            ("privileged", True, "forbidden sudo stdin option"),
            id="sudo-stdin-typed",
        ),
    ],
)
def test_public_stub_verdicts(tmp_path, monkeypatch, source, origin, expected):
    from nl_shell import cli
    from nl_shell.repl import Repl

    release = tmp_path / "os-release"
    release.write_text('ID=other\nVERSION_ID="0"\n', encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    verdicts = []

    def interactive(cls, status_lines=(), **kwargs):
        def read(_prompt):
            raise EOFError

        repl = cls(read, io.StringIO(), status_lines, **kwargs)
        verdicts.append(repl._assess(source, origin=origin).assessment.verdict)
        return repl

    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    assert cli.main(["--target", TARGET], os_release_paths=[release]) == 0
    (verdict,) = verdicts
    cls, rejected, reason = expected
    assert (verdict.cls, verdict.rejected, reason in verdict.reasons) == (cls, rejected, True), verdict


def _selected():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "targets"
    assert (root / TARGET / "commands.toml").is_file(), "missing shipped command policy"
    return root


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("source", "cls", "rejection", "reason"),
    [
        ("sudo true", "privileged", False, "requests elevation"),
        ("doas true", "privileged", False, "requests elevation"),
        ("pkexec true", "privileged", False, "requests elevation"),
        ("run0 true", "privileged", False, "requests elevation"),
        ("machinectl shell .host /bin/true", "privileged", False, "requests elevation"),
        ("machinectl list", "mutating", False, "not allowlisted"),
        ("rm build", "mutating", False, "not allowlisted"),
        ("rm -fr build", "destructive", False, "recursive removal"),
        ("rm -- -r", "mutating", False, "not allowlisted"),
        ("rm cache-*", "destructive", False, "glob operand"),
        ("rm 'cache-*'", "mutating", False, "not allowlisted"),
        ("dd of=output", "destructive", False, "writes raw data"),
        *[(f"{name} disk.img", "destructive", False, "creates a filesystem")
          for name in ("mkfs", "mkfs.ext4", "mke2fs", "mkswap")],
        ("wipefs image", "destructive", False, "erases filesystem signatures"),
        *[(f"{name} sample", "destructive", False, "destroys file contents")
          for name in ("shred", "truncate")],
        *[(f"{name} disk.img", "destructive", False, "edits disk partitions")
          for name in ("fdisk", "sfdisk", "parted", "gdisk")],
        ("chmod 644 sample", "mutating", False, "not allowlisted"),
        ("chown owner sample", "mutating", False, "not allowlisted"),
        ("chmod 644 sample -R", "destructive", False, "recursive ownership or permission"),
        ("chown -R owner sample", "destructive", False, "recursive ownership or permission"),
        ("find . -print", "mutating", False, "not allowlisted"),
        ("find . -delete", "destructive", False, "find deletes files"),
        ("git clean", "destructive", False, "Git clean"),
        ("git status", "mutating", False, "not allowlisted"),
        ("git reset --soft", "mutating", False, "not allowlisted"),
        ("git reset --hard", "destructive", False, "hard Git reset"),
        ("git push origin main", "mutating", False, "not allowlisted"),
        *[(f"git push {args}", "destructive", False, "forceful Git push")
          for args in ("--force origin main", "origin +main", "--mirror", "--delete origin main")],
        ("systemctl status ssh", "mutating", False, "not allowlisted"),
        *[(f"systemctl {verb} sample", "destructive", False, f"systemctl {verb}")
          for verb in ("disable", "mask", "stop", "kill", "isolate", "poweroff", "reboot", "halt")],
        ("kill -9 12", "mutating", False, "not allowlisted"),
        ("kill -9 -1", "destructive", False, "SIGKILL"),
        ("script --command='printf harmless'", "destructive", False, "runs code the gate cannot read"),
        ("watch 'sudo true'", "destructive", False, "runs code the gate cannot read"),
        ("git -c core.pager=sh log", "mutating", False, "not allowlisted"),
        ("git log | printf '%s' test", "mutating", False, "not allowlisted"),
        ("printf a | sudo true", "privileged", True, "forbidden stdin feed"),
        ("sudo true <input.txt", "privileged", False, "requests elevation"),
    ],
)
def test_independent_effects(source, cls, rejection, reason, origin):
    _selected()
    from nl_shell import gate

    result = gate.classify(source, origin=origin, target_id=TARGET)
    assert (result.cls, result.rejected) == (cls, rejection), result
    assert any(reason in item for item in result.reasons), result
    assert "could not class" not in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "wrapper",
    [
        "env A=1 {}",
        "nice -n1 {}",
        "nohup {}",
        "timeout -k2 5 {}",
        "time -p {}",
        "xargs {}",
        "find . -exec {} \\;",
        "find . -execdir {} \\;",
        "find . -ok {} \\;",
        "find . -okdir {} \\;",
    ],
)
def test_argv_wrapper_children(wrapper, origin):
    _selected()
    from nl_shell import gate

    for source, cls, reason in [
        ("true", "mutating", "not allowlisted"),
        ("rm -r cache", "destructive", "recursive removal"),
        ("sudo true", "privileged", "requests elevation"),
    ]:
        result = gate.classify(wrapper.format(source), origin=origin, target_id=TARGET)
        assert (result.cls, result.rejected) == (cls, False), result
        assert reason in result.reasons
        assert "could not class" not in result.reasons


@pytest.mark.parametrize("state", ["omitted", "missing", "malformed", "escaping"])
def test_unavailable_policy_is_decision_c(tmp_path, monkeypatch, state):
    original = _selected()
    from nl_shell import gate, targets

    root = tmp_path / "trusted"
    folder = root / TARGET
    folder.mkdir(parents=True)
    (folder / "target.toml").write_bytes((original / TARGET / "target.toml").read_bytes())
    policy = folder / "commands.toml"
    if state == "malformed":
        policy.write_text("version = [", encoding="utf-8")
    if state == "escaping":
        policy.symlink_to(original / TARGET / "commands.toml")
    monkeypatch.setattr(targets, "TARGETS_ROOT", root)
    kwargs = {} if state == "omitted" else {"target_id": TARGET}
    result = gate.classify("true", **kwargs)
    assert (result.cls, result.rejected, result.reasons[0]) == (
        "privileged", True, "could not class",
    )


def test_sudo_help_combines_bare_and_value_forms_and_beats_fixture():
    import gate_usage as audit

    # Relevant forms from the observed sudo.ws listing, as quoted in the brief.
    live = audit.Evidence(
        "usage: sudo [options]\n"
        "  -E, --preserve-env    preserve the environment\n"
        "  --preserve-env=list    preserve named variables\n"
        "  --    end of options\n",
        "reference", live=True,
    )
    old = audit.Evidence("usage: sudo [options]\n  -Z    stale", "reference", live=False)
    assert audit.listing(audit.select(live, old)) == {
        "-E": "flag",
        "--preserve-env": "optional",
    }


def test_cifs_usage_lists_values_of_o():
    import gate_usage as audit

    # Shape captured in the brief. This checks the parser, not installed usage.
    assert audit.cifs_suboptions("Usage: mount.cifs\nOptions:\n\tuser=<arg>\n") == {
        "user": "required",
    }


@pytest.mark.parametrize(
    ("release", "versions", "expected"),
    [
        ({"ID": "ubuntu", "VERSION_ID": "26.04"}, {"sudo": "a", "sudo-rs": "b"}, True),
        ({"ID": "ubuntu", "VERSION_ID": "26.04"}, {"sudo": "a"}, False),
        ({"ID": "ubuntu", "VERSION_ID": "24.04"}, {"sudo": "a", "sudo-rs": "b"}, False),
        ({"ID": "test", "VERSION_ID": "26.04"}, {"sudo": "a", "sudo-rs": "b"}, False),
    ],
)
def test_audit_topology_predicate(release, versions, expected):
    import gate_usage as audit

    assert audit.reference_topology(release, versions) is expected


def test_audit_equality_and_version_matched_supplement():
    import gate_usage as audit

    scope = ("demo", "global")
    policy = {scope: {"-A": "required"}}
    version = {"demo": "pkg-version"}
    for observed in ({}, {scope: {}}, {scope: {"-A": "flag"}}, {scope: {"-A": "required", "-B": "flag"}}):
        with pytest.raises(AssertionError):
            audit.compare({scope}, policy, observed, version, ())
    with pytest.raises(AssertionError):
        audit.listing("Usage: demo\n")
    assert audit.listing("Usage: demo\nOptions: none\n") == {}
    exception = audit.ExceptionRow(
        "demo", "global", "-A", "required", "pkg-version", "synopsis", "omitted from listing",
    )
    audit.compare({scope}, policy, {scope: {}}, version, (exception,))
    with pytest.raises(AssertionError):
        audit.compare({scope}, policy, {scope: {}}, version, (exception, exception))
    with pytest.raises(AssertionError):
        audit.compare({scope}, policy, policy, version, (exception,))
    with pytest.raises(AssertionError):
        audit.compare({scope}, policy, {scope: {}}, {"demo": "new-version"}, (exception,))


def test_reference_live_usage():
    import os
    from pathlib import Path
    import subprocess
    import tomllib

    import gate_usage as audit

    env = {"PATH": "/usr/bin:/usr/sbin", "LC_ALL": "C"}
    release = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                key, _, value = line.partition("=")
                release[key] = value.strip('"')
    except FileNotFoundError:
        pass
    if (release.get("ID"), release.get("VERSION_ID")) != ("ubuntu", "26.04"):
        pytest.skip("not the Ubuntu 26.04 reference topology")
    packages = subprocess.run(
        ["/usr/bin/dpkg-query", "-W", "-f=${Package}\t${db:Status-Status}\t${Version}\n"],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=10, check=True, text=True, env=env,
    )
    versions = {
        pkg: version for pkg, status, version in
        (line.split("\t") for line in packages.stdout.splitlines()) if status == "installed"
    }
    if not audit.reference_topology(release, versions):
        pytest.skip("the reference topology requires both installed sudo packages")
    root = _selected()
    folder = root / TARGET
    assert (folder / "inventory.toml").is_file(), "missing shipped inventory"
    assert release["VERSION"] == "26.04.1 LTS (Resolute Raccoon)"
    inventory = tomllib.loads((folder / "inventory.toml").read_text(encoding="utf-8"))
    assert inventory["version"] == release["VERSION"]
    policy = tomllib.loads((folder / "commands.toml").read_text(encoding="utf-8"))
    aliases = {
        "sudo.ws": ("/usr/bin/sudo.ws", "sudo"),
        "sudo-rs": ("/usr/bin/sudo-rs", "sudo-rs"),
    }
    scopes = {(name, "global") for name in aliases}
    compiled = {
        (alias, "global"): {
            option: "optional" if arity == "next-nonoption" else arity
            for option, arity in row.get("options", {}).items()
        }
        for row in policy["command"] for alias in row["names"] if alias in aliases
    }
    usage = {}
    blocked = {}
    alias_versions = {}
    for alias, (path, pkg) in aliases.items():
        assert Path(path).is_file() and os.access(path, os.X_OK), path
        alias_versions[alias] = versions[pkg]
        result = subprocess.run(
            [path, "--help"], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=5, check=False, text=True, env=env,
        )
        output = result.stdout + result.stderr
        try:
            usage[alias, "global"] = audit.listing(output)
        except AssertionError:
            blocked[alias] = (result.returncode, output)
    assert not blocked, blocked
    audit.compare(scopes, compiled, usage, alias_versions, audit.SUDO_EXCEPTIONS)


def test_config_selects_only_trusted_shipped_policy(tmp_path, monkeypatch, capsys):
    _selected()
    from nl_shell import cli
    from nl_shell.repl import Repl

    release = tmp_path / "os-release"
    release.write_text('ID=other\nVERSION_ID="0"\n', encoding="utf-8")
    config_home = tmp_path / "config"
    config_folder = config_home / "nl-shell"
    config_folder.mkdir(parents=True)
    config = config_folder / "config.toml"
    config.write_text(f'target = "{TARGET}"\n', encoding="utf-8")
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    for folder in (tmp_path, config_home, foreign):
        (folder / "commands.toml").write_text("not the reviewed policy", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NL_SHELL_COMMANDS", str(foreign / "commands.toml"))
    monkeypatch.setenv("NL_SHELL_TARGETS", str(foreign))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    verdicts = []

    def interactive(cls, status_lines=(), **kwargs):
        def read(_prompt):
            raise EOFError

        repl = cls(read, io.StringIO(), status_lines, **kwargs)
        verdicts.append(repl._assess("rm -r cache", origin="typed").assessment.verdict)
        return repl

    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    assert cli.main([], os_release_paths=[release]) == 0
    assert "does not match" in capsys.readouterr().err
    (verdict,) = verdicts
    assert (verdict.cls, verdict.rejected) == ("destructive", False)
    assert "recursive removal" in verdict.reasons
    config.write_text(f'target = "{foreign}"\n', encoding="utf-8")
    assert cli.main([], os_release_paths=[release]) == 1
    assert len(verdicts) == 1


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("source", "cls", "reason"),
    [
        ("alias name=true", "session-altering", "session-altering builtin"),
        ("unalias name", "session-altering", "session-altering builtin"),
        ("trap 'true' EXIT", "session-altering", "session-altering builtin"),
        ("exec true", "session-altering", "session-altering builtin"),
        ("builtin true", "session-altering", "session-altering builtin"),
        ("command true", "session-altering", "session-altering builtin"),
        ("command -v true", "mutating", "not allowlisted"),
        ("command -V true", "mutating", "not allowlisted"),
        ("eval 'true'", "destructive", "runs code the gate cannot read"),
        ("source sample", "destructive", "runs code the gate cannot read"),
        (". sample", "destructive", "runs code the gate cannot read"),
        *[(f"{name} sample", "session-altering", "session-altering builtin")
          for name in ("enable", "set", "shopt", "bind", "complete", "hash", "export", "unset")],
        *[(f"{name} sample=1", "session-altering", "builtin writes variables")
          for name in ("declare", "typeset", "local", "readonly")],
    ],
)
def test_builtin_floors(source, cls, reason, origin):
    _selected()
    from nl_shell import gate

    result = gate.classify(source, origin=origin, target_id=TARGET)
    shell_rejects = origin == "proposal" and source in {"alias name=true", "enable sample"}
    assert (result.cls, result.rejected) == (cls, shell_rejects), result
    if shell_rejects:
        assert any("unparseable proposal" in detail for detail in result.reasons)
    assert reason in result.reasons
    assert "could not class" not in result.reasons


def test_installed_alias_inventory_covers_reviewed_classes():
    from pathlib import Path
    import tomllib

    folder = _selected() / TARGET
    assert (folder / "inventory.toml").is_file(), "missing shipped inventory"
    inventory = tomllib.loads((folder / "inventory.toml").read_text(encoding="utf-8"))
    installed = {Path(path).name: item for item in inventory["executable"] for path in item["aliases"]}
    required = """
        sudo sudo.ws sudo-rs sudoedit sudoedit-rs su su-rs pkexec
        passwd mount umount mount.cifs mount.smb3 ssh-agent mtr-packet ping
        bash rbash sh dash static-sh screen busybox python3 python3.14 perl node awk gdb
        sg newgrp mke2fs mkswap
    """.split()
    assert set(required) <= installed.keys()
    assert len({installed[name]["realpath"] for name in ("sudo.ws", "sudo-rs")}) == 2
    assert installed["mount.cifs"] == installed["mount.smb3"]
    assert installed["mtr-packet"]["capability_xattr"]
    assert "/usr/lib/cargo/bin" in inventory["locations"]


@pytest.mark.parametrize(
    ("source", "expected", "reason"),
    [
        ("find . -name -delete -print", ("mutating", False), "not allowlisted"),
        ("find . -exec rm {} \\;", ("destructive", False), "removal of files selected"),
        ("find . -exec rm -r {} +", ("destructive", False), "recursive removal"),
        ("find . -ok plus + {} \\;", ("mutating", False), "not allowlisted"),
        ("printf a | xargs sudo true", ("privileged", False), "requests elevation"),
        ("printf a | xargs --arg-file input sudo true", ("privileged", True), "forbidden stdin feed"),
        ("xargs -I@ @ sample", ("privileged", False), "unreadable command word"),
        ("xargs -I@ cat @", ("mutating", False), "not allowlisted"),
        ("git log | $PAGER", ("privileged", False), "unreadable command word"),
        ("$EDITOR sample", ("privileged", False), "unreadable command word"),
    ],
)
def test_inherited_facts_and_replacement(source, expected, reason):
    _selected()
    from nl_shell import gate

    result = gate.classify(source, target_id=TARGET)
    assert (result.cls, result.rejected) == expected, result
    assert any(reason in detail for detail in result.reasons), result
    assert "could not class" not in result.reasons
