"""Literal stdin scripts under the reviewed Ubuntu 26.04 Bash launcher."""

import shlex

import pytest

from nl_shell import gate

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"


def classify(command, origin):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def here_string(text):
    return f"{LAUNCHER} <<< {shlex.quote(text)}"


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "feed",
    ["<<< 'true'", "<<'EOF'\ntrue\nEOF", '<<"EOF"\ntrue\nEOF'],
    ids=["here-string", "single-quoted-here-doc", "double-quoted-here-doc"],
)
def test_literal_true(feed, origin):
    direct = classify("true", origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert result == direct, result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_overwritten_input_is_not_assessed_as_script(origin):
    command = f"{LAUNCHER} <<< 'export SUDO_PROMPT=x' 0<<< 'true'"
    assert classify(command, origin) == classify("true", origin)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "feed",
    [
        "<<< 'true' <<< 'export SUDO_PROMPT=x'",
        "<<'EOF'\nexport SUDO_PROMPT=x\nEOF",
        '<<"EOF"\nexport SUDO_PROMPT=x\nEOF',
    ],
)
def test_literal_script_keeps_protected_assignment(feed, origin):
    direct = classify("export SUDO_PROMPT=x", origin)
    assert direct.rejected
    assert "assignment to SUDO_PROMPT is rejected" in direct.reasons
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "text",
    [
        ":; true",
        "true &&",
        "export PATH=x",
    ],
)
def test_literal_script_keeps_policy(text, origin):
    direct = classify(text, origin)
    result = classify(here_string(text), origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected), result
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_elevated_literal_feed_is_forbidden(origin):
    result = classify(f"sudo {LAUNCHER} <<< 'true'", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons


def test_elevated_expanding_feed_is_forbidden_and_opaque():
    result = classify(f'sudo {LAUNCHER} <<< "$x"', "proposal")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_opaque_inner_command_keeps_elevation_and_rejection(origin):
    result = classify(here_string("sudo -S true"), origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin option" in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "command",
    [
        f'{LAUNCHER} <<< "$x"',
        f"{LAUNCHER} <<EOF\n$x\nEOF",
        f"{LAUNCHER} <<EOF\ntrue\nEOF",
        f"{LAUNCHER} <<< 'true' <file",
        f"{LAUNCHER} <<< 'true' 0<&3",
        f"printf true | {LAUNCHER}",
        f"{LAUNCHER} -s arg <<< 'true'",
        f"{LAUNCHER} <<< 'read x; true'",
        f"{LAUNCHER} <<< 'true' 1>&0",
        f'{LAUNCHER} <<< "trap \':\' EXIT; true"',
        f"exec <file; {LAUNCHER} <<< 'true'",
    ],
)
def test_unproven_stream_is_opaque(command, origin):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons
    assert "could not class" not in result.reasons
    if command.endswith("0<&3"):
        assert result.rejected
        assert any("duplicates a descriptor other than 0, 1 or 2" in r for r in result.reasons)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("feed", "feature"),
    [
        ("<<\\EOF\ntrue\nEOF", "here-doc delimiter is not a plain or fully quoted word"),
        ("<<E'O'F\ntrue\nEOF", "here-doc delimiter is not a plain or fully quoted word"),
        ("<<-'EOF'\n\ttrue\nEOF", "here-doc with <<-"),
    ],
    ids=["backslash-quoted", "partly-quoted", "tab-stripping"],
)
def test_unsupported_heredoc_preserves_parse_verdict(feed, feature, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    reason = "unparseable proposal: " if origin == "proposal" else "unparseable: "
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal")
    assert reason + feature in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("; ".join([":"] * 679), "work budget exceeded"),
        ("env -i " * 128 + "true", "command work budget exhausted"),
    ],
    ids=["walker-work", "command-work"],
)
def test_shared_allowances_across_script_sources(text, reason, origin):
    option = f"{LAUNCHER} -c {shlex.quote(text)}"
    stream = here_string(text)
    direct = classify(text, origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    assert classify(option, origin) == direct
    assert classify(stream, origin) == direct
    for command in (f"{option}; {stream}", f"{stream}; {option}"):
        result = classify(command, origin)
        assert (result.cls, result.rejected) == ("privileged", True)
        assert result.reasons == ("could not class", reason)
