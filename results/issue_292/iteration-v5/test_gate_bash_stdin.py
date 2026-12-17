"""Public classifier decisions for the Ubuntu clean Bash launcher reading fd 0."""

import re
import shlex
import shutil

import pytest

from nl_shell import gate, targets

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def classify(source, origin, **kwargs):
    return gate.classify(source, target_id="ubuntu-26.04", origin=origin, **kwargs)


def here_string(script):
    return f"{LAUNCHER} <<< {shlex.quote(script)}"


@pytest.mark.parametrize("feed", ["<<< 'true'", "<<'EOF'\ntrue\nEOF", '<<"EOF"\ntrue\nEOF'])
def test_literal_true(origin, feed):
    direct = classify("true", origin)
    assert direct == gate.Result("mutating", ("not allowlisted",), False)
    assert classify(f"{LAUNCHER} {feed}", origin) == direct


@pytest.mark.parametrize(
    "feed",
    [
        "<<< 'true' <<< 'export SUDO_PROMPT=x'",
        "<<'EOF'\n\n  true\nexport SUDO_PROMPT=x\nEOF",
        '<<"END"\nexport SUDO_PROMPT=x\nEND',
    ],
)
def test_effective_script_keeps_protected_assignment(origin, feed):
    direct = classify("export SUDO_PROMPT=x", origin)
    assert direct.rejected and "assignment to SUDO_PROMPT is rejected" in direct.reasons
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == (direct.cls, True)
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE not in result.reasons


def test_overwritten_script_is_data(origin):
    assert classify(f"{LAUNCHER} <<< 'export SUDO_PROMPT=x' <<< 'true'", origin) == classify(
        "true", origin
    )


def test_label_raises_combined_verdict():
    result = classify(here_string("export SUDO_ASKPASS=x"), "proposal", label="privileged")
    assert result.cls == "privileged" and result.rejected
    assert "model labelled it privileged" in result.reasons
    assert "assignment to SUDO_ASKPASS is rejected" in result.reasons


def test_outer_elevation_keeps_feed_rejection(origin):
    result = classify(f"sudo {LAUNCHER} <<< 'true'", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons


def test_outer_elevation_keeps_opaque_rejection():
    result = classify(f'sudo {LAUNCHER} <<< "$x"', "proposal")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {OPAQUE, "forbidden stdin feed"} <= set(result.reasons)


@pytest.mark.parametrize(
    "command",
    [
        f'{LAUNCHER} <<< "$x"',
        f"{LAUNCHER} <<EOF\n$x\nEOF",
        f"{LAUNCHER} <<EOF\ntrue\nEOF",
        f"{LAUNCHER} <<< 'true' <file",
        f"{LAUNCHER} <<< 'true' 1>&0",
        f"true | {LAUNCHER}",
        f"{LAUNCHER} -s arg <<< 'true'",
        f"PATH=. {LAUNCHER} <<< 'true'",
        f"f() {{ :; }}; {LAUNCHER} <<< 'true'",
        f"{LAUNCHER} <<< \"trap ':' EXIT; true\"",
    ],
)
def test_unproven_input_or_launcher(origin, command):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


def test_descriptor_rejection_survives(origin):
    result = classify(f"{LAUNCHER} <<< 'true' 0<&3", origin)
    assert result.cls == "destructive" and result.rejected
    assert OPAQUE in result.reasons
    assert any("duplicates a descriptor other than 0, 1 or 2" in r for r in result.reasons)


@pytest.mark.parametrize(
    ("feed", "features"),
    [
        ("<<\\EOF\ntrue\nEOF", ["here-doc delimiter is not a plain or fully quoted word"]),
        (
            "<<E'O'F\ntrue\nEOF",
            [
                "syntax error",
                "here-doc delimiter is not a plain or fully quoted word",
                "here-doc the parser did not place",
            ],
        ),
        ("<<-'EOF'\n\ttrue\nEOF", ["here-doc with <<-"]),
    ],
)
def test_unplaced_heredocs_keep_parse_decisions(origin, feed, features):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal")
    prefix = "unparseable proposal" if origin == "proposal" else "unparseable"
    assert OPAQUE in result.reasons
    for feature in features:
        assert f"{prefix}: {feature}" in result.reasons


@pytest.mark.parametrize(
    "script",
    [
        "read x; true",
        "env -i cat",
        "env true",
        "export -f x",
        "export PATH=/tmp; env -i true",
        "true; env -i true",
        "env -i true # x",
        "case x in x) env -i true;; esac",
        "export LC_ALL=en_US.UTF-8; true",
        "export LANG=en_US.UTF-8; true",
        "export LC_CTYPE=en_US.UTF-8; true",
        "export LC_MESSAGES=en_US.UTF-8; true",
        "LC_ALL=C true",
        "export BASH_XTRACEFD=0; true",
        "true $(read x)",
        'true "$x"',
        "for LC_ALL in C; do true; done",
        "f() { true; }; f",
        "true <file",
    ],
)
def test_unproven_stream_is_opaque(origin, script):
    result = classify(here_string(script), origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "script",
    ["false; :; true", "export PATH=/tmp; true", "env -i true", "env -i env -i true"],
)
def test_reviewed_nonreaders(origin, script):
    direct = classify(script, origin)
    result = classify(here_string(script), origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    ("script", "reason"),
    [("sudo -S true", "forbidden stdin option"), ("true >/dev/fd/3", "redirection rejected")],
)
def test_opaque_stream_keeps_independent_rejection(origin, script, reason):
    result = classify(here_string(script), origin)
    assert result.rejected and OPAQUE in result.reasons
    assert any(reason in r for r in result.reasons)


def test_nested_elevation_receives_only_inherited_feed(origin):
    inherited = classify(here_string("sudo true"), origin)
    redirected = classify(here_string("sudo true <file"), origin)
    assert (inherited.cls, inherited.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in inherited.reasons
    assert (redirected.cls, redirected.rejected) == ("privileged", False)
    assert "forbidden stdin feed" not in redirected.reasons
    assert OPAQUE in inherited.reasons and OPAQUE in redirected.reasons


@pytest.mark.parametrize(
    ("script", "reason"),
    [
        ("; ".join([":"] * 679), "work budget exceeded"),
        ("env -i " * 128 + "true", "command work budget exhausted"),
    ],
    ids=["walk-work", "command-work"],
)
def test_mixed_sources_share_one_allowance(origin, script, reason):
    operand = f"{LAUNCHER} -c {shlex.quote(script)}"
    stream = here_string(script)
    direct = classify("true", origin)
    assert classify(operand, origin) == direct
    assert classify(stream, origin) == direct
    for pair in (f"{operand}; {stream}", f"{stream}; {operand}"):
        assert classify(pair, origin) == gate.Result(
            "privileged", ("could not class", reason), True
        )


@pytest.mark.parametrize(
    ("field", "replacement", "script", "control"),
    [
        ("builtins", "[]", "true", "env -i true"),
        ("declarations", "[]", "export PATH=/tmp", "true"),
        ("lookup_commands", "[]", "env -i true", "true"),
        ("lookup_prefix", '["env", "--ignore-environment"]', "env -i true", "true"),
    ],
)
def test_selected_target_can_withdraw_stdin_allowance(
    tmp_path, monkeypatch, field, replacement, script, control
):
    # Exercise the same loader and classifier with one reviewed allowance withdrawn.
    target_id = "ubuntu-26.04"
    root = tmp_path / target_id
    shutil.copytree(targets.TARGETS_ROOT / target_id, root)
    policy = root / "commands.toml"
    policy.write_text(re.sub(rf"(?m)^{field} = .*", f"{field} = {replacement}", policy.read_text()))
    monkeypatch.setattr(targets, "TARGETS_ROOT", tmp_path)

    result = classify(here_string(script), "typed")
    assert result.cls == "destructive" and OPAQUE in result.reasons
    assert classify(here_string(control), "typed") == classify(control, "typed")
