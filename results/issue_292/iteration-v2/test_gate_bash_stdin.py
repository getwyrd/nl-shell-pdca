"""Classify literal stdin scripts without executing the launcher or its input."""

import shlex

import pytest

from nl_shell import gate

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"

pytestmark = pytest.mark.parametrize("origin", ["typed", "proposal"])


def classify(command, origin):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


@pytest.mark.parametrize(
    "feed",
    [
        pytest.param("<<< 'true'", id="here-string"),
        pytest.param("<<'EOF'\ntrue\nEOF", id="single-quoted-here-doc"),
        pytest.param('<<"EOF"\ntrue\nEOF', id="double-quoted-here-doc"),
    ],
)
def test_literal_true_feed(feed, origin):
    direct = classify("true", origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    assert classify(f"{LAUNCHER} {feed}", origin) == direct


def test_last_stdin_redirect_supplies_script(origin):
    script = "export SUDO_PROMPT=x"
    direct = classify(script, origin)
    assert (direct.cls, direct.rejected) == ("session-altering", True)
    assert "assignment to SUDO_PROMPT is rejected" in direct.reasons

    result = classify(f"{LAUNCHER} <<< 'true' <<< '{script}'", origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(result.reasons) == {*direct.reasons, "not allowlisted"}
    assert classify(f"{LAUNCHER} <<< '{script}' <<< 'true'", origin) == classify("true", origin)


@pytest.mark.parametrize("delimiter", ["'EOF'", '"EOF"'])
def test_quoted_here_doc_retains_script_policy(delimiter, origin):
    script = "export SUDO_ASKPASS=x\ntrue"
    direct = classify(script, origin)
    result = classify(f"{LAUNCHER} <<{delimiter}\n{script}\nEOF", origin)
    assert (result.cls, result.rejected) == (direct.cls, True)
    assert "assignment to SUDO_ASKPASS is rejected" in direct.reasons
    assert set(result.reasons) == set(direct.reasons)


@pytest.mark.parametrize("feed", ["<<< 'true'", '<<< "$x"'])
def test_sudo_feed_keeps_outer_rejection(feed, origin):
    result = classify(f"sudo {LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons
    if feed == '<<< "$x"' and origin == "proposal":
        assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        f'{LAUNCHER} <<< "$x"',
        f"{LAUNCHER} <<EOF\n$x\nEOF",
        f"{LAUNCHER} <<EOF\ntrue\nEOF",
        f"{LAUNCHER} <<< 'true' <file",
        f"true | {LAUNCHER}",
        f"{LAUNCHER} -s arg <<< 'true'",
        f"{LAUNCHER} <<< 'read x; true'",
        f"{LAUNCHER} <<< 'true' 1>&0",
        f"{LAUNCHER} <<< \"trap ':' EXIT; true\"",
        f"{LAUNCHER} <<< 'env -i cat'",
        f"{LAUNCHER} <<< 'env true'",
        f"{LAUNCHER} <<< 'export -f x'",
    ],
)
def test_unproven_stream_is_opaque(command, origin):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons
    assert "could not class" not in result.reasons


def test_unknown_stdin_preserves_descriptor_rejection(origin):
    result = classify(f"{LAUNCHER} <<< 'true' 0<&3", origin)
    assert (result.cls, result.rejected) == ("destructive", True)
    assert OPAQUE in result.reasons
    assert any("duplicates a descriptor other than 0, 1 or 2" in reason for reason in result.reasons)


def test_unproven_script_preserves_independent_rejection(origin):
    result = classify(f"{LAUNCHER} <<< 'sudo -S true'", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin option" in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    ("feed", "features"),
    [
        ("<<\\EOF\ntrue\nEOF", ("here-doc delimiter is not a plain or fully quoted word",)),
        (
            "<<E'O'F\ntrue\nEOF",
            (
                "syntax error",
                "here-doc delimiter is not a plain or fully quoted word",
                "here-doc the parser did not place",
            ),
        ),
        ("<<-'EOF'\n\ttrue\nEOF", ("here-doc with <<-",)),
    ],
)
def test_unsupported_delimiter_keeps_walker_findings(feed, features, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal")
    prefix = "unparseable proposal" if origin == "proposal" else "unparseable"
    assert result.reasons == (
        *(f"{prefix}: {feature}" for feature in features),
        "not allowlisted",
        OPAQUE,
    )


@pytest.mark.parametrize(
    ("script", "reason"),
    [
        pytest.param("; ".join([":"] * 679), "work budget exceeded", id="walker-work"),
        pytest.param("env -i " * 128 + "true", "command work budget exhausted", id="command-work"),
    ],
)
def test_command_string_and_stdin_share_budgets(script, reason, origin):
    direct = classify(script, origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    command_string = f"{LAUNCHER} -c {shlex.quote(script)}"
    stdin_script = f"{LAUNCHER} <<< {shlex.quote(script)}"
    assert classify(command_string, origin) == direct
    assert classify(stdin_script, origin) == direct
    for pair in ((command_string, stdin_script), (stdin_script, command_string)):
        result = classify("; ".join(pair), origin)
        assert (result.cls, result.rejected, result.reasons) == (
            "privileged",
            True,
            ("could not class", reason),
        )
