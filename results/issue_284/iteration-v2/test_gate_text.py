"""Classify literal program text through the public gate without executing it."""

from pathlib import Path
from time import monotonic

import pytest
from bashwalker.core import DEFAULT_LIMITS, walk

from nl_shell import gate

TARGET = "ubuntu-26.04"
POLICY = Path(__file__).parents[1] / "targets" / TARGET / "commands.toml"
OPAQUE = "runs code the gate cannot read"


def classify(command, origin="proposal"):
    assert POLICY.is_file(), POLICY
    return gate.classify(command, target_id=TARGET, origin=origin)


def readable(command, origin="proposal"):
    result = classify(command, origin)
    assert gate.COULD_NOT_CLASS not in result.reasons, result
    assert OPAQUE not in result.reasons, result
    return result


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize(
    "command",
    [
        "bash -c 'true'",
        "bash -ce 'true'",
        "bash -s <<<'true'",
        "bash <<<'true'",
        "sh -c 'true'",
        "sh -c -e 'true'",
        "sh <<'EOF'\ntrue\nEOF",
        "dash <<<'true'",
        "unshare --user -- /bin/bash -s <<<'true'",
        "chroot / /bin/sh <<'EOF'\ntrue\nEOF",
    ],
)
def test_literal_wrapper_floor(command, origin):
    result = readable(command, origin)
    assert (result.cls, result.rejected) == ("mutating", False), result


def test_eval_joins_literal_operands_and_preserves_its_floor():
    result = readable("eval 'true'")
    assert (result.cls, result.rejected) == ("session-altering", False), result
    result = readable("eval 'export' 'SUDO_PROMPT=x'")
    assert result.rejected and "assignment to SUDO_PROMPT is rejected" in result.reasons


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize("shell", ["bash", "sh"])
def test_literal_command_preserves_root_shell_origin(shell, origin):
    result = readable(f"{shell} -c 'sudo -i'", origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal"), result
    assert "opens a shell" in result.reasons, result


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize(
    "command",
    [
        "bash <<'EOF'\nsudo -i\n:\nEOF",
        "bash -s <<<'sudo -i'",
        "bash -c 'sudo -i' <<<'true'",
        "sh <<'EOF'\nsudo -i\n:\nEOF",
        "unshare -- /bin/bash <<<'sudo -i'",
        "chroot / /bin/sh <<<'sudo -i'",
        "bash <<'OUTER'\nbash -c 'sudo -i'\n:\nOUTER",
        "bash <<'OUTER'\neval 'sudo -i'\n:\nOUTER",
    ],
)
def test_literal_program_preserves_known_stdin_feed(command, origin):
    result = readable(command, origin)
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert "forbidden stdin feed" in result.reasons, result


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize(
    "command, reason",
    [
        ("bash -c 'export SUDO_PROMPT=x'", "assignment to SUDO_PROMPT is rejected"),
        ("bash -c ': 3>&1'", "descriptor other than 0, 1 or 2"),
    ],
)
def test_literal_program_uses_other_policy_stages(command, reason, origin):
    result = readable(command, origin)
    assert result.rejected, result
    assert any(reason in item for item in result.reasons), result


def test_inner_class_can_raise_wrapper_floor_and_label_cannot_lower_it():
    result = gate.classify(
        "bash -c 'rm -r build'", target_id=TARGET, origin="typed", label="read-only"
    )
    assert (result.cls, result.rejected) == ("destructive", False), result
    assert "recursive removal" in result.reasons and OPAQUE not in result.reasons, result


@pytest.mark.parametrize(
    "command",
    [
        'bash -c "$v"',
        "printf true | bash",
        "bash < script.sh",
        "bash script.sh <<<'true'",
        "bash <<EOF\ntrue\nEOF",
        "python3 -c 'print(1)'",
        "fish -c 'true'",
        "sh <<'EOF'\n$'true'\nEOF",
        "dash <<'EOF'\n$'true'\nEOF",
        "unshare -- /bin/sh <<'EOF'\n$'true'\nEOF",
        "chroot / /bin/sh <<'EOF'\n$'true'\nEOF",
        "bash -ic 'true'",
        "bash -ci 'true'",
        "bash -c -i 'true'",
        "bash -lc 'true'",
        "bash --login -c 'true'",
        "sh -ic 'true'",
        "dash -l <<<'true'",
        "bash --rcfile settings -c 'true'",
        "bash -O extglob -c 'true'",
        "unshare --user <<<'true'",
        "unshare --root sandbox /bin/bash <<<'true'",
        "chroot / <<<'true'",
        "chroot sandbox /bin/bash <<<'true'",
        "script <<<'true'",
    ],
)
def test_opaque_programs_keep_decision_b(command):
    result = classify(command)
    assert (result.cls, result.rejected) == ("destructive", False), result
    assert OPAQUE in result.reasons and gate.COULD_NOT_CLASS not in result.reasons, result


@pytest.mark.parametrize("origin", gate.ORIGINS)
@pytest.mark.parametrize("prefix", ["BASH_ENV=settings", "env BASH_ENV=settings"])
def test_bash_env_preserves_untrusted_input_policy_and_opaque_startup(prefix, origin):
    result = classify(f"{prefix} bash -c 'true'", origin)
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal"), result
    assert OPAQUE in result.reasons and gate.COULD_NOT_CLASS not in result.reasons, result
    assert any("variable bash runs as code" in reason for reason in result.reasons), result


@pytest.mark.parametrize("command", ["sg users <<<'true'", "newgrp users <<<'true'"])
def test_unresolved_group_shell_retains_opaque_privileged_floor(command):
    result = classify(command, "typed")
    assert (result.cls, result.rejected) == ("privileged", False), result
    assert OPAQUE in result.reasons and gate.COULD_NOT_CLASS not in result.reasons, result


def test_outer_and_sibling_payload_walks_share_one_allowance():
    payload = ":;" * 1000
    wrapper = f"bash -c '{payload}'"
    combined = ";".join([wrapper] * 3)
    allowance = DEFAULT_LIMITS.max_work
    inner_work = walk(payload).work
    single_work = walk(wrapper).work
    outer_work = walk(combined).work
    assert single_work + inner_work <= allowance
    assert outer_work + inner_work <= allowance < outer_work + 3 * inner_work

    single = readable(wrapper)
    assert (single.cls, single.rejected) == ("mutating", False), single
    result = classify(combined)
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert gate.COULD_NOT_CLASS in result.reasons, result
    assert any("work budget" in reason for reason in result.reasons), result


def test_outer_walk_spends_allowance_before_the_payloads():
    payload = ":;" * 681
    wrapper = f"bash -c '{payload}'"
    combined = ";".join([wrapper] * 2)
    inner_work = 2 * walk(payload).work
    # Each outer command assessment costs three units (one command and two arguments).
    assert inner_work + 6 <= DEFAULT_LIMITS.max_work < inner_work + walk(combined).work

    result = classify(combined)
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert gate.COULD_NOT_CLASS in result.reasons, result
    assert any("work budget" in reason for reason in result.reasons), result


def test_explicit_child_stdin_can_replace_the_inherited_feed():
    result = readable("bash <<'EOF'\nsudo -i < input.txt\nEOF", "typed")
    assert (result.cls, result.rejected) == ("privileged", False), result
    assert "opens a shell" in result.reasons, result


def test_deep_literal_stdin_reaches_the_innermost_policy():
    command = "sudo -i\n:\n"
    for i in range(120):
        command = f"bash <<'E{i}'\n{command}E{i}\n"

    start = monotonic()
    result = readable(command, "typed")
    assert monotonic() - start < 10
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert "forbidden stdin feed" in result.reasons, result
