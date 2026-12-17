"""Immediate Bash text through the public gate. All command strings are policy inputs."""

import shlex
from pathlib import Path

import pytest

from nl_shell import gate

BASH = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"
DESCRIPTOR = "redirection rejected (descriptor other than 0, 1 or 2)"


def launch(text):
    return f"{BASH} -c {shlex.quote(text)}"


def script(text, form):
    if form == "herestring":
        return f"{BASH} <<< {shlex.quote(text)}"
    return f"{BASH} <<'END'\n{text}\nEND"


@pytest.fixture(params=gate.ORIGINS)
def origin(request):
    return request.param


def assess(command, origin):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def has(result, category):
    return any(reason.startswith(category) for reason in result.reasons)


def ordinary(result):
    assert (result.cls, result.rejected) == ("mutating", False), result
    assert "not allowlisted" in result.reasons
    assert OPAQUE not in result.reasons


def opaque(result):
    assert result.cls in {"destructive", "privileged"}, result
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        launch("true"),
        launch(launch("true")),
        script("true", "herestring"),
        script("true", "heredoc"),
    ],
)
def test_literal_true(command, origin):
    direct = assess("true", origin)
    ordinary(direct)
    assert assess(command, origin) == direct


def test_nested_policy_uses_selected_target(tmp_path, monkeypatch, origin):
    from nl_shell import targets

    reviewed = Path(__file__).parents[1] / "targets" / "ubuntu-26.04"
    selected = tmp_path / "policy-test"
    selected.mkdir()
    manifest = (
        (reviewed / "target.toml").read_text().replace('id = "ubuntu-26.04"', 'id = "policy-test"')
    )
    (selected / "target.toml").write_text(manifest)
    policy = (reviewed / "commands.toml").read_text()
    (selected / "commands.toml").write_text(
        policy
        + """
[[command]]
names = ["policy-probe"]
mode = "operands"
floor = "destructive"
reason = "selected target rule"
"""
    )
    monkeypatch.setattr(targets, "TARGETS_ROOT", tmp_path)
    result = gate.classify(launch("policy-probe"), target_id=selected.name, origin=origin)
    assert (result.cls, result.rejected) == ("destructive", False)
    assert "selected target rule" in result.reasons
    assert OPAQUE not in result.reasons


def test_single_eval(origin):
    result = assess(launch("eval true"), origin)
    assert (result.cls, result.rejected) == ("session-altering", False)
    assert "session builtin" in result.reasons
    assert OPAQUE not in result.reasons


def test_nested_parse(origin):
    direct = assess("true &&", origin)
    wrapped = assess(launch("true &&"), origin)
    assert (wrapped.cls, wrapped.rejected) == (direct.cls, direct.rejected)
    assert set(wrapped.reasons) == set(direct.reasons)
    assert wrapped.rejected == (origin == "proposal")
    assert has(wrapped, "unparseable proposal:" if wrapped.rejected else "unparseable:")


def test_outer_redirect(origin):
    result = assess(launch("true") + " 3>example", origin)
    assert result.rejected and has(result, DESCRIPTOR)
    assert OPAQUE not in result.reasons


def test_elevation(origin):
    result = assess(launch("sudo -S true"), origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {"requests elevation", "forbidden stdin option"} <= set(result.reasons)
    result = assess("sudo " + launch("bash -c true"), origin)
    opaque(result)
    assert result.rejected == (origin == "proposal")
    assert "requests elevation" in result.reasons


def test_nested_policy_receives_elevation(origin):
    result = assess("sudo " + launch("true --unreviewed"), origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal")
    assert "requests elevation" in result.reasons
    assert ("undeclared elevated option" in result.reasons) == (origin == "proposal")
    assert OPAQUE not in result.reasons


def test_inherited_sudo_feed(origin):
    result = assess(launch("sudo true") + " <<< data", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons


@pytest.mark.parametrize(
    "child, expected",
    [
        (BASH, "descriptor"),
        (BASH + " <<< true", "ordinary"),
        (BASH + " <file", "opaque"),
        ("read -r line; " + BASH, "opaque"),
        ("for i in a b; do " + BASH + "; done", "opaque"),
    ],
)
def test_nested_stdin(child, expected, origin):
    payload = "echo ok 3>example"
    result = assess(launch(child) + " <<< " + shlex.quote(payload), origin)
    if expected == "descriptor":
        direct = assess(payload, origin)
        assert direct.rejected and has(direct, DESCRIPTOR)
        assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
        assert set(result.reasons) == set(direct.reasons)
    elif expected == "ordinary":
        ordinary(result)
    else:
        opaque(result)
        assert not has(result, DESCRIPTOR)


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
@pytest.mark.parametrize(
    "text", ["read -r line\ntrue", "exec 0<input\ntrue", "select item in one; do true; done"]
)
def test_script_parser_may_lose_input(form, text, origin):
    opaque(assess(script(text, form), origin))


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
def test_intact_script_stream(form, origin):
    ordinary(assess(script("true\necho ok", form), origin))
    ordinary(assess(script("read -r <<< data\ntrue", form), origin))
    ordinary(assess(script(BASH + " <<< true", form), origin))
    result = assess(script("eval true", form), origin)
    assert (result.cls, result.rejected) == ("session-altering", False)
    assert "session builtin" in result.reasons and OPAQUE not in result.reasons
    opaque(assess(script("eval 'exec 0<input'", form), origin))
    # The script belongs to this parser. Its child cannot reuse all the script bytes.
    opaque(assess(script(BASH, form), origin))


@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'true'",
        "BASH_ENV=f bash -c 'true'",
        "bash -l -c true",
        "bash --login -c true",
        "bash -i -c true",
        "eval true",
        "sh -c true",
        "dash -c true",
        "su -c true",
        BASH + ' -c "$code"',
        BASH + " <script",
        BASH + " -c true arg0",
        launch("eval true true"),
        launch('eval "$code"'),
        launch("true; eval true"),
        BASH + " -l -c true",
        BASH + " -i -c true",
        BASH + " --rcfile config -c true",
        BASH + " -O extglob -c true",
        BASH + " -o posix -c true",
        BASH + " --posix -c true",
        BASH + " -n -c true",
        BASH + " -r -c true",
        BASH + " --unknown -c true",
        BASH.replace("/usr/bin/bash", "/usr/bin/rbash") + " -c true",
        BASH.replace("LC_MESSAGES=C", "LC_MESSAGES=C BASH_ENV=f") + " -c true",
        BASH.replace("/usr/bin/env", "/outside/env") + " -c true",
        "/outside/sudo " + launch("true"),
    ],
)
def test_unproven_context_or_operand(command, origin):
    result = assess(command, origin)
    opaque(result)
    if command.startswith("BASH_ENV=") and origin == "proposal":
        assert result.rejected and has(result, "unparseable proposal:")


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
def test_script_bytes(form, origin, monkeypatch):
    from nl_shell.gate import parse

    real_walk = parse.walk
    inputs = []

    def observe(source, *args, **kwargs):
        inputs.append(source)
        return real_walk(source, *args, **kwargs)

    monkeypatch.setattr(parse, "walk", observe)
    command = script("\n  true  ", form)
    ordinary(assess(command, origin))
    assert inputs == [command, "\n  true  \n"]


def test_walk_budget(origin, monkeypatch):
    from nl_shell.gate import parse

    real_walk = parse.walk
    limits_seen = []

    def observe(source, limits=None):
        if limits is None:
            return real_walk(source)
        limits_seen.append(limits.max_work)
        return real_walk(source, limits=limits)

    monkeypatch.setattr(parse, "walk", observe)
    large = launch(";".join([":"] * 679))
    small = launch(";".join([":"] * 678))
    ordinary(assess(large, origin))
    limits_seen.clear()
    result = assess(large + "; " + large, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons == ("could not class", "work budget exceeded")
    assert limits_seen == [4096, 4075, 2037]
    ordinary(assess(small + "; " + small, origin))


def test_command_budget(origin):
    large = launch("env -i " * 128 + "true")
    small = launch("env -i " * 125 + "true")
    ordinary(assess(large, origin))
    result = assess(large + "; " + large, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons == ("could not class", "command work budget exhausted")
    ordinary(assess(small + "; " + small, origin))
