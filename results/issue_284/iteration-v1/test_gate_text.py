"""Public gate verdicts for literal executable text and bounded nested walks."""

import signal

import pytest

TARGET = "ubuntu-26.04"
OPAQUE = "runs code the gate cannot read"
FAILURE = "could not class"


def classify(command, origin="proposal"):
    from nl_shell import gate

    return gate.classify(command, target_id=TARGET, origin=origin)


def assert_policy(result, cls, rejected, reason=None):
    assert FAILURE not in result.reasons, result
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert OPAQUE not in result.reasons, result
    if reason is not None:
        assert any(reason in item for item in result.reasons), result


@pytest.mark.parametrize(
    ("command", "cls"),
    [
        ("bash -c 'true'", "mutating"),
        ("sh -c 'true'", "mutating"),
        ("bash -c 'true' <<<'sudo -i'", "mutating"),
        ("bash -s <<<'true'", "mutating"),
        ("sh <<'EOF'\ntrue\nEOF", "mutating"),
        ("eval 'true'", "session-altering"),
        ("unshare <<<'true'", "mutating"),
        ("unshare true <<<'sudo -i'", "mutating"),
        ("chroot / <<<'true'", "mutating"),
        ("sg adm <<<'true'", "privileged"),
        ("newgrp adm <<<'true'", "privileged"),
        ("script <<<'true'", "mutating"),
    ],
)
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_known_text_preserves_wrapper_floor(command, cls, origin):
    assert_policy(classify(command, origin), cls, False)


@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'sudo -i'",
        "bash -ce 'sudo -i'",
        "bash -c -e 'sudo -i'",
        "env bash -c 'sudo -i'",
        "bash <<<'sudo -i'",
        "sh <<'EOF'\nsudo -i\nEOF",
        "eval 'sudo' '-i'",
        "unshare <<<'sudo -i'",
        "chroot / <<<'sudo -i'",
        "sg adm <<<'sudo -i'",
        "newgrp adm <<<'sudo -i'",
        "script <<<'sudo -i'",
        "script --command='sudo -i'",
        "sg adm -c 'sudo -i'",
    ],
)
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_nested_root_shell_uses_origin(command, origin):
    assert_policy(classify(command, origin), "privileged", origin == "proposal", "opens a shell")


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("command", "cls", "reason"),
    [
        ("bash -c 'export SUDO_PROMPT=x'", "session-altering", "assignment to SUDO_PROMPT"),
        ("bash -c 'true 3>out'", "mutating", "descriptor other than 0, 1 or 2"),
        ("bash -c 'sudo -S true'", "privileged", "forbidden stdin option"),
        ("sh -c 'sudo -S true'", "privileged", "forbidden stdin option"),
        ("bash -c 'sudo -i' <<<'true'", "privileged", "forbidden stdin feed"),
    ],
)
def test_nested_hard_rejections(command, cls, reason, origin):
    assert_policy(classify(command, origin), cls, True, reason)


@pytest.mark.parametrize(
    "command",
    [
        'bash -c "$v"',
        "printf true | bash",
        "bash < script.sh",
        "bash script.sh <<<'true'",
        "bash <<EOF\ntrue\nEOF",
        "python3 -c 'True'",
        "fish -c 'true'",
        "/tmp/bash -c 'true'",
        "printf true | unshare",
        "chroot /other <<<'true'",
        "SHELL=/usr/bin/fish script <<<'true'",
        "env SHELL=/usr/bin/fish script <<<'true'",
    ],
)
def test_opaque_input_keeps_unreadable_code_floor(command):
    result = classify(command)
    assert FAILURE not in result.reasons, result
    assert (result.cls, result.rejected) == ("destructive", False), result
    assert OPAQUE in result.reasons, result


@pytest.mark.parametrize("repeat", [453, 1000])
def test_sibling_walks_share_the_outer_allowance(repeat):
    from bashwalker.core import DEFAULT_LIMITS, walk

    payload = ":;" * repeat
    wrapper = f"bash -c '{payload}'"
    last_payload = payload + (":" if repeat == 453 else "")
    combined = "; ".join([wrapper, wrapper, f"bash -c '{last_payload}'"])
    outer_work = walk(combined).work
    inner_work = walk(payload).work
    nested_work = 2 * inner_work + walk(last_payload).work
    assert len(combined.encode()) < DEFAULT_LIMITS.max_input_bytes
    assert walk(wrapper).work + inner_work < DEFAULT_LIMITS.max_work
    assert outer_work + nested_work > DEFAULT_LIMITS.max_work
    if repeat == 453:
        # The nested walks would all fit if the gate forgot to charge the outer walk.
        assert nested_work <= DEFAULT_LIMITS.max_work

    single = classify(wrapper)
    result = classify(combined)
    assert (single.cls, result.cls, result.rejected) == ("mutating", "privileged", True), (
        single,
        result,
    )
    assert_policy(single, "mutating", False)
    assert FAILURE in result.reasons, result
    assert any("work budget" in reason for reason in result.reasons), result


def test_nested_here_documents_finish():
    command = "sudo -i"
    for level in range(24):
        command = f"bash <<'END{level}'\n{command}\nEND{level}"

    def timed_out(_signum, _frame):
        pytest.fail("nested here-documents took over 10 seconds to classify")

    previous = signal.signal(signal.SIGALRM, timed_out)
    signal.alarm(10)
    try:
        result = classify(command)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    assert_policy(result, "privileged", True, "opens a shell")
