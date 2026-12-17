import pytest

from nl_shell import gate

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"

pytestmark = pytest.mark.parametrize("origin", ["typed", "proposal"])


def classify(command, origin, **kwargs):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin, **kwargs)


@pytest.mark.parametrize(
    "feed",
    ["<<< 'true'", "<<'EOF'\ntrue\nEOF", '<<"EOF"\ntrue\nEOF'],
    ids=["here-string", "single-quoted-here-doc", "double-quoted-here-doc"],
)
def test_literal_stdin(origin, feed):
    direct = classify("true", origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    assert classify(f"{LAUNCHER} {feed}", origin) == direct


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("export SUDO_PROMPT=x", "assignment to SUDO_PROMPT is rejected"),
        ("export SUDO_ASKPASS=x", "assignment to SUDO_ASKPASS is rejected"),
        (":; true; false", "not allowlisted"),
        ("env -i true", "not allowlisted"),
    ],
)
def test_established_script_matches_direct_policy(origin, text, reason):
    direct = classify(text, origin)
    result = classify(f"{LAUNCHER} <<< '{text}'", origin)
    assert reason in direct.reasons
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(result.reasons)
    assert result == classify(f"{LAUNCHER} -c '{text}'", origin)


def test_last_here_string_supplies_script(origin):
    export = "export SUDO_PROMPT=x"
    direct = classify(export, origin)
    result = classify(f"{LAUNCHER} <<< 'true' <<< '{export}'", origin)
    assert direct.rejected
    assert "assignment to SUDO_PROMPT is rejected" in direct.reasons
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE not in result.reasons
    assert classify(f"{LAUNCHER} <<< '{export}' <<< 'true'", origin) == classify("true", origin)


def test_protected_assignment_in_quoted_here_doc(origin):
    text = "true\n  export SUDO_PROMPT=x"
    direct = classify(text, origin)
    assert direct.rejected
    assert classify(f'{LAUNCHER} <<"EOF"\n{text}\nEOF', origin) == direct


def test_outer_label_keeps_nested_rejection(origin):
    result = classify(f"{LAUNCHER} <<< 'export SUDO_PROMPT=x'", origin, label="privileged")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "model labelled it privileged" in result.reasons
    assert "assignment to SUDO_PROMPT is rejected" in result.reasons
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("feed", ["<<< 'true'", '<<< "$x"'])
def test_outer_sudo_retains_feed_rejection(origin, feed):
    result = classify(f"sudo {LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons
    assert OPAQUE in result.reasons


def test_uncertain_stream_keeps_nested_rejection(origin):
    direct = classify("sudo -S true", origin)
    result = classify(f"{LAUNCHER} <<< 'sudo -S true'", origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected) == ("privileged", True)
    assert "forbidden stdin option" in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        f'{LAUNCHER} <<< "$x"',
        f"{LAUNCHER} <<EOF\n$x\nEOF",
        f"{LAUNCHER} <<EOF\ntrue\nEOF",
        f"{LAUNCHER} <<< 'true' <file",
        f"printf true | {LAUNCHER}",
        f"{LAUNCHER} -s arg <<< 'true'",
        f"{LAUNCHER} <<< 'read x; true'",
        f"{LAUNCHER} <<< 'true' 1>&0",
        f"{LAUNCHER} <<< 'true' 1>/dev/stdin",
        f'{LAUNCHER} <<< "trap \':\' EXIT; true"',
        f"{LAUNCHER} <<< 'export -f x'",
        f"{LAUNCHER} <<< 'export x[0]=y'",
        f"{LAUNCHER} <<< 'env -i cat'",
        f"{LAUNCHER} <<< 'env true'",
        f"{LAUNCHER} <<< 'export PATH=/tmp; env -i true'",
        f"{LAUNCHER} <<< 'true; env -i true'",
        f"{LAUNCHER} <<< 'env -i true # x'",
        f"{LAUNCHER} <<< 'case x in x) env -i true;; esac'",
    ],
)
def test_unproven_stream_is_opaque(origin, command):
    result = classify(command, origin)
    assert result.cls == "destructive"
    assert OPAQUE in result.reasons
    assert "could not class" not in result.reasons


def test_descriptor_rejection_survives_unknown_stdin(origin):
    result = classify(f"{LAUNCHER} <<< 'true' 0<&3", origin)
    assert (result.cls, result.rejected) == ("destructive", True)
    assert OPAQUE in result.reasons
    assert any("duplicates a descriptor other than 0, 1 or 2" in r for r in result.reasons)


@pytest.mark.parametrize(
    ("feed", "features"),
    [
        (r"<<\EOF" + "\ntrue\nEOF", ("here-doc delimiter is not a plain or fully quoted word",)),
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
def test_unsupported_here_doc_keeps_walker_verdict(origin, feed, features):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal")
    prefix = "unparseable proposal" if origin == "proposal" else "unparseable"
    assert all(f"{prefix}: {feature}" in result.reasons for feature in features)
    assert OPAQUE in result.reasons
    assert "could not class" not in result.reasons


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("; ".join([":"] * 679), "work budget exceeded"),
        ("env -i " * 128 + "true", "command work budget exhausted"),
    ],
    ids=["walker-work", "command-work"],
)
def test_allowance_is_shared_by_command_string_and_stdin(origin, text, reason):
    from_arg = f"{LAUNCHER} -c '{text}'"
    from_stdin = f"{LAUNCHER} <<< '{text}'"
    direct = classify(text, origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    assert classify(from_arg, origin) == direct
    assert classify(from_stdin, origin) == direct
    for pair in (f"{from_arg}; {from_stdin}", f"{from_stdin}; {from_arg}"):
        result = classify(pair, origin)
        assert (result.cls, result.rejected) == ("privileged", True)
        assert result.reasons == ("could not class", reason)
