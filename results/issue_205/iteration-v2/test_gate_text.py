"""Classify inert command text through the public gate without executing it."""

import shlex
import signal

import pytest

from nl_shell import gate
from nl_shell.gate import rules

TARGET = "ubuntu-26.04"
OPAQUE = "runs code the gate cannot read"
DENY = "fixture-deny -R"
DENY_REASON = "fixture leaf rejected"
WRITE_REASON = "assignment to FIXTURE_ASSIGN is rejected"
DESTRUCTIVE = "fixture-destructive"
DESTRUCTIVE_REASON = "fixture leaf destructive"


@pytest.fixture
def classify(monkeypatch):
    load = rules.load

    def fixture_policy(target_id):
        policy = load(target_id)
        deny = rules.Rule(
            "operands", "mutating", DENY_REASON, {"-R": "flags"}, {"-R": "forbid-test"}, {}, None, {}
        )
        destructive = rules.Rule(
            "operands", "destructive", DESTRUCTIVE_REASON, {}, {}, {}, None, {}
        )
        return policy._replace(rows={**policy.rows, "fixture-deny": deny, DESTRUCTIVE: destructive})

    monkeypatch.setattr(rules, "load", fixture_policy)
    monkeypatch.setattr(gate, "_SUDO_REJECTED", (*gate._SUDO_REJECTED, "FIXTURE_ASSIGN"))

    def classify(command, origin="typed", **kwargs):
        return gate.classify(command, target_id=TARGET, origin=origin, **kwargs)

    return classify


def assert_verdict(result, floor, reason, rejected):
    assert gate.COULD_NOT_CLASS not in result.reasons, result
    assert gate.parse.RANK[result.cls] >= gate.parse.RANK[floor], result
    assert reason in result.reasons, result
    assert result.rejected is rejected, result


@pytest.mark.parametrize("origin", gate.ORIGINS)
def test_direct_fixtures(classify, origin):
    assert_verdict(classify(DENY, origin), "mutating", DENY_REASON, True)
    assert_verdict(classify(DESTRUCTIVE, origin), "destructive", DESTRUCTIVE_REASON, False)
    assert_verdict(classify("FIXTURE_ASSIGN=1", origin), "mutating", WRITE_REASON, True)


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize(
    "source",
    [
        f"bash -c '{DENY}'",
        f"bash -ce '{DENY}'",
        f"bash -c -- '{DENY}'",
        f"bash -c -e '{DENY}'",
        f"bash -c -o errexit '{DENY}'",
        f"bash -o errexit -c '{DENY}'",
        f"bash -c +x '{DENY}'",
        r"env -S 'fixture-deny\_-R'",
        r"""env --split-string='fixture-deny "-R" "a\_b"'""",
        f"env -S '{DENY} # ignored'",
        f'bash -c "{DENY} $fixture_data"',
        f"env {DENY}",
        f"watch --exec {DENY}",
        f"watch -x -- {DENY}",
        f"fc -e '{DENY}' 1",
        f"bash <<< '{DENY}'",
        f"bash -s arg <<'FIXTURE'\n{DENY}\nFIXTURE",
        f'command bash -s <<< "{DENY}"',
    ],
)
def test_readable_rejection(classify, source, origin):
    assert_verdict(classify(source, origin), "mutating", DENY_REASON, True)


def test_reversal_anchor(classify):
    direct = classify(DENY)
    assert_verdict(direct, "mutating", DENY_REASON, True)
    wrapped = classify(f"bash -c '{DENY}'")
    assert gate.COULD_NOT_CLASS not in wrapped.reasons, wrapped
    assert DENY_REASON in wrapped.reasons, wrapped
    assert wrapped.rejected is direct.rejected, wrapped
    assert wrapped.cls == direct.cls
    assert OPAQUE not in wrapped.reasons


def test_partial_bash_keeps_unreadable_floor(classify):
    result = classify(f'bash -c "{DENY} $fixture_data"')
    assert_verdict(result, "destructive", OPAQUE, True)
    assert DENY_REASON in result.reasons


@pytest.mark.parametrize("origin", gate.ORIGINS)
def test_nested_assignment_and_origin(classify, origin):
    assert_verdict(classify("bash -c 'FIXTURE_ASSIGN=1'", origin), "mutating", WRITE_REASON, True)
    leaf = "printf 'a\u0430'"
    direct = classify(leaf, origin)
    wrapped = classify(f"bash -c {shlex.quote(leaf)}", origin)
    assert gate.COULD_NOT_CLASS not in wrapped.reasons
    assert wrapped.cls == direct.cls == "mutating"
    assert wrapped.rejected == direct.rejected == (origin == "proposal")
    assert set(direct.reasons).issubset(wrapped.reasons)


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize("leaf", ["zsh", "xargs f", "tar -x f"])
@pytest.mark.parametrize("wrapper", ["bash -c", "eval"])
def test_elevated_origin_parity(classify, origin, leaf, wrapper):
    direct = classify(f"sudo {leaf}", origin)
    wrapped = classify(f"sudo {wrapper} {shlex.quote(leaf)}", origin)
    assert gate.COULD_NOT_CLASS not in direct.reasons + wrapped.reasons
    assert wrapped.cls == direct.cls == "privileged"
    assert wrapped.rejected == direct.rejected == (origin == "proposal")
    assert set(direct.reasons).issubset(wrapped.reasons)


def test_arithmetic_and_subscript(classify):
    assert_verdict(
        classify(f"let '1+$({DESTRUCTIVE})'"),
        "destructive", DESTRUCTIVE_REASON, False,
    )
    written = classify("let 'PATH=1'")
    assert_verdict(written, "session-altering", "assignment to PATH", False)
    assert OPAQUE not in written.reasons
    assert_verdict(classify("let 'FIXTURE_ASSIGN=1'"), "mutating", WRITE_REASON, True)
    assert_verdict(classify("unset 'slot[FIXTURE_ASSIGN=1]'"), "session-altering", WRITE_REASON, True)
    assert_verdict(
        classify("declare -i 'slot=FIXTURE_ASSIGN=1'"), "session-altering", WRITE_REASON, True
    )
    assert_verdict(classify("let 'unknown_value+1'"), "destructive", OPAQUE, False)
    assert_verdict(classify("unset 'slot[unknown_index]'"), "destructive", OPAQUE, False)
    assert_verdict(classify("declare -i 'slot=unknown_number'"), "destructive", OPAQUE, False)


@pytest.mark.parametrize(
    "source",
    [
        "bash -c '$FIXTURE_COMMAND arg'",
        'bash -c "$FIXTURE_COMMAND arg"',
        "bash -c --unknown 'printf inert'",
        'bash -c -o "$FIXTURE_OPTION" \'printf inert\'',
        "bash -c 'if printf x; then'",
        r"env -S 'printf \qword'",
        "bash < script",
        "bash script <<< 'printf inert'",
        "bash -s < script",
        "printf 'printf inert' | bash",
        "bash -c 'bash -s' < script",
        "printf 'printf inert' | bash -c 'bash -s'",
        "bash --rcfile startup -c 'printf inert'",
        "bash --login -c 'printf inert'",
        "sh -c 'printf inert'",
        "python3 -c 'print(1)'",
        'watch --exec "$FIXTURE_COMMAND"',
        'env "$FIXTURE_COMMAND"',
        "fc -s 1",
        "fc -e - 1",
        "fc -ls 1",
    ],
)
def test_opaque_effects(classify, source):
    result = classify(source)
    # Unresolved command positions have an independent privileged raise.
    assert_verdict(result, "destructive", OPAQUE, False)
    assert DENY_REASON not in result.reasons


@pytest.mark.parametrize(
    "source",
    [
        "bash -c 'printf inert'",
        "bash -ce 'printf inert'",
        "bash -c +x 'printf inert' fixture-deny -R",
        "bash -s <<< 'printf inert'",
        r"""env --split-string='fixture-deny "\_-R"'""",
        "fc -ln -2",
    ],
)
def test_readable_controls(classify, source):
    result = classify(source)
    assert result.cls == "mutating"
    assert result.rejected is False
    assert OPAQUE not in result.reasons


def test_combines_decisions(classify):
    assert_verdict(classify(f"sudo bash -c '{DENY}'"), "privileged", DENY_REASON, True)
    direct = classify(DESTRUCTIVE)
    assert direct.cls == "destructive"
    for wrapped in (
        classify(f"sudo bash -c '{DESTRUCTIVE}'"),
        classify(f"bash -c '{DESTRUCTIVE}'", label="privileged"),
    ):
        assert wrapped.cls == "privileged"
        assert_verdict(wrapped, "privileged", DESTRUCTIVE_REASON, False)
    outer = classify(f"{DENY}; bash -c 'printf inert'")
    assert_verdict(outer, "mutating", DENY_REASON, True)
    assert OPAQUE not in outer.reasons


def test_walk_budget_shared_by_siblings(classify):
    fragment = f"bash -c '{'printf x; ' * 24}printf x'"
    solo = classify(fragment)
    siblings = "; ".join([fragment] * 17)
    assert len(siblings.encode()) < 8192
    aggregate = classify(siblings)
    assert aggregate.cls == "privileged", aggregate
    assert aggregate.rejected is True
    assert gate.COULD_NOT_CLASS in aggregate.reasons
    assert "work budget exhausted" in aggregate.reasons
    assert solo.cls == "mutating"
    assert solo.rejected is False
    assert OPAQUE not in solo.reasons
    before_limit = classify("; ".join([fragment] * 16))
    assert gate.COULD_NOT_CLASS not in before_limit.reasons


def test_nine_nested_literal_stdin_levels(classify):
    source = "printf inert"
    for level in range(9):
        delimiter = f"LEVEL_{level}"
        source = f"bash -s <<'{delimiter}'\n{source}\n{delimiter}"

    def take_too_long(_signum, _frame):
        pytest.fail("nine nested literal feeds took over ten seconds")

    previous = signal.signal(signal.SIGALRM, take_too_long)
    signal.alarm(10)
    try:
        result = classify(source)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    assert result.cls == "mutating", result
    assert result.rejected is False
    assert OPAQUE not in result.reasons
