import shlex

import pytest

from nl_shell import gate


CLEAN = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
ORIGINS = ("typed", "proposal")
OPAQUE = "runs code the gate cannot read"
ASSIGNMENT = "assignment to SUDO_PROMPT is rejected"


def launcher(source):
    quoted = shlex.quote(source)
    if quoted == source:
        quoted = f"'{source}'"
    return f"{CLEAN} -c {quoted}"


def classify(command, origin, **kwargs):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin, **kwargs)


@pytest.mark.parametrize("origin", ORIGINS)
def test_literal_command_string_matches_direct_command(origin):
    result = classify(launcher("true"), origin)
    assert result == classify("true", origin)
    assert (result.cls, result.rejected, result.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )


@pytest.mark.parametrize("origin", ORIGINS)
def test_nested_parse_error_preserves_origin_policy(origin):
    direct = classify("true &&", origin)
    nested = classify(launcher("true &&"), origin)
    prefix = "unparseable proposal: " if origin == "proposal" else "unparseable: "
    parse_reasons = tuple(reason for reason in direct.reasons if reason.startswith(prefix))
    assert parse_reasons
    assert tuple(reason for reason in nested.reasons if reason.startswith(prefix)) == parse_reasons
    assert nested.cls == direct.cls == "mutating"
    assert nested.rejected == direct.rejected == (origin == "proposal")


@pytest.mark.parametrize("origin", ORIGINS)
def test_nested_protected_assignment_preserves_rejection(origin):
    source = "export SUDO_PROMPT=x"
    direct = classify(source, origin)
    nested = classify(launcher(source), origin)
    assert direct.cls == nested.cls == "session-altering"
    assert direct.rejected and nested.rejected
    assert ASSIGNMENT in direct.reasons and ASSIGNMENT in nested.reasons


def test_model_label_preserves_nested_rejection():
    result = classify(launcher("export SUDO_PROMPT=x"), "proposal", label="privileged")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert ASSIGNMENT in result.reasons
    assert "model labelled it privileged" in result.reasons


@pytest.mark.parametrize("origin", ORIGINS)
@pytest.mark.parametrize(
    ("outer", "inner"),
    [("sudo true", "printf x >&3"), ("printf x >&3", "sudo true")],
)
def test_inner_and_outer_policy_verdicts_accumulate(origin, outer, inner):
    nested = launcher(launcher(inner))
    result = classify(f"{outer}; {nested}", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "requests elevation" in result.reasons
    assert any(reason.startswith("redirection rejected") for reason in result.reasons)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("origin", ORIGINS)
@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'true'",
        f"{CLEAN.replace('/usr/bin/bash', '/usr/bin/sh')} -c 'true'",
        f"{CLEAN.replace('/usr/bin/bash', '/usr/bin/rbash')} -c 'true'",
        f"{CLEAN.replace('-i', '--debug')} -c 'true'",
        f"PATH=. {CLEAN} -c 'true'",
        "/usr/bin/env -i LC_MESSAGES=C PATH=. /usr/bin/bash --noprofile --norc -c 'ls'",
        "/usr/bin/env -i PATH=. /usr/bin/bash --noprofile --norc -c 'ls'",
        f"{CLEAN} -O extglob -c 'true'",
        f"{CLEAN} -c 'true' arg",
        f'{CLEAN} -c "$code"',
        f"{CLEAN} -c 'true' <<< 'true'",
        f"{CLEAN} <<< 'true'",
        f"{CLEAN} -c \"trap ':' EXIT; true\"",
        f"{CLEAN} -c \"trap ':' EXIT\"",
    ],
)
def test_unproven_context_stays_opaque(command, origin):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons
    assert "could not class" not in result.reasons


def test_elevated_opaque_payload_rejects_proposal():
    result = classify(f"sudo {CLEAN} -c \"trap ':' EXIT; true\"", "proposal")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "requests elevation" in result.reasons
    assert OPAQUE in result.reasons


def assert_budget_refusal(result, detail):
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons == ("could not class", detail)


@pytest.mark.parametrize("origin", ORIGINS)
def test_walker_allowance_is_shared_and_limits_each_walk(monkeypatch, origin):
    source = ";".join([":"] * 679)
    single = launcher(source)
    ordinary = classify("true", origin)
    assert classify(single, origin) == ordinary

    original_walk = gate.parse.walk
    attempts = []
    completed_work = []

    def observe(text, *args, **kwargs):
        attempts.append((text, kwargs["limits"].max_work))
        walked = original_walk(text, *args, **kwargs)
        completed_work.append(walked.work)
        return walked

    monkeypatch.setattr(gate.parse, "walk", observe)
    pair = f"{single}; {single}"
    result = classify(pair, origin)
    assert_budget_refusal(result, "work budget exceeded")
    outer_work, first_nested_work = completed_work
    assert attempts == [
        (pair, 4096),
        (source, 4096 - outer_work),
        (source, 4096 - outer_work - first_nested_work),
    ]
    assert classify(single, origin) == ordinary


@pytest.mark.parametrize("origin", ORIGINS)
@pytest.mark.parametrize("nested", [False, True], ids=["direct", "nested"])
def test_command_allowance_is_shared_across_siblings(origin, nested):
    source = "env -i " * 128 + "true"
    single = launcher(source) if nested else source
    ordinary = classify("true", origin)
    assert classify(single, origin) == ordinary
    assert_budget_refusal(classify(f"{single}; {single}", origin), "command work budget exhausted")
    assert classify(single, origin) == ordinary
