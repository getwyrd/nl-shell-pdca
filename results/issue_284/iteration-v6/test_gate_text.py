"""Issue #284. Exercise executable text through the selected target's public gate."""

import shlex

import pytest

from nl_shell import gate

CLEAN = "/usr/bin/env -i /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"
FEED = "forbidden stdin feed"
FD_REJECTION = "redirection rejected (duplicates a descriptor other than 0, 1 or 2): >&3"


def bash(body):
    return f"{CLEAN} -c {shlex.quote(body)}"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def check(command, origin, cls, rejected, reason, *, label=None):
    result = gate.classify(command, target_id="ubuntu-26.04", origin=origin, label=label)
    assert "could not class" not in result.reasons, result
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert reason in result.reasons, result
    return result.reasons


@pytest.mark.parametrize(
    "command",
    [
        f"{CLEAN} -c 'true'",
        "/usr/bin/env --ignore-environment /usr/bin/bash -c true",
        f"{CLEAN} -s <<< 'true'",
        f"{CLEAN} <<'END'\ntrue\nEND",
    ],
)
def test_literal_bash(command, origin):
    assert OPAQUE not in check(command, origin, "mutating", False, "not allowlisted")


def test_proposal_label():
    reasons = check(
        bash("true"), "proposal", "destructive", False, "model labelled it destructive",
        label="destructive",
    )
    assert OPAQUE not in reasons


@pytest.mark.parametrize("body", ["eval 'true'", ":; eval 'true'", "eval 'true' 'arg'"])
def test_literal_eval(body, origin):
    assert OPAQUE not in check(bash(body), origin, "session-altering", False, "session builtin")


def test_inner_redirect(origin):
    check(bash("true >&3"), origin, "mutating", True, FD_REJECTION)


def test_inner_assignment(origin):
    reason = "assignment to SUDO_ASKPASS is rejected"
    check(bash("SUDO_ASKPASS=x true"), origin, "mutating", True, reason)


def test_inner_word_policy(origin):
    # A quoted here-document delivers these characters to the child unchanged.
    command = f"{CLEAN} <<'END'\ntrue a\u0430\nEND"  # Latin a and Cyrillic small a
    reasons = check(command, origin, "mutating", origin == "proposal", "not allowlisted")
    assert ("proposal holds a mixed-script literal word component" in reasons) == (origin == "proposal")


@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'true'",
        "bash -c 'true &&'",
        "bash --noprofile --norc -c true",
        "bash -s <<< true",
        "sh -c 'true'",
        f'{CLEAN} -c "$body"',
        f"{CLEAN} -s < script",
        f'{CLEAN} -s <<< "$body"',
        f"true | {CLEAN} -s",
        f"{CLEAN} -o posix -c 'true'",
        f"{CLEAN} -i -c 'true'",
        f"{CLEAN} --rcfile settings -c true",
        "/usr/bin/env -i LANG=C /usr/bin/bash -c true",
        "/usr/bin/env -i --argv0=-bash /usr/bin/bash -c true",
        "/usr/bin/env --split-string '-i' /usr/bin/bash -c true",
        "/other/env -i /usr/bin/bash -c true",
        "/usr/bin/env -i /other/bash -c true",
        bash("trap ':' EXIT"),
        bash('eval "$text"'),
        bash("bash") + " < script",
    ],
)
def test_opaque(command, origin):
    reasons = check(command, origin, "destructive", False, OPAQUE)
    assert not any("unparseable" in r for r in reasons)


def test_reintroduced_startup_file(origin):
    command = "/usr/bin/env -i BASH_ENV=settings /usr/bin/bash -c 'true &&'"
    reasons = check(command, origin, "destructive", origin == "proposal", OPAQUE)
    assert any("a variable bash runs as code" in r for r in reasons)
    assert not any("missing token" in r for r in reasons)


def test_eval_after_option_change(origin):
    command = bash("set -o posix; eval 'true'")
    reasons = check(command, origin, "destructive", origin == "proposal", OPAQUE)
    assert any("unparseable" in r for r in reasons)


def test_untrusted_inner_text(origin):
    prefix = "unparseable proposal" if origin == "proposal" else "unparseable"
    reasons = check(
        bash("true &&"), origin, "destructive", origin == "proposal", f"{prefix}: missing token"
    )
    assert OPAQUE in reasons


@pytest.mark.parametrize("command", ["sudo " + bash("true"), bash("true") + " sudo", bash("su")])
def test_existing_elevation_rejections(command, origin):
    check(command, origin, "privileged", origin == "proposal", "requests elevation")


def test_elevated_inner_redirect(origin):
    check("sudo " + bash("true >&3"), origin, "privileged", True, FD_REJECTION)


def test_ordinary_privilege(origin):
    check("sudo true", origin, "privileged", False, "requests elevation")


@pytest.mark.parametrize(
    "command",
    [
        "true | " + bash("eval 'sudo true'"),
        bash("eval 'sudo true'") + " <<< data",
        f"{CLEAN} -s <<'END'\neval 'sudo true'\ndata\nEND",
        bash("eval 'sudo true < input'") + " <<< data",
        "true | sudo true",
    ],
)
def test_feed_at_elevation(command, origin):
    check(command, origin, "privileged", True, FEED)


@pytest.mark.parametrize(
    "command",
    [
        bash("eval 'sudo true'"),
        bash("eval 'sudo true </dev/null'") + " <<< data",
    ],
)
def test_no_feed_at_elevation(command, origin):
    assert FEED not in check(command, origin, "privileged", False, "requests elevation")


def test_work_across_siblings_fits(origin):
    child = bash(":;" * 670)
    assert OPAQUE not in check(f"{child}; {child}", origin, "mutating", False, "not allowlisted")


def exhausted(command, origin):
    result = gate.classify(command, target_id="ubuntu-26.04", origin=origin)
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert result.reasons == ("could not class", "work budget exceeded")


def test_work_across_siblings_exhausted(origin):
    child = bash(":;" * 682)
    exhausted(f"{child}; {child}", origin)
    assert OPAQUE not in check(child, origin, "mutating", False, "not allowlisted")


def test_work_across_eval_fits(origin):
    command = bash('eval "' + ":;" * 1359 + '"')
    assert OPAQUE not in check(command, origin, "session-altering", False, "session builtin")


def test_work_across_eval_exhausted(origin):
    exhausted(bash('eval "' + ":;" * 1360 + '"'), origin)
