"""Public verdicts for immediate Bash text on the Ubuntu target. Inputs are never run."""

import pytest

from nl_shell.gate import classify

OPAQUE = "runs code the gate cannot read"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def assess(command, origin, **kwargs):
    return classify(command, target_id="ubuntu-26.04", origin=origin, **kwargs)


def check(result, cls, rejected, *reasons):
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert "could not class" not in result.reasons
    for reason in reasons:
        assert any(reason in r for r in result.reasons), result


@pytest.mark.parametrize(
    "command",
    [
        pytest.param("bash -c 'true'", id="command-text"),
        pytest.param("bash <<<'true'", id="here-string"),
        pytest.param("bash <<'END'\ntrue\nEND", id="quoted-heredoc"),
        pytest.param("env /bin/bash -s -- arg <<<'true'", id="wrapped-stdin"),
        pytest.param("bash -s -- +arg <<<'true'", id="stdin-end-options"),
        pytest.param("bash -c 'bash -c true'", id="nested-text"),
        pytest.param("bash -xc 'true'", id="cluster"),
        pytest.param("bash -c 'true' <<<'true &&'", id="data-stdin"),
    ],
)
def test_literal_bash(command, origin):
    direct = assess("true", origin)
    check(direct, "mutating", False, "not allowlisted")
    wrapped = assess(command, origin)
    check(wrapped, direct.cls, direct.rejected, *direct.reasons)
    assert OPAQUE not in wrapped.reasons


def test_eval_joins_literal_words(origin):
    result = assess("eval 'export' 'PATH=/bin'", origin)
    check(result, "session-altering", False, "session builtin", "assignment to PATH")
    assert OPAQUE not in result.reasons


def test_eval_floor(origin):
    result = assess("eval 'true'", origin)
    check(result, "session-altering", False, "session builtin", "not allowlisted")
    assert OPAQUE not in result.reasons


def test_eval_reaches_su(origin):
    direct = assess("su user", origin)
    check(direct, "privileged", origin == "proposal", "requests elevation")
    check(assess("eval 'su user'", origin), direct.cls, direct.rejected, *direct.reasons)


def test_nested_syntax_uses_original_origin(origin):
    direct = assess("true &&", origin)
    reason = "unparseable proposal:" if origin == "proposal" else "unparseable:"
    check(direct, "mutating", origin == "proposal", reason)
    wrapped = assess("bash -c 'true &&'", origin)
    check(wrapped, direct.cls, direct.rejected, reason)
    assert OPAQUE not in wrapped.reasons


def test_nested_rejection(origin):
    result = assess("bash -c 'echo >&3'", origin)
    check(result, "mutating", True, "redirection rejected")
    assert OPAQUE not in result.reasons


def test_enclosing_effect(origin):
    result = assess("sudo bash -c 'true'", origin)
    check(result, "privileged", False, "requests elevation", "not allowlisted")
    assert OPAQUE not in result.reasons


def test_enclosing_rejection(origin):
    result = assess("sudo -S bash -c 'true'", origin)
    check(result, "privileged", True, "forbidden stdin option", "not allowlisted")
    assert OPAQUE not in result.reasons


def test_nested_opaque_code_inherits_elevation(origin):
    result = assess("sudo bash -c 'sh script'", origin)
    check(result, "privileged", origin == "proposal", OPAQUE, "requests elevation")


def test_model_label(origin):
    result = assess("bash -c 'true'", origin, label="destructive")
    check(result, "destructive", False, "model labelled it destructive", "not allowlisted")
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        "sudo bash <<<'true'",
        "echo true | sudo bash",
        "env sudo bash <<'END'\ntrue\nEND",
        "bash <<'END'\nsudo tee output\nexample\nEND",
        "bash -s <<<'sudo bash'",
        "bash -c 'sudo tee output' <<<'data'",
    ],
)
def test_forbidden_feed(command, origin):
    check(assess(command, origin), "privileged", True, "forbidden stdin feed")


def test_inner_file_redirect_replaces_inherited_feed(origin):
    result = assess("bash -c 'sudo true <input' <<<'data'", origin)
    check(result, "privileged", False, "requests elevation")
    assert "forbidden stdin feed" not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        'bash -c "$program"',
        'eval "true $option"',
        "echo true | bash",
        "bash <program",
        "bash <<END\n$program\nEND",
        "sh -c 'true'",
        "python3 -c 'True'",
        "bash script <<<'true'",
        "bash -k -c 'ls GIT_PAGER=cat'",
        "bash -a -c 'name=value'",
        "bash -O extglob -c 'true'",
        "bash -c +x 'true'",
        "env --argv0=sh bash -c 'true'",
        'env -u $names bash -c true',
        "exec -a sh bash -c 'true'",
        "bash -c 'bash' <<<'true'",
    ],
)
def test_unresolved_text_uses_decision_b(command, origin):
    check(assess(command, origin), "destructive", False, OPAQUE)


@pytest.mark.parametrize(
    "command,fed",
    [
        ("""bash -c 'eval "$@"' _ sudo rm -rf sample""", False),
        ("""bash -c 'eval "$0 true"' sudo""", False),
        ("""bash -s _ sudo id <<<'eval "$@"'""", True),
        ("""bash -s sudo id <<<'eval "$@"'""", True),
    ],
)
def test_positional_words_keep_elevation(command, fed, origin):
    result = assess(command, origin)
    check(result, "privileged", fed or origin == "proposal", OPAQUE, "requests elevation")
    if fed:
        assert "forbidden stdin feed" in result.reasons
    if "rm -rf" in command:
        assert "recursive removal" in result.reasons


@pytest.mark.parametrize("statements", [670, 682], ids=["within-budget", "over-budget"])
def test_outer_and_sibling_walks_share_work(statements, origin):
    wrapper = "bash -c '" + ":;" * statements + "'"
    result = assess(f"{wrapper}; {wrapper}", origin)
    if statements == 670:
        check(result, "mutating", False, "not allowlisted")
        assert OPAQUE not in result.reasons
    else:
        assert (result.cls, result.rejected) == ("privileged", True), result
        assert result.reasons == ("could not class", "work budget exceeded")
        fresh = assess(wrapper, origin)
        check(fresh, "mutating", False, "not allowlisted")
        assert OPAQUE not in fresh.reasons
