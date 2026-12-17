"""Literal Bash script feeds through the public Ubuntu 26.04 classifier."""

import shlex

import pytest

from nl_shell import gate

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"


def classify(command, origin):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def here_string(script):
    return f"{LAUNCHER} <<< {shlex.quote(script)}"


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("feed", ["<<< 'true'", "<<'EOF'\ntrue\nEOF", '<<"EOF"\ntrue\nEOF'])
def test_literal_true_matches_direct_policy(origin, feed):
    direct = classify("true", origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    assert classify(f"{LAUNCHER} {feed}", origin) == direct


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "feed",
    [
        "<<< 'true' <<< 'export SUDO_PROMPT=x'",
        "<<< 'true' <<'EOF'\nexport SUDO_PROMPT=x\nEOF",
    ],
)
def test_last_redirect_supplies_script(origin, feed):
    direct = classify("export SUDO_PROMPT=x", origin)
    assert direct.rejected
    assert "assignment to SUDO_PROMPT is rejected" in direct.reasons
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_replaced_feed_is_not_assessed(origin):
    command = f"{LAUNCHER} <<< 'export SUDO_PROMPT=x' <<< 'true' 2>&1"
    assert classify(command, origin) == classify("true", origin)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "script", [":; false || true", "export x='a b'; true", "export PATH=/tmp; true"]
)
def test_stream_preserving_script_matches_direct_policy(origin, script):
    direct = classify(script, origin)
    assert direct.cls in {"mutating", "session-altering"}
    assert OPAQUE not in direct.reasons
    assert classify(here_string(script), origin) == direct


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_elevated_literal_feed_is_forbidden(origin):
    result = classify(f"sudo {LAUNCHER} <<< 'true'", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons


def test_elevated_unreadable_feed_rejects_proposal():
    result = classify(f'sudo {LAUNCHER} <<< "$x"', "proposal")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "command",
    [
        f'{LAUNCHER} <<< "$x"',
        f"{LAUNCHER} <<EOF\n$x\nEOF",
        f"{LAUNCHER} <<EOF\ntrue\nEOF",
        f"{LAUNCHER} <<< 'true' <file",
        f"{LAUNCHER} <<< 'true' 1>&0",
        f"{LAUNCHER} 1<<< 'true'",
        f"printf true | {LAUNCHER}",
        f"{{ {LAUNCHER}; }} <<< 'true'",
        f"{LAUNCHER} -s arg <<< 'true'",
        f"{LAUNCHER} -c 'true' <<< 'true'",
        f"X=1 {LAUNCHER} <<< 'true'",
        f"/usr/bin/env -i /usr/bin/bash --noprofile --norc <<< 'true'",
        f"f() {{ {LAUNCHER} <<< 'true'; }}",
    ],
)
def test_unproven_launcher_feed_is_opaque(origin, command):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_descriptor_rejection_survives(origin):
    result = classify(f"{LAUNCHER} <<< 'true' 0<&3", origin)
    assert (result.cls, result.rejected) == ("destructive", True)
    assert OPAQUE in result.reasons
    assert any("duplicates a descriptor other than 0, 1 or 2" in r for r in result.reasons)


@pytest.mark.parametrize("origin", ["typed", "proposal"])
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
def test_pinned_walker_retains_unsupported_delimiter_handling(origin, feed, features):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal")
    prefix = "unparseable proposal: " if origin == "proposal" else "unparseable: "
    assert {prefix + feature for feature in features} <= set(result.reasons)
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    "script",
    [
        "read x; true",
        "trap ':' EXIT; true",
        "env -i cat",
        "env true",
        "true; env -i true",
        "export PATH=/tmp; env -i true",
        "env -i true # x",
        "case x in x) env -i true;; esac",
        "export -f x",
        "export x+=y",
        "export x=$y",
        'true "$x"',
        "LC_ALL=C true",
        "select x in y; do true; done",
        "true </dev/null",
        "case <(:) in *) true;; esac",
        "f() { true; }; true",
        "true &&",
        "true; if true; then true;",
    ],
)
def test_unproven_stream_is_opaque(origin, script):
    result = classify(here_string(script), origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("name", ["LANG", "LANGUAGE", "LC_ALL", "LC_CTYPE", "LC_MESSAGES"])
def test_locale_export_keeps_unreadable_floor(origin, name):
    script = f"export {name}=C.UTF-8\ntrue"
    for command in (here_string(script), f"{LAUNCHER} <<'EOF'\n{script}\nEOF"):
        result = classify(command, origin)
        assert (result.cls, result.rejected) == ("destructive", False)
        assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("script", "reason"),
    [
        ("sudo -S true", "forbidden stdin option"),
        ("true >/dev/fd/3", "redirection rejected"),
    ],
)
def test_unproven_stream_retains_independent_policy(origin, script, reason):
    direct = classify(script, origin)
    result = classify(here_string(script), origin)
    assert direct.rejected and result.rejected
    assert any(reason in r for r in direct.reasons)
    assert set(direct.reasons) <= set(result.reasons)
    assert OPAQUE in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("script", "reason"),
    [
        ("; ".join([":"] * 679), "work budget exceeded"),
        ("env -i " * 128 + "true", "command work budget exhausted"),
    ],
)
def test_stdin_and_c_share_allowances(origin, script, reason):
    operands = [f"{LAUNCHER} -c {shlex.quote(script)}", here_string(script)]
    direct = classify(script, origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating",
        False,
        ("not allowlisted",),
    )
    for operand in operands:
        assert classify(operand, origin) == direct
    result = classify("; ".join(operands), origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons == ("could not class", reason)
