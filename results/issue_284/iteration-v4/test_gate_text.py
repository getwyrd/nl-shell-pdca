"""Exercise executable Bash text through the public gate without running the input."""

import pytest

from nl_shell.gate import classify

TARGET = "ubuntu-26.04"
OPAQUE = "runs code the gate cannot read"


@pytest.fixture(params=["typed", "proposal"])
def assess(request):
    def run(command, **kwargs):
        return classify(command, target_id=TARGET, origin=request.param, **kwargs)

    return run


def assert_verdict(result, cls, rejected, reason):
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert any(reason in item for item in result.reasons), result


def assert_readable(result, cls="mutating", reason="not allowlisted", *, rejected=False):
    assert_verdict(result, cls, rejected, reason)
    assert OPAQUE not in result.reasons
    assert "could not class" not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        pytest.param("bash -c 'true'", id="command-text"),
        pytest.param("bash <<<'true'", id="here-string"),
        pytest.param("bash <<'END'\ntrue\nEND", id="quoted-heredoc"),
        pytest.param("bash -s argument <<<'true'", id="explicit-stdin"),
        pytest.param("bash -c -- 'true' '-i'", id="command-text-with-argv"),
        pytest.param("bash -c \"bash -c 'true'\"", id="nested-command-text"),
        pytest.param("bash -c 'true' <<<'true &&'", id="stdin-is-data"),
    ],
)
def test_literal_bash_text(assess, command):
    direct = assess("true")
    assert_readable(direct)
    assert_readable(assess(command), direct.cls)


def test_eval_joins_literal_operands_and_preserves_its_floor(assess):
    result = assess("eval -- 'true' '&&' 'true'")
    assert_readable(result, "session-altering", "session builtin")
    assert "not allowlisted" in result.reasons


def test_eval_applies_inner_elevation(assess):
    direct = assess("su user")
    result = assess("eval 'su user'")
    assert_verdict(result, "privileged", direct.rejected, "requests elevation")
    assert OPAQUE in direct.reasons and OPAQUE in result.reasons
    assert "session builtin" in result.reasons
    assert "could not class" not in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_nested_syntax_retains_origin(origin):
    direct = classify("true &&", target_id=TARGET, origin=origin)
    result = classify("bash -c 'true &&'", target_id=TARGET, origin=origin)
    prefix = "unparseable proposal:" if origin == "proposal" else "unparseable:"
    assert_readable(direct, "mutating", prefix, rejected=origin == "proposal")
    assert_readable(result, direct.cls, prefix, rejected=direct.rejected)
    assert {reason for reason in direct.reasons if reason.startswith(prefix)} <= set(result.reasons)


def test_nested_policy_rejection(assess):
    assert_readable(
        assess("bash -c 'sudo -S true'"), "privileged", "forbidden stdin option", rejected=True
    )


def test_nested_policy_checks_inherited_feed(assess):
    assert_readable(
        assess("bash -c 'sudo true' <<<'data'"), "privileged", "forbidden stdin feed", rejected=True
    )


def test_enclosing_elevation_survives(assess):
    result = assess("sudo bash -c 'true'")
    assert_readable(result, "privileged", "requests elevation")
    assert "not allowlisted" in result.reasons


def test_model_label_survives(assess):
    result = assess("bash -c 'true'", label="destructive")
    assert_readable(result, "destructive", "model labelled it destructive")
    assert "not allowlisted" in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        pytest.param("sudo bash <<<'true'", id="here-string"),
        pytest.param("echo true | sudo bash", id="pipe"),
        pytest.param("env sudo bash <<'END'\ntrue\nEND", id="wrapped-heredoc"),
    ],
)
def test_elevation_stdin_feed(assess, command):
    result = assess(command)
    assert_verdict(result, "privileged", True, "forbidden stdin feed")
    assert "could not class" not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        pytest.param('bash -c "$payload"', id="expansion"),
        pytest.param("echo true | bash", id="pipe"),
        pytest.param("bash < commands.sh", id="file-stdin"),
        pytest.param("bash <<END\n$payload\nEND", id="expanding-heredoc"),
        pytest.param("sh -c 'true'", id="other-grammar"),
        pytest.param("bash $options -c 'true'", id="unknown-option-boundary"),
        pytest.param("bash -O extglob -c 'true'", id="unreviewed-reading-mode"),
        pytest.param("bash script.sh <<<'true'", id="stdin-does-not-replace-script"),
        pytest.param('eval "$payload"', id="nonliteral-eval"),
    ],
)
def test_unresolved_text_uses_decision_b(assess, command):
    result = assess(command)
    assert_verdict(result, "destructive", False, OPAQUE)
    assert "could not class" not in result.reasons


def bash_statements(count):
    return f"bash -c '{':;' * count}'"


def test_two_walks_fit_the_shared_allowance(assess):
    wrapper = bash_statements(670)
    assert_readable(assess(f"{wrapper}; {wrapper}"))


def test_outer_walk_counts_against_the_shared_allowance(assess):
    wrapper = bash_statements(682)
    refused = assess(f"{wrapper}; {wrapper}")
    assert_verdict(refused, "privileged", True, "could not class")
    assert "work budget exceeded" in refused.reasons
    assert OPAQUE not in refused.reasons
    assert_readable(assess(wrapper))
