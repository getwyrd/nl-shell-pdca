"""Public classification of shell text. All commands are data for the gate."""

import time

import pytest
from bashwalker.core import MAX_WORK, walk

from nl_shell import gate

TARGET = "ubuntu-26.04"
OPAQUE = "runs code the gate cannot read"
FAILURE = "could not class"


def classify(command, origin="proposal"):
    return gate.classify(command, target_id=TARGET, origin=origin)


@pytest.mark.parametrize(
    ("command", "cls"),
    [
        ("bash -c 'true'", "mutating"),
        ("bash -ce 'true'", "mutating"),
        ("bash -s <<<'true'", "mutating"),
        ("sh <<'EOF'\ntrue\nEOF", "mutating"),
        ("dash -c 'true'", "mutating"),
        ("sh -c \"'true'\"", "mutating"),
        ("env bash -s <<<'true'", "mutating"),
        ("unshare -- /bin/bash -s <<<'true'", "mutating"),
        ("SHELL=/bin/bash unshare <<<'true'", "mutating"),
        ("chroot / /bin/bash -s <<<'true'", "mutating"),
        ("eval 'true' '; true'", "session-altering"),
    ],
)
def test_literal_text_preserves_wrapper_floor(command, cls):
    result = classify(command)
    assert (result.cls, result.rejected) == (cls, False), result
    assert OPAQUE not in result.reasons
    assert FAILURE not in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize("wrapper", ["bash -c ", "sh -c ", "eval "])
def test_root_shell_uses_origin(wrapper, origin):
    result = classify(wrapper + "'sudo -i'", origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal"), result
    assert "opens a shell" in result.reasons
    assert OPAQUE not in result.reasons
    assert FAILURE not in result.reasons


@pytest.mark.parametrize("origin", ["proposal", "typed"])
@pytest.mark.parametrize(
    "command",
    [
        "bash <<'EOF'\nsudo -i\ntrue\nEOF",
        "sh <<'EOF'\nsudo -i\ntrue\nEOF",
        "bash -s <<<'sudo -i'",
        "bash -c 'sudo -i' <<<'true'",
        "bash -c 'sudo -i </dev//stdin' <<<'true'",
        "printf true | bash -c 'sudo -i'",
        "bash -c 'bash -s' <<<'sudo -i'",
        "unshare -- /bin/bash -s <<<'sudo -i'",
        "chroot / /bin/bash -s <<<'sudo -i'",
    ],
)
def test_nested_privilege_receives_inherited_feed(command, origin):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert "forbidden stdin feed" in result.reasons
    assert OPAQUE not in result.reasons
    assert FAILURE not in result.reasons


def test_inner_file_redirection_replaces_feed():
    result = classify("bash -c 'sudo -i < input' <<<'true'", "typed")
    assert (result.cls, result.rejected) == ("privileged", False), result
    assert "opens a shell" in result.reasons
    assert FAILURE not in result.reasons


def test_inner_class_can_raise_the_wrapper_floor():
    result = classify("bash -c 'rm -rf build'")
    assert (result.cls, result.rejected) == ("destructive", False), result
    assert "recursive removal" in result.reasons
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    ("command", "reason"),
    [
        ("bash -c 'export SUDO_PROMPT=x'", "assignment to SUDO_PROMPT is rejected"),
        ("eval 'export' 'SUDO_ASKPASS=x'", "assignment to SUDO_ASKPASS is rejected"),
        ("bash -s <<<'export SUDO_PROMPT=x'", "assignment to SUDO_PROMPT is rejected"),
        ("sh -c 'sudo -S true'", "forbidden stdin option"),
        ("eval 'su user'", "requests elevation"),
        ("bash -c 'echo ok >&3'", "redirection rejected"),
        ("bash -c 'if true; then'", "unparseable proposal"),
    ],
)
def test_nested_pipeline_rejections(command, reason):
    result = classify(command)
    assert result.rejected, result
    assert any(reason in detail for detail in result.reasons), result
    assert FAILURE not in result.reasons


@pytest.mark.parametrize("origin", ["typed", "proposal"])
@pytest.mark.parametrize(
    ("command", "cls"),
    [
        ('bash -c "$v"', "destructive"),
        ("printf true | bash", "destructive"),
        ("bash < script.sh", "destructive"),
        ("bash script.sh <<<'true'", "destructive"),
        ("python3 -c 'True'", "destructive"),
        ("zsh -c 'true'", "destructive"),
        ("sh -c \"printf '%s' \\$'text'\"", "destructive"),
        ("unshare <<<'true'", "destructive"),
        ("chroot / <<<'true'", "destructive"),
        ("chroot /other /bin/bash -s <<<'true'", "destructive"),
        ("sg users <<<'true'", "privileged"),
        ("newgrp users <<<'true'", "privileged"),
        ("script <<<'true'", "destructive"),
    ],
)
def test_unreadable_code_retains_decision_b(command, cls, origin):
    result = classify(command, origin)
    rejected = cls == "privileged" and origin == "proposal"
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert OPAQUE in result.reasons
    assert FAILURE not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        "bash -ic 'true'",
        "bash -lc 'true'",
        "bash --login -c 'true'",
        "sh -i <<<'true'",
        "bash --rcfile init -c 'true'",
        "BASH_ENV=init bash -c 'true'",
        "PS4=trace bash -xc 'true'",
        "env PS4=trace SHELLOPTS=xtrace bash -c 'true'",
        "env BASH_COMPAT=3.1 bash -c 'true'",
        "env --file=settings bash -c 'true'",
        "env --argv0=-bash bash -c 'true'",
        "export BASHOPTS=extglob; bash -c 'true'",
    ],
)
def test_startup_or_shell_modes_keep_opaque_floor(command):
    result = classify(command, "typed")
    assert (result.cls, result.rejected) == ("destructive", False), result
    assert OPAQUE in result.reasons
    assert FAILURE not in result.reasons


@pytest.mark.parametrize("options", ["-kc", "-c -k", "-o keyword -c", "-ks <<<"])
def test_keyword_mode_respects_protected_assignments(options):
    result = classify(f"bash {options} 'printenv harmless SUDO_PROMPT=x'")
    assert result.rejected, result
    assert "assignment to SUDO_PROMPT is rejected" in result.reasons
    assert OPAQUE in result.reasons
    assert FAILURE not in result.reasons


@pytest.mark.parametrize(("commands", "siblings"), [(1000, 3), (682, 2)])
def test_sibling_walks_share_the_classification_allowance(commands, siblings):
    payload = ":;" * commands
    single = f"bash -c '{payload}'"
    combined = ";".join([single] * siblings)
    outer_work = walk(combined).work
    payload_work = walk(payload).work
    assert walk(single).work + payload_work <= MAX_WORK
    assert 0 < outer_work < MAX_WORK
    assert payload_work < MAX_WORK < outer_work + siblings * payload_work
    if siblings == 2:
        # Both child walks together fit. This case needs the outer walk's charge.
        assert siblings * payload_work <= MAX_WORK

    one = classify(single)
    result = classify(combined)
    assert ((one.cls, one.rejected), (result.cls, result.rejected)) == (
        ("mutating", False),
        ("privileged", True),
    ), (one, result)
    assert OPAQUE not in one.reasons
    assert FAILURE not in one.reasons
    assert FAILURE in result.reasons
    assert any("work budget" in reason for reason in result.reasons), result


def test_deep_text_nesting_finishes():
    # Each heredoc adds a level without multiplying quotes or string escapes.
    command = "true\n"
    for level in range(80):
        delimiter = f"LEVEL_{level}"
        command = f"bash <<{delimiter!r}\n{command}{delimiter}\n"
    started = time.monotonic()
    result = classify(command)
    assert time.monotonic() - started < 5
    assert (result.cls, result.rejected) == ("privileged", True), result
    assert FAILURE in result.reasons
    assert any("budget" in reason for reason in result.reasons), result
