"""Immediate Bash text is policy input. None of these command strings are executed."""

import shlex

import pytest

from nl_shell import gate
from nl_shell.gate import parse

TARGET = "ubuntu-26.04"
CLEAN = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"
DESCRIPTOR = "redirection rejected (descriptor other than 0, 1 or 2): 3>example"


def launch(text):
    return f"{CLEAN} -c {shlex.quote(text)}"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def assess(command, origin):
    return gate.classify(command, target_id=TARGET, origin=origin)


def ordinary(result):
    assert (result.cls, result.rejected) == ("mutating", False), result
    assert "not allowlisted" in result.reasons
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        launch("true"),
        launch(launch("true")),
        f"{CLEAN} <<< true",
        f"{CLEAN} <<'END'\ntrue\nEND",
    ],
)
def test_literal_bash(command, origin):
    ordinary(assess("true", origin))
    ordinary(assess(command, origin))


def test_eval_floor_and_payload(origin):
    result = assess(launch("eval true"), origin)
    assert (result.cls, result.rejected) == ("session-altering", False)
    assert {"session builtin", "not allowlisted"} <= set(result.reasons)
    assert OPAQUE not in result.reasons
    result = assess(launch("eval 'echo ok 3>example'"), origin)
    assert (result.cls, result.rejected) == ("session-altering", True)
    assert DESCRIPTOR in result.reasons


def test_sole_eval_inherits_stdin(origin):
    result = assess(launch("eval 'sudo true'") + " <<< data", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {"requests elevation", "forbidden stdin feed", "session builtin"} <= set(result.reasons)
    assert OPAQUE not in result.reasons


def test_sole_eval_redirect_replaces_stdin(origin):
    source = "eval " + shlex.quote(CLEAN) + " <<< true"
    result = assess(launch(source) + " <<< 'echo ok 3>example'", origin)
    assert (result.cls, result.rejected) == ("session-altering", False)
    assert {"not allowlisted", "session builtin"} <= set(result.reasons)
    assert OPAQUE not in result.reasons and DESCRIPTOR not in result.reasons


def test_nested_parse_verdict(origin):
    direct = assess("true &&", origin)
    result = assess(launch("true &&"), origin)
    assert (result.cls, result.rejected) == (direct.cls, origin == "proposal")
    reason = "unparseable proposal:" if origin == "proposal" else "unparseable:"
    assert any(r.startswith(reason) and r in result.reasons for r in direct.reasons)
    assert OPAQUE not in result.reasons


def test_outer_redirect(origin):
    result = assess(launch("true") + " 3>example", origin)
    assert (result.cls, result.rejected) == ("mutating", True)
    assert DESCRIPTOR in result.reasons
    assert OPAQUE not in result.reasons


def test_elevation(origin):
    result = assess(launch("sudo true") + " <<< data", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {"requests elevation", "forbidden stdin feed"} <= set(result.reasons)
    result = assess("sudo " + launch("true --unreviewed"), origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal")
    assert "requests elevation" in result.reasons and OPAQUE not in result.reasons
    if origin == "proposal":
        assert "undeclared elevated option" in result.reasons


def test_inherited_script(origin):
    direct = assess("echo ok 3>example", origin)
    wrapped = assess(launch(CLEAN) + " <<< 'echo ok 3>example'", origin)
    assert (wrapped.cls, wrapped.rejected) == (direct.cls, True)
    assert DESCRIPTOR in direct.reasons and DESCRIPTOR in wrapped.reasons
    assert OPAQUE not in wrapped.reasons


def test_child_overrides_script(origin):
    result = assess(launch(CLEAN + " <<< true") + " <<< 'echo ok 3>example'", origin)
    ordinary(result)
    assert DESCRIPTOR not in result.reasons


@pytest.mark.parametrize(
    "consumer", [CLEAN + " < file", "read line; " + CLEAN, "for i in a b; do " + CLEAN + "; done"]
)
def test_unproven_remaining_bytes(consumer, origin):
    result = assess(launch(consumer) + " <<< 'echo ok 3>example'", origin)
    assert result.cls in {"destructive", "privileged"} and OPAQUE in result.reasons
    assert DESCRIPTOR not in result.reasons


@pytest.mark.parametrize(
    "redirect",
    [
        "<<< '  # first line\necho ok 3>example'",
        "<<'END'\n  # first line\necho ok 3>example\nEND",
    ],
)
def test_exact_inherited_bytes(monkeypatch, redirect, origin):
    from bashwalker import DEFAULT_LIMITS

    seen = []
    real_walk = parse.walk

    def record(source, limits=DEFAULT_LIMITS):
        seen.append(source)
        return real_walk(source, limits=limits)

    monkeypatch.setattr(parse, "walk", record)
    result = assess(launch(CLEAN) + " " + redirect, origin)
    assert result.rejected and DESCRIPTOR in result.reasons
    assert seen[-1] == "  # first line\necho ok 3>example\n"


def test_script_cannot_reuse_its_stdin(origin):
    result = assess(f"{CLEAN} <<< {shlex.quote(CLEAN)}", origin)
    assert result.cls == "destructive" and OPAQUE in result.reasons
    assert gate.COULD_NOT_CLASS not in result.reasons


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
        f"{CLEAN} < script",
        f'{CLEAN} -c "$code"',
        f"{CLEAN} -c true extra",
        launch("eval true false"),
        launch('eval "$code"'),
        launch("true; eval true"),
        CLEAN.replace("/usr/bin/bash", "/usr/bin/rbash") + " -c true",
        CLEAN.replace("LC_MESSAGES=C", "LC_MESSAGES=C BASH_ENV=f") + " -c true",
        CLEAN.replace("/usr/bin/env", "env") + " -c true",
        CLEAN.replace("/usr/bin/bash", "/other/bash") + " -c true",
        *[
            f"{CLEAN} {option} -c true"
            for option in (
                "-l",
                "-i",
                "--login",
                "--posix",
                "-n",
                "-r",
                "-O extglob",
                "-o posix",
                "--rcfile startup",
                "--unknown",
            )
        ],
    ],
)
def test_opaque_context_or_code(command, origin):
    result = assess(command, origin)
    assert result.cls in {"destructive", "privileged"} and OPAQUE in result.reasons, result
    if command.startswith("BASH_ENV=") and origin == "proposal":
        assert result.rejected
        assert any(r.startswith("unparseable proposal:") for r in result.reasons)


def pair(command):
    return f"{command};{command}"


def exhausted(result, reason):
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert result.reasons == ("could not class", reason)


def test_shared_walker_budget(monkeypatch, origin):
    from bashwalker import DEFAULT_LIMITS

    real_walk = parse.walk
    calls = []

    def recording_walk(source, limits=DEFAULT_LIMITS):
        calls.append(limits.max_work)
        return real_walk(source, limits=limits)

    monkeypatch.setattr(parse, "walk", recording_walk)
    fits = launch(";".join([":"] * 678))
    over = launch(";".join([":"] * 679))
    exhausted(assess(pair(over), origin), "work budget exceeded")
    assert calls == [4096, 4075, 2037]
    ordinary(assess(over, origin))
    ordinary(assess(pair(fits), origin))


def test_shared_command_budget(origin):
    fits = launch("env -i " * 125 + "true")
    over = launch("env -i " * 128 + "true")
    exhausted(assess(pair(over), origin), "command work budget exhausted")
    exhausted(assess(pair("env -i " * 128 + "true"), origin), "command work budget exhausted")
    ordinary(assess(over, origin))
    ordinary(assess(pair(fits), origin))
