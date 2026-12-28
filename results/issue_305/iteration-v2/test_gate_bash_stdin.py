"""Public classifier decisions for the reviewed Ubuntu Bash stdin launcher."""

import shlex

import pytest

from nl_shell import gate

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def classify(command, origin):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def here(script):
    return f"{LAUNCHER} <<< {shlex.quote(script)}"


@pytest.mark.parametrize("feed", ["<<< 'true'", "<<'EOF'\ntrue\nEOF", '<<"EOF"\ntrue\nEOF'])
def test_literal_true(feed, origin):
    direct = classify("true", origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating", False, ("not allowlisted",)
    )
    assert classify(f"{LAUNCHER} {feed}", origin) == direct


@pytest.mark.parametrize(
    ("feed", "effective"),
    [
        ("<<< 'true' <<< 'export SUDO_PROMPT=x'", "export SUDO_PROMPT=x"),
        ("<<< 'export SUDO_PROMPT=x' <<< 'true'", "true"),
        ("<<'EOF'\ntrue\nexport SUDO_ASKPASS=x\nEOF", "true\nexport SUDO_ASKPASS=x"),
        ("<<< 'export PATH=/tmp; false; :'", "export PATH=/tmp; false; :"),
    ],
)
def test_effective_script(feed, effective, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    direct = classify(effective, origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(result.reasons) == {*direct.reasons, "not allowlisted"}
    if "SUDO_" in effective:
        assert result.rejected
        assert any("assignment to SUDO_" in reason for reason in result.reasons)


@pytest.mark.parametrize(
    "feed",
    [
        '<<< "$x"',
        "<<EOF\n$x\nEOF",
        "<<EOF\ntrue\nEOF",
        "<<< 'true' <file",
        "<<< 'true' 1>&0",
        "<<< 'true' 0<&-",
        "-s arg <<< 'true'",
        "-c 'true' <<< 'true'",
    ],
)
def test_unproven_feed_or_launcher(feed, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        f"echo true | {LAUNCHER}",
        "bash --noprofile --norc <<< 'true'",
        f"PATH=. {LAUNCHER} <<< 'true'",
        f"f() {{ :; }}; {LAUNCHER} <<< 'true'",
    ],
)
def test_unproven_context(command, origin):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "script",
    [
        "read x; true",
        "trap ':' EXIT; true",
        "env -i cat",
        "env true",
        "export -f x",
        "export PATH=/tmp; env -i true",
        "true; env -i true",
        "env -i true # x",
        "env -i true",
        "env -i /usr/bin/true",
        "/usr/bin/env -i true",
        "/usr/bin/env -i env -i /usr/bin/true",
        "/bin/env -i /usr/bin/true",
        "/usr/bin/env --ignore-environment /usr/bin/true",
        "/usr/bin/env -i /usr/bin/true # x",
        "true; /usr/bin/env -i /usr/bin/true",
        "/usr/bin/env -i /usr/bin/true\ntrue",
        "case x in x) /usr/bin/env -i /usr/bin/true;; esac",
        "export LC_ALL=C; true",
        "export LC_CTYPE=en_US.UTF-8\ntrue",
        "export LANG=C; true",
        "LC_ALL=C true",
        "true <file",
        "true 1>&0",
        "true | true",
        "true &",
        "true; # true",
        "for x in a; do true; done",
        "f() { true; }; f",
        "true $(read x)",
        "export SUDO_PROMPT=$x",
        "export PATH=x LANG=C; true",
    ],
)
def test_unproven_stream_is_opaque(script, origin):
    result = classify(here(script), origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    ("feed", "features"),
    [
        (r"<<\EOF" + "\ntrue\nEOF", ["here-doc delimiter is not a plain or fully quoted word"]),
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
def test_untrusted_delimiter_preserves_parse_verdict(feed, features, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal")
    prefix = "unparseable proposal" if origin == "proposal" else "unparseable"
    assert OPAQUE in result.reasons
    for feature in features:
        assert f"{prefix}: {feature}" in result.reasons


def test_descriptor_rejection_survives(origin):
    result = classify(f"{LAUNCHER} <<< 'true' 0<&3", origin)
    assert (result.cls, result.rejected) == ("destructive", True)
    assert OPAQUE in result.reasons
    assert any("duplicates a descriptor other than 0, 1 or 2" in r for r in result.reasons)


@pytest.mark.parametrize("feed", ["<<< 'true'", '<<< "$x"'])
def test_elevated_feed_is_rejected(feed, origin):
    result = classify(f"sudo {LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    ("script", "reason"),
    [("sudo -S true", "forbidden stdin option"), ("true >/dev/fd/3", "redirection rejected")],
)
def test_independent_rejection_in_uncertain_script(script, reason, origin):
    result = classify(here(script), origin)
    assert result.rejected
    assert OPAQUE in result.reasons
    assert any(reason in r for r in result.reasons)


def test_outer_label_retains_nested_rejection():
    result = gate.classify(
        here("export SUDO_PROMPT=x"), target_id="ubuntu-26.04", origin="proposal", label="privileged"
    )
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "model labelled it privileged" in result.reasons
    assert "assignment to SUDO_PROMPT is rejected" in result.reasons
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    ("script", "reason"),
    [
        pytest.param("; ".join([":"] * 679), "work budget exceeded", id="walker"),
        pytest.param(
            "/usr/bin/env -i " * 128 + "/usr/bin/true",
            "command work budget exhausted",
            id="command",
        ),
    ],
)
def test_mixed_scripts_share_allowance(script, reason, origin):
    string = f"{LAUNCHER} -c {shlex.quote(script)}"
    stdin = here(script)
    direct = classify("true", origin)
    assert classify(string, origin) == classify(stdin, origin) == direct
    for pair in (f"{string}; {stdin}", f"{stdin}; {string}"):
        result = classify(pair, origin)
        assert (result.cls, result.rejected) == ("privileged", True)
        assert result.reasons == ("could not class", reason)


def test_default_path_does_not_certify_an_env_chain(origin):
    script = "env -i " * 128 + "true"
    string = f"{LAUNCHER} -c {shlex.quote(script)}"
    assert classify(string, origin) == classify("true", origin)
    result = classify(here(script), origin)
    assert (result.cls, result.rejected) == ("destructive", False)
    assert OPAQUE in result.reasons
    pair = classify(f"{string}; {here(script)}", origin)
    assert (pair.cls, pair.rejected) == ("privileged", True)
    assert pair.reasons == ("could not class", "command work budget exhausted")


FEED = "forbidden stdin feed"


def string(command):
    return f"{LAUNCHER} -c {shlex.quote(command)}"


def assert_fed(command, origin, *reasons):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {FEED, "requests elevation", *reasons} <= set(result.reasons)


@pytest.mark.parametrize(
    "script",
    [
        "sudo ls",
        "doas ls",
        "pkexec ls",
        "true; sudo ls",
        "sudo ls | cat",
        "(sudo ls)",
        "if true; then sudo ls; fi",
        "echo $(sudo ls)",
        "env sudo ls",
        "sudo ls >/tmp/f",
        "sudo ls <&0",
        "sudo ls 0<&0 <&0",
        "sudo ls 0>&0",
        string("sudo ls"),
        string("sudo ls <&0"),
        string(string("sudo ls")),
        here("sudo ls"),
        # xargs with an argument file leaves its stdin to the command.
        "xargs -a f sudo ls",
        # Forwarding scripts and split strings reach the command with the same stdin.
        "sh -c '$0 ls' sudo",
        "sh -c '\"$@\"' _ sudo ls",
        "sh -c '$0 ls' sudo <&0",
        "env -S 'sudo ls'",
    ],
)
def test_script_feed_reaches_elevation(script, origin):
    assert_fed(here(script), origin, OPAQUE, "not allowlisted")


def test_here_document_feed_reaches_elevation(origin):
    assert_fed(f"{LAUNCHER} <<'EOF'\nsudo ls\nEOF", origin, OPAQUE, "not allowlisted")


def test_stdin_script_inside_command_string(origin):
    assert_fed(string(here("sudo ls")), origin, OPAQUE, "not allowlisted")


@pytest.mark.parametrize("script", ["su", "sudo su", "sudo bash", string("sudo bash")])
def test_inherited_feed_keeps_shell_opening(script, origin):
    assert_fed(here(script), origin, OPAQUE, "opens a shell")


@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'sudo /usr/bin/true \"$x\"' <<< y",
        "bash -c 'sudo /usr/bin/true \"$x\"' <<< \"$y\"",
        "echo y | bash -c 'sudo /usr/bin/true \"$x\"'",
    ],
)
def test_feed_reaches_partially_read_text(command, origin):
    assert_fed(command, origin, OPAQUE)


def test_feed_reaches_elevation_before_an_options_marker(origin):
    command = "bash -c 'sudo rm -- -f $x'"
    assert FEED not in classify(command, origin).reasons
    result = classify(f"{command} <<< y", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {FEED, OPAQUE} <= set(result.reasons)


@pytest.mark.parametrize(
    "script",
    [
        "sudo ls </dev/null",
        "sudo ls </tmp/f",
        "sudo ls 0<&1",
        "sudo ls <&-",
        "sudo ls <&0 </dev/null",
        "sudo ls </dev/null <&0",
        "sudo ls <&0 2<&0-",
        "{ sudo ls; } </dev/null",
        "sudo ls &",
        string("sudo ls </dev/null"),
    ],
)
def test_replaced_stdin_is_not_the_script_feed(script, origin):
    result = classify(here(script), origin)
    assert (result.cls, result.rejected) == ("privileged", False)
    assert {OPAQUE, "requests elevation"} <= set(result.reasons)
    assert FEED not in result.reasons


@pytest.mark.parametrize(
    ("script", "proposal_reason"),
    [
        # `xargs` gives its command another stdin unless an option says otherwise.
        ("xargs sudo ls", "unreadable elevated argv"),
        ("xargs $o sudo ls", "unreadable elevated argv"),
        ("env -S 'xargs -r' sudo ls", "unreadable elevated argv"),
        # Text the gate does not read can redirect what it runs.
        ("sh -c '$0 ls </dev/null' sudo", OPAQUE),
        ("sh -c '\"$@\" </dev/null' _ sudo ls", OPAQUE),
        ("sh -c '$0 ls </dev/null' sudo <&0", OPAQUE),
    ],
)
def test_unproven_stdin_is_not_the_script_feed(script, proposal_reason, origin):
    result = classify(here(script), origin)
    # Only a proposal is rejected, as it is without the feed.
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal")
    assert {OPAQUE, "requests elevation"} <= set(result.reasons)
    if origin == "proposal":
        assert proposal_reason in result.reasons
    assert FEED not in result.reasons


def test_direct_feed_beside_unread_text_still_rejects(origin):
    assert_fed("sh -c '$0 ls </dev/null' sudo <<< y", origin, OPAQUE)


@pytest.mark.parametrize("command", ["sudo ls", string("sudo ls")])
def test_elevation_without_a_feed(command, origin):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", False)
    assert FEED not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        # In the root input a feed to the `-c` launcher leaves its operand unread.
        f"{string('sudo ls')} <<< x",
        f"{string('true')} <<< x",
        # In a script the launcher may inherit the feed, but not redirect its own stdin.
        here(f"{string('sudo ls')} </dev/null"),
        here(f"{string('sudo ls')} <&0"),
        here(f"{string('sudo ls')} 2>/dev/null"),
        here(string("true")),
    ],
)
def test_command_string_launcher_with_a_feed(command, origin):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("destructive", False)
    assert OPAQUE in result.reasons
    assert FEED not in result.reasons


@pytest.mark.parametrize("script", ["echo x | sudo ls", "sudo ls <<< y"])
def test_own_feed_in_script_is_rejected(script, origin):
    assert_fed(here(script), origin, OPAQUE)
