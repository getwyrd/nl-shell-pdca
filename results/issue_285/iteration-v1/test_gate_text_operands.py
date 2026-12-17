"""Reviewed text operands through the public Ubuntu 26.04 classifier."""

import shlex

import pytest

from nl_shell import gate

OPAQUE = "runs code the gate cannot read"
FLOOR = "not allowlisted"
SHELL = "opens a shell"
LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
FIND_ACTIONS = [(flag, r"\;") for flag in ("-exec", "-execdir", "-ok", "-okdir")]
FIND_ACTIONS += [("-exec", "+"), ("-execdir", "+")]


def classify(command):
    return gate.classify(command, origin="proposal", target_id="ubuntu-26.04")


def expect(command, cls, *, rejected=False, reasons=(FLOOR,), opaque=False):
    result = classify(command)
    assert (result.cls, result.rejected) == (cls, rejected), (command, result)
    assert set(reasons) <= set(result.reasons), (command, result)
    assert (OPAQUE in result.reasons) == opaque, (command, result)
    if cls == "mutating" and not rejected and reasons == (FLOOR,) and not opaque:
        assert result == classify("true"), (command, result)


@pytest.mark.parametrize("option", ["-S", "--split-string"])
@pytest.mark.parametrize(
    ("text", "cls", "rejected", "reasons", "opaque"),
    [
        ("true", "mutating", False, (FLOOR,), False),
        ("sudo true", "privileged", False, ("requests elevation",), False),
        (r'"sudo\_-i"', "mutating", False, (FLOOR,), False),
        (r"\_sudo\_-i", "privileged", True, (SHELL,), False),
        (r"sudo\_-i # ignored", "privileged", True, (SHELL,), False),
        ("${X}", "destructive", False, (FLOOR,), True),
        ("'true", "destructive", False, (FLOOR,), True),
    ],
)
def test_env_split(option, text, cls, rejected, reasons, opaque):
    expect(
        f"env {option} {shlex.quote(text)}", cls, rejected=rejected, reasons=reasons, opaque=opaque
    )


def test_env_split_preserves_explicit_trailing_arguments():
    expect("env -S sudo true", "privileged", reasons=("requests elevation",))


@pytest.mark.parametrize("builtin", ["declare -i", "typeset -i", "local -i", "let"])
@pytest.mark.parametrize("resolved", [True, False])
def test_arithmetic(builtin, resolved):
    if resolved:
        cls = "mutating" if builtin == "let" else "session-altering"
        expect(f"{builtin} 'n=1+2'", cls)
    else:
        expect(f"{builtin} 'n=a[$v]'", "destructive", rejected=True, opaque=True)


def test_arithmetic_protected_assignment():
    expect(
        "declare -i n=SUDO_PROMPT=1",
        "destructive",
        rejected=True,
        reasons=("assignment to SUDO_PROMPT is rejected",),
        opaque=True,
    )


@pytest.mark.parametrize(
    ("template", "cls", "reason"),
    [
        ("unset -v '{}'", "session-altering", "session builtin"),
        ("test -v '{}'", "mutating", FLOOR),
        ("[ -v '{}' ]", "mutating", FLOOR),
        ("printf -v '{}' %s x", "mutating", FLOOR),
        ("read -r '{}'", "mutating", FLOOR),
        ("read -a '{}'", "mutating", FLOOR),
        ("mapfile -t '{}'", "mutating", FLOOR),
        ("readarray -t '{}'", "mutating", FLOOR),
        ("getopts a '{}' -a", "mutating", FLOOR),
        ("wait -n -p '{}' 123", "mutating", FLOOR),
        ("declare '{}'", "mutating", FLOOR),
        ("declare '{}=x'", "session-altering", "variable assignment"),
    ],
)
@pytest.mark.parametrize("resolved", [True, False])
def test_subscripted_names(template, cls, reason, resolved):
    if resolved:
        expect(template.format("a[1]"), cls, reasons=(reason,))
    else:
        expect(
            template.format("a[$v]"), "destructive", rejected=True, reasons=(reason,), opaque=True
        )


@pytest.mark.parametrize("launcher", ["sh", LAUNCHER])
@pytest.mark.parametrize(
    ("arguments", "cls", "rejected", "reason", "opaque"),
    [
        ("'$0' true", "mutating", False, FLOOR, False),
        ("""'"$@"' _ true""", "mutating", False, FLOOR, False),
        ("""'"$@"' _ "$v" """, "destructive", False, FLOOR, True),
        ("""'$0' "$v" """, "destructive", False, FLOOR, True),
        ("'$0 -i' sudo", "privileged", True, SHELL, False),
    ],
)
def test_command_string_runtime_words(launcher, arguments, cls, rejected, reason, opaque):
    expect(f"{launcher} -c {arguments}", cls, rejected=rejected, reasons=(reason,), opaque=opaque)


@pytest.mark.parametrize(
    ("command", "cls", "rejected", "reason", "opaque"),
    [
        ("""bash -c '"$@"' _ "$v" """, "destructive", False, FLOOR, True),
        (f"""{LAUNCHER} -s -- true <<< '"$@"'""", "mutating", False, FLOOR, False),
        (f"""{LAUNCHER} -s -- "$v" <<< '"$@"'""", "destructive", False, FLOOR, True),
        (f"{LAUNCHER} script true", "destructive", False, FLOOR, True),
        ("/tmp/sh -c '$0' true", "destructive", False, FLOOR, True),
        ("/tmp/env -S true", "destructive", False, FLOOR, True),
        ("xargs sh -c '$0' true", "mutating", False, FLOOR, False),
        ("""xargs sh -c '"$@"' _""", "destructive", False, FLOOR, True),
        ("xargs -I% %", "privileged", True, "unreadable command word", False),
    ],
)
def test_other_runtime_words(command, cls, rejected, reason, opaque):
    expect(command, cls, rejected=rejected, reasons=(reason,), opaque=opaque)


@pytest.mark.parametrize(("action", "terminator"), FIND_ACTIONS)
@pytest.mark.parametrize(
    ("arguments", "cls", "rejected", "reasons", "opaque"),
    [
        ("'$0' true", "destructive", False, (), False),
        ("""'"$@"' _""", "destructive", False, (), True),
        ("'$0 -i' sudo", "privileged", True, (SHELL,), False),
    ],
)
def test_find_forwarded_word(action, terminator, arguments, cls, rejected, reasons, opaque):
    expect(
        f"find . {action} sh -c {arguments} {{}} {terminator}",
        cls,
        rejected=rejected,
        reasons=("find executes a command", *reasons),
        opaque=opaque,
    )


@pytest.mark.parametrize(
    ("command", "cls", "rejected", "reasons"),
    [
        ('bash -c "sudo -i $x"', "privileged", True, (SHELL,)),
        ('bash -c "sud${x}o -i"', "destructive", False, (FLOOR,)),
        ('bash -c "sudo -i $x ("', "destructive", False, (FLOOR,)),
    ],
)
def test_partial_bash(command, cls, rejected, reasons):
    expect(command, cls, rejected=rejected, reasons=reasons, opaque=True)


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ("; ".join([":"] * 679), "work budget exceeded"),
        ("env -i " * 128 + "true", "command work budget exhausted"),
    ],
    ids=["walker", "command"],
)
@pytest.mark.parametrize("mode", ["direct", "split", "aggregate"])
def test_shared_nested_budgets(payload, reason, mode):
    launcher = f"{LAUNCHER} -c {shlex.quote(payload)}"
    split = f"env -S {shlex.quote(launcher)}"
    if mode == "aggregate":
        result = classify(f"{launcher}; {split}")
        assert (result.cls, result.rejected, result.reasons) == (
            "privileged",
            True,
            ("could not class", reason),
        )
    else:
        expect(launcher if mode == "direct" else split, "mutating")
