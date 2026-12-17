"""Public policy for immediate executable Bash text on the reviewed target."""

import shlex

import pytest

from nl_shell.gate import classify

TARGET = "ubuntu-26.04"
CLEAN = "/usr/bin/env -i /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"
FEED = "forbidden stdin feed"
MOVED = "the command moves where the gate cannot place it"


def bash(body):
    return f"{CLEAN} -c {shlex.quote(body)}"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def assess(command, origin, **kwargs):
    result = classify(command, target_id=TARGET, origin=origin, **kwargs)
    assert "could not class" not in result.reasons, result
    return result


def expect(command, origin, cls, rejected, reason, **kwargs):
    result = assess(command, origin, **kwargs)
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert any(reason in item for item in result.reasons), result
    return result


@pytest.mark.parametrize(
    "command",
    [bash("true"), CLEAN + " -s <<<'true'", CLEAN + " <<'PROGRAM'\ntrue\nPROGRAM"],
)
def test_literal_program(command, origin):
    assert OPAQUE not in expect(command, origin, "mutating", False, "not allowlisted").reasons


def test_higher_model_label():
    result = expect(
        bash("true"), "proposal", "destructive", False, "model labelled it", label="destructive"
    )
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    "body,cls,rejected,reason",
    [
        ("eval 'true'", "session-altering", False, "session builtin"),
        ("true >&3", "mutating", True, "duplicates a descriptor other than 0, 1 or 2"),
        ("eval 'true >&3'", "session-altering", True, "duplicates a descriptor other than 0, 1 or 2"),
        ("SUDO_PROMPT=x true", "mutating", True, "assignment to SUDO_PROMPT is rejected"),
        ("rm -r build", "destructive", False, "recursive removal"),
    ],
)
def test_inner_policy(body, cls, rejected, reason, origin):
    assert OPAQUE not in expect(bash(body), origin, cls, rejected, reason).reasons


def test_inner_word_policy(origin):
    # A quoted here-doc supplies program bytes; its inner simple command publishes
    # a single word mixing Latin a with Cyrillic er.
    command = CLEAN + " -s <<'PROGRAM'\ntrue aр\nPROGRAM"
    result = assess(command, origin)
    assert (result.cls, result.rejected) == ("mutating", origin == "proposal"), result
    assert OPAQUE not in result.reasons and "not allowlisted" in result.reasons
    assert any("script" in r for r in result.reasons) == (origin == "proposal"), result


@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'true'", "bash -c 'true &&'", "bash --noprofile --norc -c 'true'",
        "bash -s <<<true", "sh -c 'true'", "/usr/bin/env -i /bin/sh -c 'true'",
    ],
)
def test_unproven_startup_does_not_assess_body(command, origin):
    result = expect(command, origin, "destructive", False, OPAQUE)
    assert not any("unparseable" in r for r in result.reasons)


def test_inner_syntax_error(origin):
    proposal = origin == "proposal"
    reason = "unparseable proposal: missing token" if proposal else "unparseable: missing token"
    assert reason in expect(bash("true &&"), origin, "destructive", proposal, OPAQUE).reasons


@pytest.mark.parametrize(
    "command",
    [
        CLEAN + " -i -c 'true'",
        CLEAN + " --rcfile startup -c 'true'",
        CLEAN + ' -c "$body"',
        CLEAN + ' -s <<<"$body"',
        CLEAN + " -s <program",
        "true | " + CLEAN + " -s",
        "/usr/bin/env -i OTHER=value /usr/bin/bash -c true",
        "/usr/bin/env -i /usr/bin/bash -c true <input",
        bash("set -f; eval true"),
        "/usr/bin/env -i /usr/bin/bash --posix -c true",
        "/tmp/env -i /usr/bin/bash -c true",
        "/usr/bin/env -i /tmp/bash -c true",
        bash('eval "$text"'),
        bash("trap ':' EXIT"),
    ],
)
def test_unresolved_execution_keeps_opaque_floor(command, origin):
    expect(command, origin, "destructive", False, OPAQUE)


@pytest.mark.parametrize(
    "command",
    [bash("set -o posix; eval 'true'"), "/usr/bin/env -i BASH_ENV=start /usr/bin/bash -c true"],
)
def test_untrusted_reading_mode_retains_origin_policy(command, origin):
    result = expect(command, origin, "destructive", origin == "proposal", OPAQUE)
    assert any("unparseable" in r for r in result.reasons)


@pytest.mark.parametrize("command", ["sudo " + bash("true"), bash("true") + " name sudo", bash("su")])
def test_previously_rejected_elevated_proposal(command, origin):
    expect(command, origin, "privileged", origin == "proposal", "requests elevation")


def test_enclosing_elevation_applies_to_inner_argv(origin):
    reason = "undeclared elevated option" if origin == "proposal" else "requests elevation"
    expect("sudo " + bash("true --example"), origin, "privileged", origin == "proposal", reason)


def test_direct_privilege_control(origin):
    expect("sudo true", origin, "privileged", False, "requests elevation")


@pytest.mark.parametrize(
    "command",
    [
        "echo data | sudo true",
        'sudo true <<<"$input"',
        "sudo true 2<<EOF 0<&2\ndata\nEOF",
        "sudo true <<<data 1>&0 <file 0<&1",
        "echo data | " + bash("eval 'sudo true'"),
        bash("eval 'sudo true'") + " <<<data",
        CLEAN + " -s <<<" + shlex.quote("eval 'sudo true'"),
        CLEAN + " <<'PROGRAM'\neval 'sudo true'\nPROGRAM",
        bash("sudo true 2<<EOF 0<&2\ndata\nEOF"),
        bash("eval 'sudo true 1<&0 </dev/null 0<&1'") + " <<<data",
        bash("eval 'sudo true <input'") + " <<<data",
    ],
)
def test_feed_at_elevating_recipient(command, origin):
    expect(command, origin, "privileged", True, FEED)


def test_no_feed_through_eval(origin):
    result = expect(bash("eval 'sudo true'"), origin, "privileged", False, "requests elevation")
    assert FEED not in result.reasons and OPAQUE not in result.reasons


@pytest.mark.parametrize("replacement", ["</dev/null", "0<&-"])
@pytest.mark.parametrize("where", ["top", "eval", "recipient"])
def test_stdin_replaced(where, replacement, origin):
    if where == "top":
        command = f"sudo true <<<data {replacement}"
    elif where == "eval":
        command = bash(f"eval 'sudo true' {replacement}") + " <<<data"
    else:
        command = bash(f"eval 'sudo true {replacement}'") + " <<<data"
    result = expect(command, origin, "privileged", False, "requests elevation")
    assert FEED not in result.reasons and OPAQUE not in result.reasons


@pytest.mark.parametrize("body", ["true >out", "eval 'true >out'"])
@pytest.mark.parametrize("move", ['cd "$directory"', "cd /dev"])
def test_nested_relative_redirect_preserves_enclosing_cwd(body, move, origin):
    command = move + " && " + bash(body)
    result = assess(command, origin)
    cls = "session-altering" if body.startswith("eval") else "mutating"
    assert (result.cls, result.rejected) == (cls, True), result
    assert any(MOVED in reason for reason in result.reasons), result
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("body", ["true >out", "eval 'true >out'"])
def test_nested_relative_redirect_in_placed_cwd(body, origin):
    cls = "session-altering" if body.startswith("eval") else "mutating"
    result = expect("cd /tmp && " + bash(body), origin, cls, False, "output redirection")
    assert OPAQUE not in result.reasons


def expect_exhaustion(command, origin):
    result = classify(command, target_id=TARGET, origin=origin)
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert result.reasons == ("could not class", "work budget exceeded")


def test_sibling_walks_fit(origin):
    small = bash(":;" * 670)
    result = expect(small + "; " + small, origin, "mutating", False, "not allowlisted")
    assert OPAQUE not in result.reasons


def test_sibling_walks_share_outer_budget(origin):
    large = bash(":;" * 682)
    expect_exhaustion(large + "; " + large, origin)
    assert OPAQUE not in expect(large, origin, "mutating", False, "not allowlisted").reasons


@pytest.mark.parametrize("count,exhausted", [(1359, False), (1360, True)])
def test_eval_walk_charges_every_level(count, exhausted, origin):
    # Alternate quotes so the outer Bash sees the exact literal eval program.
    command = CLEAN + ' -c "eval \'' + ":;" * count + '\'"'
    if exhausted:
        expect_exhaustion(command, origin)
    else:
        result = expect(command, origin, "session-altering", False, "session builtin")
        assert OPAQUE not in result.reasons
