"""Immediate-text regressions through public classify. All commands are inert data."""

import signal

import pytest

TARGET = "ubuntu-26.04"
REJECTED = "gate_fixture_rejected"
ORIGIN = "gate_fixture_origin"
DESTRUCTIVE = "gate_fixture_destructive"
WRITE = "GATE_FIXTURE_WRITE"
LEAF_REASON = "fixture leaf rejected"
DESTRUCTIVE_REASON = "fixture leaf destructive"
OPAQUE = "runs code the gate cannot read"
COULD_NOT = "could not class"
RANK = {"read-only": 0, "mutating": 1, "session-altering": 1, "destructive": 2, "privileged": 3}


def assess(command, origin="typed"):
    from nl_shell.gate import classify

    return classify(command, target_id=TARGET, origin=origin)


@pytest.fixture
def leaf_policy(monkeypatch):
    from nl_shell import gate
    from nl_shell.gate import rules

    load = rules.load
    evaluate = rules._Assessment.evaluate
    rejected = rules._rule({"mode": "operands", "reason": LEAF_REASON})
    origin = rules._rule({"mode": "operands", "reason": "fixture origin"})
    destructive = rules._rule(
        {"mode": "operands", "floor": "destructive", "reason": DESTRUCTIVE_REASON}
    )

    def policy(target):
        base = load(target)
        return base._replace(
            rows={**base.rows, REJECTED: rejected, ORIGIN: origin, DESTRUCTIVE: destructive}
        )

    def fixture_leaf(state, row, *args, **kwargs):
        if row is rejected or row is origin and state.proposal:
            state.add(row.floor, LEAF_REASON, reject=True)
        else:
            evaluate(state, row, *args, **kwargs)

    monkeypatch.setattr(rules, "load", policy)
    monkeypatch.setattr(rules._Assessment, "evaluate", fixture_leaf)
    monkeypatch.setattr(gate, "_SUDO_REJECTED", (*gate._SUDO_REJECTED, WRITE))


def check(result, floor, reason=None, *, rejected=None, opaque=False):
    assert COULD_NOT not in result.reasons, result
    assert RANK[result.cls] >= RANK[floor], result
    if reason is not None:
        assert reason in result.reasons, result
    if rejected is not None:
        assert result.rejected is rejected, result
    assert (OPAQUE in result.reasons) is opaque, result


def test_direct_leaf_controls(leaf_policy):
    check(assess(REJECTED), "mutating", LEAF_REASON, rejected=True)
    result = assess(DESTRUCTIVE)
    check(result, "destructive", DESTRUCTIVE_REASON, rejected=False)
    assert result.cls == "destructive"


@pytest.mark.parametrize(
    "command",
    [
        f"bash -c '{REJECTED}'",
        f"bash -c '{REJECTED} \"$DATA\"'",
        f"bash -ce '{REJECTED}'",
        f"bash -c -- '{REJECTED}'",
        f"bash -c -e '{REJECTED}'",
        f"bash -c -o errexit '{REJECTED}'",
        f"bash -o errexit -c '{REJECTED}'",
        f"bash -c +x '{REJECTED}'",
        f"eval '{REJECTED}'",
        rf"env -S '{REJECTED}\_data'",
        rf"env -S '{REJECTED} \"data\"'",
        f"env -S '- {REJECTED}'",
        f"command -- {REJECTED}",
        f"watch --exec {REJECTED}",
        f"bash <<'PROGRAM'\n{REJECTED} </dev/null\nPROGRAM",
        f"bash -s data <<<'{REJECTED} </dev/null'",
    ],
)
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_readable_effect_keeps_rejection(leaf_policy, command, origin):
    check(assess(command, origin), "mutating", LEAF_REASON, rejected=True)


@pytest.mark.parametrize(
    "command", [f'bash -c "{REJECTED} $DATA"', f'eval {REJECTED} "$DATA"']
)
def test_known_command_in_partial_text_raises_opaque_floor(leaf_policy, command):
    check(assess(command), "destructive", LEAF_REASON, rejected=True, opaque=True)


def test_nested_origin_and_outer_floor(leaf_policy):
    for origin in ("typed", "proposal"):
        direct = assess(ORIGIN, origin)
        wrapped = assess(f"bash -c '{ORIGIN}'", origin)
        check(wrapped, direct.cls, rejected=direct.rejected)
        assert (LEAF_REASON in wrapped.reasons) is (origin == "proposal")
    check(assess(f"sudo bash -c '{REJECTED}'"), "privileged", LEAF_REASON, rejected=True)
    check(assess(f"{REJECTED}; bash -c ':'"), "mutating", LEAF_REASON, rejected=True)


@pytest.mark.parametrize("leaf", ["zsh", "xargs fixture", "tar -x fixture"])
@pytest.mark.parametrize("wrapper", ["bash -c", "eval"])
def test_elevated_proposal_rejection_parity(leaf, wrapper):
    direct = assess(f"sudo {leaf}", "proposal")
    wrapped = assess(f"sudo {wrapper} '{leaf}'", "proposal")
    assert COULD_NOT not in direct.reasons and COULD_NOT not in wrapped.reasons
    assert direct.cls == wrapped.cls == "privileged"
    assert direct.rejected is wrapped.rejected is True
    assert set(direct.reasons) <= set(wrapped.reasons), (direct, wrapped)


def test_nested_assignment_keeps_leaf_rejection(leaf_policy):
    reason = f"assignment to {WRITE} is rejected"
    check(assess(f"{WRITE}=1"), "mutating", reason, rejected=True)
    check(assess(f"bash -c '{WRITE}=1'"), "mutating", reason, rejected=True)


def test_arithmetic_assignment_and_subscript(leaf_policy):
    check(assess(f"let '{WRITE}=1'"), "mutating", f"assignment to {WRITE} is rejected", rejected=True)
    check(assess("let 'PATH=1'"), "session-altering", "assignment to PATH")
    check(assess("let 'PATH+=1'"), "destructive", "assignment to PATH", opaque=True)
    check(assess("let '++PATH'"), "destructive", "assignment to PATH", opaque=True)
    check(
        assess(f"let 'fixture_array[$({DESTRUCTIVE})]=1'"),
        "destructive",
        DESTRUCTIVE_REASON,
        opaque=True,
    )
    check(assess("let 'fixture_variable+1'"), "destructive", opaque=True)


@pytest.mark.parametrize(
    "command",
    [
        "bash -c '$COMMAND inert'",
        'bash -c "$COMMAND inert"',
        f"bash -c '{REJECTED} |'",
        "bash --unreviewed -c ':'",
        "./fixture/bash -c ':'",
        "bash ./fixture.sh",
        "bash <fixture.sh",
        "printf '%s' : | bash",
        "bash -c 'bash' <fixture.sh",
        "printf '%s' : | bash -c 'bash'",
        "python3 -c ':'",
        "sh -c ':'",
        r"env -S 'true\qfalse'",
        "env -S 'true\vfixture'",
        rf'''env -S "A='\'' {REJECTED} \'"''',
        "fc -s fixture",
        "fc -ls",
        "fc -e : fixture",
        "BASH_ENV=./fixture.sh bash -c ':'",
        "ENV=./fixture.sh bash -c ':'",
        "env BASH_ENV=./fixture.sh bash -c ':'",
        "env -S 'BASH_ENV=./fixture.sh bash -c :'",
        "env --file=./fixture.env bash -c ':'",
        "PS4=fixture bash -xc ':'",
        "bash -c 'trap : EXIT'",
        f"bash <<'PROGRAM'\nhead -c 2 >/dev/null\n# {REJECTED}\nPROGRAM",
        f"bash -s data <<'PROGRAM'\nread -r -n 2 fixture\n# {REJECTED}\nPROGRAM",
    ],
)
def test_unreadable_inputs_keep_decision_b(command):
    check(assess(command), "destructive", rejected=False, opaque=True)


def test_elevated_child_trap_remains_rejected():
    check(
        assess("sudo bash -c 'trap : EXIT'", "proposal"),
        "privileged",
        rejected=True,
        opaque=True,
    )


@pytest.mark.parametrize(
    "command", ["bash -c ':'", "bash -c ': ' ignored", "fc -l", "fc -ln 1", "bash -c 'trap -p EXIT'"]
)
def test_readable_controls_lose_opaque_reason(command):
    result = assess(command)
    check(result, "mutating", rejected=False)
    assert RANK[result.cls] < RANK["destructive"], result


def test_ordinary_operands_are_not_runtime_commands(leaf_policy):
    result = assess(f"printf '%s' {REJECTED}")
    check(result, "mutating", rejected=False)
    assert LEAF_REASON not in result.reasons


def test_shell_program_role_keeps_known_rejection(leaf_policy):
    check(assess(f"screen -s {REJECTED}"), "destructive", LEAF_REASON, rejected=True, opaque=True)


def test_siblings_share_the_work_limit():
    from nl_shell.gate.parse import MAX_INPUT_BYTES

    fragment = "bash -c '" + "; ".join([":"] * 12) + "'"
    alone = assess(fragment)
    assert COULD_NOT not in alone.reasons and alone.rejected is False, alone
    siblings = "; ".join([fragment] * 17)
    assert len(siblings.encode()) < MAX_INPUT_BYTES
    result = assess(siblings)
    assert "shared shell work budget exhausted" in result.reasons, result
    assert result.cls == "privileged", result
    assert result.rejected is True, result
    assert COULD_NOT in result.reasons, result


def test_nine_nested_literal_stdin_levels_finish():
    command = ": </dev/null"
    for depth in range(9):
        command = f"bash <<'END{depth}'\n{command}\nEND{depth}"

    def timed_out(signum, frame):
        pytest.fail("classification exceeded the ten-second hang backstop")

    previous = signal.signal(signal.SIGALRM, timed_out)
    signal.alarm(10)
    try:
        check(assess(command), "mutating", rejected=False)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
