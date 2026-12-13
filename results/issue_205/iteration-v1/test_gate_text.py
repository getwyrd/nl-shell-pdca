"""Immediate-text classification through the public gate, without running any payload."""

import shlex
import signal
from dataclasses import replace

import pytest

from nl_shell import gate
from nl_shell.gate import rules

TARGET = "ubuntu-26.04"
DENIED = "fixture-denied"
STRONG = "fixture-strong"
DENY_REASON = "fixture leaf rejected"
STRONG_REASON = "fixture leaf destructive"
OPAQUE = "runs code the gate cannot read"


@pytest.fixture(autouse=True)
def leaf_policy(monkeypatch):
    load = rules.load
    policy = load(TARGET)
    rows = dict(policy.rows)
    rows[DENIED] = replace(
        rules._rule({"mode": "operands", "floor": "privileged", "reason": DENY_REASON}),
        options={"--fixture": "flags"},
        effects={"--fixture": "forbid-fixture"},
    )
    rows[STRONG] = rules._rule(
        {"mode": "operands", "floor": "destructive", "reason": STRONG_REASON}
    )
    def fixture_load(target):
        return policy._replace(rows=rows) if target == TARGET else load(target)

    monkeypatch.setattr(rules, "load", fixture_load)


def classify(source, origin="typed"):
    return gate.classify(source, origin=origin, target_id=TARGET)


def result_at_least(result, cls):
    assert gate.RANK[result.cls] >= gate.RANK[cls], result
    assert gate.COULD_NOT_CLASS not in result.reasons, result


def test_direct_leaf_controls():
    denied = classify(f"{DENIED} --fixture")
    assert denied.cls == "privileged"
    assert denied.rejected
    assert DENY_REASON in denied.reasons
    result_at_least(denied, "mutating")
    strong = classify(STRONG)
    assert strong.cls == "destructive"
    assert not strong.rejected
    assert STRONG_REASON in strong.reasons
    result_at_least(strong, "destructive")


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize(
    "source",
    [
        f"bash -c '{DENIED} --fixture'",
        rf"env -S '{DENIED}\_--fixture'",
        rf"""env --split-string='{DENIED}\_--fixture "inert\_argument" \#inert'""",
        f"""bash -c '{DENIED} --fixture "$1"' tag "$data" """,
        f"eval '{DENIED}' --fixture",
        f"timeout 1 {DENIED} --fixture",
        f"watch --exec {DENIED} --fixture",
        f"bash <<< '{DENIED} --fixture'",
        f"bash -s -- arg <<< '{DENIED} --fixture'",
    ],
)
def test_readable_rejection(source, origin):
    direct = classify(f"{DENIED} --fixture", origin)
    wrapped = classify(source, origin)
    result_at_least(wrapped, direct.cls)
    assert wrapped.rejected == direct.rejected is True
    assert DENY_REASON in wrapped.reasons
    assert OPAQUE not in wrapped.reasons


@pytest.mark.parametrize(
    "source",
    [
        'bash -c "$data"',
        """bash -c '"$1" --fixture' tag "$data" """,
        r"env -S 'fixture-denied\q --fixture'",
        "env -S '${FIXTURE_CMD} --fixture'",
        "printf '%s' fixture-denied | bash",
        "bash < fixture-script",
        "bash fixture-script",
        "python3 -c 'fixture-denied --fixture'",
        "fc",
        "fc -s old=new",
        """let "$data" """,
        "let 'inert[data]=1'",
    ],
)
def test_unreadable_code(source):
    result = classify(source)
    result_at_least(result, "destructive")
    assert OPAQUE in result.reasons
    assert not result.rejected


def test_readable_control():
    control = classify("bash -c 'true'")
    result_at_least(control, "mutating")
    assert OPAQUE not in control.reasons
    assert not control.rejected

    operand = classify(f"watch --exec {STRONG} {DENIED} --fixture", "proposal")
    result_at_least(operand, "destructive")
    assert not operand.rejected
    assert STRONG_REASON in operand.reasons
    assert DENY_REASON not in operand.reasons
    assert OPAQUE not in operand.reasons


def test_shell_assignment_survives_an_opaque_startup_file():
    leaf = "SUDO_PROMPT=fixture"
    reason = "assignment to SUDO_PROMPT is rejected"
    direct = classify(leaf)
    assert direct.rejected
    assert reason in direct.reasons
    wrapped = classify(f"bash <<< '{leaf}'")
    result_at_least(wrapped, direct.cls)
    assert wrapped.rejected
    assert reason in wrapped.reasons
    assert OPAQUE not in wrapped.reasons

    both = classify(f"bash --rcfile fixture-startup <<< '{leaf}'")
    result_at_least(both, "destructive")
    assert both.rejected
    assert reason in both.reasons
    assert OPAQUE in both.reasons


def test_arithmetic_writes_and_stronger_verdict():
    assignment = classify("let 'SUDO_PROMPT[1+2]=3'")
    result_at_least(assignment, "mutating")
    assert assignment.rejected
    assert "assignment to SUDO_PROMPT is rejected" in assignment.reasons
    assert OPAQUE not in assignment.reasons

    update = classify("let 'SUDO_PROMPT+=1'")
    result_at_least(update, "destructive")
    assert update.rejected
    assert "assignment to SUDO_PROMPT is rejected" in update.reasons
    assert OPAQUE in update.reasons

    result = classify(f"bash -c '{STRONG} $((1+2))'")
    result_at_least(result, "destructive")
    assert STRONG_REASON in result.reasons
    assert not result.rejected
    assert OPAQUE not in result.reasons


def test_origin_and_existing_verdict_survive():
    for origin in gate.ORIGINS:
        leaf = f"{DENIED} --unreviewed"
        direct = classify(leaf, origin)
        wrapped = classify(f"bash -c {shlex.quote(leaf)}", origin)
        assert direct.rejected == wrapped.rejected == (origin == "proposal")
        assert DENY_REASON in wrapped.reasons
        result_at_least(wrapped, direct.cls)

    result = classify(f"{DENIED} --fixture; sudo bash -c '{STRONG}'", "proposal")
    result_at_least(result, "privileged")
    assert result.rejected
    assert {DENY_REASON, STRONG_REASON, "requests elevation"} <= set(result.reasons)


def test_sibling_fragments_share_work():
    fragment = ":;" * 350
    one = f"bash -c '{fragment}'"
    siblings = "; ".join([one] * 8)
    assert len(siblings.encode()) < gate.parse.MAX_INPUT_BYTES
    result = classify(siblings)
    assert result.cls == "privileged"
    assert result.rejected
    assert gate.COULD_NOT_CLASS in result.reasons
    assert any("work budget" in reason for reason in result.reasons)

    result = classify(one)
    result_at_least(result, "mutating")
    assert not result.rejected
    assert OPAQUE not in result.reasons


def test_nine_nested_literal_stdin_levels():
    source = "true"
    for level in range(9):
        source = f"bash <<'FIXTURE_{level}'\n{source}\nFIXTURE_{level}"

    def timeout(*_):
        pytest.fail("classification exceeded the ten-second hang backstop")

    previous = signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, 10)
    try:
        result = classify(source)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    result_at_least(result, "mutating")
    assert OPAQUE not in result.reasons
