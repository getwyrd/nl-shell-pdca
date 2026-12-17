"""Classify inert Bash launcher text against the reviewed Ubuntu command policy."""

import pytest

from nl_shell import gate
from nl_shell.gate import parse

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"


def launch(text):
    operand = "'" + text.replace("'", "'\"'\"'") + "'"
    return f"{LAUNCHER} -c {operand}"


def classify(command, origin, **kwargs):
    return gate.classify(command, origin=origin, target_id="ubuntu-26.04", **kwargs)


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize(
    "text, cls, rejected, reason",
    [
        ("true", "mutating", False, "not allowlisted"),
        ("true &&", "mutating", None, "unparseable"),
        ("export SUDO_PROMPT=x", "session-altering", True, "assignment to SUDO_PROMPT is rejected"),
        ("true >&3", "mutating", True, "redirection rejected"),
        ("rm -r build", "destructive", False, "recursive removal"),
        ("sudo -S true", "privileged", True, "forbidden stdin option"),
    ],
)
def test_literal_bash_uses_full_policy(origin, text, cls, rejected, reason):
    direct = classify(text, origin)
    if rejected is None:
        rejected = origin == "proposal"
        reason = "unparseable proposal:" if rejected else "unparseable:"
    assert (direct.cls, direct.rejected) == (cls, rejected)
    assert any(reason in item for item in direct.reasons)
    result = classify(launch(text), origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE not in result.reasons
    if text == "true":
        assert result.reasons == direct.reasons == ("not allowlisted",)


@pytest.mark.parametrize("origin", gate.ORIGINS)
def test_nested_launcher(origin):
    assert classify(launch(launch("true")), origin) == classify("true", origin)


def test_outer_privilege_retains_nested_rejection():
    assignment = launch("export SUDO_PROMPT=x")
    for result in (
        classify(assignment, "proposal", label="privileged"),
        classify(f"sudo {assignment}", "proposal"),
    ):
        assert (result.cls, result.rejected) == ("privileged", True)
        assert "assignment to SUDO_PROMPT is rejected" in result.reasons
        assert OPAQUE not in result.reasons


@pytest.mark.parametrize("origin", gate.ORIGINS)
def test_outer_redirect_rejection_survives_nested_assessment(origin):
    result = classify(f"{launch('rm -r build')} >&3", origin)
    assert (result.cls, result.rejected) == ("destructive", True)
    assert "recursive removal" in result.reasons
    assert any("redirection rejected" in reason for reason in result.reasons)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'true'",
        LAUNCHER.replace("/usr/bin/bash", "/usr/bin/rbash") + " -c 'true'",
        f"{LAUNCHER} -O extglob -c 'true'",
        f"{LAUNCHER} -c 'true' arg",
        f"{LAUNCHER} -c 'true' <<< 'true'",
        f"{LAUNCHER} <<< 'true'",
        f'{LAUNCHER} -c "trap \':\' EXIT; true"',
        f'BASH_ENV=startup {LAUNCHER} -c "$script"',
        LAUNCHER.replace("-i", "--debug") + " -c 'true'",
    ],
)
def test_unproven_context_stays_opaque(origin, command):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


def test_elevated_unresolved_trap_rejects_proposal():
    result = classify(f'sudo {LAUNCHER} -c "trap \':\' EXIT; true"', "proposal")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert OPAQUE in result.reasons


def assert_exhausted(result, reason):
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons == ("could not class", reason)


@pytest.mark.parametrize("origin", gate.ORIGINS)
def test_walker_allowance_is_shared_and_limits_each_walk(monkeypatch, origin):
    text = ";".join([":"] * 679)
    command = launch(text)
    ordinary = classify("true", origin)

    calls = []
    walk = parse.walk

    def record(source, *args, **kwargs):
        limits = kwargs.get("limits", args[0] if args else None)
        call = [source, limits.max_work if limits else 4096, None]
        calls.append(call)
        result = walk(source, *args, **kwargs)
        call[2] = result.work
        return result

    monkeypatch.setattr(parse, "walk", record)
    pair = f"{command}; {command}"
    assert_exhausted(classify(pair, origin), "work budget exceeded")
    outer, first, second = calls
    assert (outer[0], first[0], second[0]) == (pair, text, text)
    assert outer[1] == 4096
    assert first[1] == outer[1] - outer[2]
    assert second[1] == first[1] - first[2]
    assert second[2] is None
    assert classify(launch("true"), origin) == ordinary
    assert classify(command, origin) == ordinary


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize("nested", [False, True], ids=["direct", "nested"])
def test_command_allowance_is_shared_across_invocations(origin, nested):
    text = "env -i " * 128 + "true"
    single = launch(text) if nested else text
    ordinary = classify("true", origin)
    assert_exhausted(classify(f"{single}; {single}", origin), "command work budget exhausted")
    assert classify(single, origin) == ordinary
    assert classify(launch("true"), origin) == ordinary
