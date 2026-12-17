"""Public Ubuntu 26.04 command policy for immediate text and forwarded argv."""

import shlex

import pytest

from nl_shell import gate

OPAQUE = "runs code the gate cannot read"
WRAPPER = "not allowlisted"
LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
BASH = "/usr/bin/bash --noprofile --norc"


def classify(command, origin="proposal"):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def assert_verdict(command, cls, rejected, *reasons, origin="proposal", opaque=False):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert "could not class" not in result.reasons
    assert (OPAQUE in result.reasons) == opaque, result
    for reason in reasons:
        assert any(reason in detail for detail in result.reasons), result


@pytest.mark.parametrize(
    ("payload", "cls", "rejected", "reason", "opaque"),
    [
        ("true", "mutating", False, WRAPPER, False),
        (r"\_sudo\_-i", "privileged", True, "opens a shell", False),
        ("${X}", "destructive", False, OPAQUE, True),
        ("'true", "destructive", False, OPAQUE, True),
    ],
)
@pytest.mark.parametrize("option", ["-S ", "--split-string ", "--split-string="])
def test_env_split_string(option, payload, cls, rejected, reason, opaque):
    command = f"env {option}{shlex.quote(payload)}"
    assert_verdict(command, cls, rejected, reason, opaque=opaque)


@pytest.mark.parametrize(
    ("command", "inner"),
    [
        ("env -S sudo true", "sudo true"),
        ("env FLAG=1 -S 'sudo -i'", "sudo -i"),
        (r"""env -S 'sudo "\_-i"'""", "sudo ' -i'"),
        ("env -S './tool'", "./tool"),
    ],
)
def test_split_argv_reaches_direct_policy(command, inner):
    direct = classify(inner)
    split = classify(command)
    assert (split.cls, split.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(split.reasons)
    assert OPAQUE not in split.reasons


@pytest.mark.parametrize(
    ("builtin", "cls", "reason"),
    [
        ("declare -i", "session-altering", "variable assignment"),
        ("typeset -i", "session-altering", "variable assignment"),
        ("local -i", "session-altering", "variable assignment"),
        ("let", "mutating", WRAPPER),
    ],
)
@pytest.mark.parametrize("value", ["n=1+2", "n=a[$v]"])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_arithmetic_operand(builtin, cls, reason, value, origin):
    opaque = "$" in value
    command = f"{builtin} {shlex.quote(value)}"
    assert_verdict(
        command,
        "destructive" if opaque else cls,
        opaque and origin == "proposal",
        reason,
        opaque=opaque,
        origin=origin,
    )
    result = classify(command, origin)
    assert any("unparseable" in detail for detail in result.reasons) == opaque


@pytest.mark.parametrize(
    ("form", "cls", "reason"),
    [
        ("unset -v '{name}'", "session-altering", "session builtin"),
        ("test -v '{name}'", "mutating", WRAPPER),
        ("[ -v '{name}' ]", "mutating", WRAPPER),
        ("test ! -v '{name}'", "mutating", WRAPPER),
        ("test -n x -a -v '{name}'", "mutating", WRAPPER),
        ("[ ! -v '{name}' ]", "mutating", WRAPPER),
        ("printf -v '{name}' %s value", "mutating", WRAPPER),
        ("read '{name}'", "mutating", WRAPPER),
        ("read -a '{name}'", "mutating", WRAPPER),
        ("mapfile -n 1 '{name}'", "mutating", WRAPPER),
        ("readarray -n 1 '{name}'", "mutating", WRAPPER),
        ("getopts x '{name}' -x", "mutating", WRAPPER),
        ("wait -p '{name}' 123", "mutating", WRAPPER),
        ("declare '{name}'", "mutating", WRAPPER),
        ("declare '{name}=x'", "session-altering", "variable assignment"),
    ],
)
@pytest.mark.parametrize("name", ["a[1]", "a[$v]"])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_subscripted_name(form, cls, reason, name, origin):
    opaque = "$" in name
    assert_verdict(
        form.format(name=name),
        "destructive" if opaque else cls,
        opaque and origin == "proposal",
        reason,
        opaque=opaque,
        origin=origin,
    )


@pytest.mark.parametrize(
    ("command", "origin", "name", "cls", "rejected", "opaque"),
    [
        ("declare -i n=SUDO_PROMPT=1", "proposal", "SUDO_PROMPT", "session-altering", True, False),
        ("let 'SUDO_PROMPT+=1'", "typed", "SUDO_PROMPT", "destructive", True, True),
        ("let 'n=0,SUDO_ASKPASS=1'", "typed", "SUDO_ASKPASS", "session-altering", True, False),
        ("let 'PATH=1'", "proposal", "PATH", "session-altering", True, False),
    ],
)
def test_explicit_arithmetic_write(command, origin, name, cls, rejected, opaque):
    reason = f"assignment to {name}" + (" is rejected" if name.startswith("SUDO_") else "")
    assert_verdict(command, cls, rejected, reason, origin=origin, opaque=opaque)


def test_let_negative_unresolved_expression():
    assert_verdict("let '-a[$v]'", "destructive", False, WRAPPER, origin="typed", opaque=True)


def test_arithmetic_does_not_clear_other_walker_findings():
    assert_verdict("let n=1+2; : $((v))", "mutating", True, "unparseable proposal: arithmetic")


@pytest.mark.parametrize("launcher", ["sh", LAUNCHER])
@pytest.mark.parametrize(
    ("script", "args", "inner", "reason"),
    [
        ("$0", "true", "true", WRAPPER),
        ('"$@"', "_ true", "true", WRAPPER),
        ("$0 -i", "sudo", "sudo -i", "opens a shell"),
        ('"$@"', "-- sudo -i", "sudo -i", "opens a shell"),
        ("$0", "-- sudo", "--", WRAPPER),
        ('"$@"', "_ ./tool", "./tool", "command word is a path outside the system directories"),
        (
            '"$@"',
            "_ /usr/bin/./true",
            "/usr/bin/./true",
            "command path has a trailing slash or dot component",
        ),
    ],
)
def test_shell_forwarding(launcher, script, args, inner, reason):
    direct = classify(inner)
    assert_verdict(
        f"{launcher} -c {shlex.quote(script)} {args}",
        direct.cls,
        direct.rejected,
        reason,
    )


@pytest.mark.parametrize(
    ("launcher", "script", "args", "cls", "rejected"),
    [
        ("sh -c", "$v", "true", "destructive", False),
        ("bash -c", '"$@"', '_ "$v"', "privileged", True),
        (f"{LAUNCHER} -c", '"$@"', '_ "$v"', "privileged", True),
    ],
)
def test_unresolved_shell_words(launcher, script, args, cls, rejected):
    command = f"{launcher} {shlex.quote(script)} {args}"
    assert_verdict(command, cls, rejected, OPAQUE, opaque=True)


@pytest.mark.parametrize("argument", ["true", '"$v"'])
def test_proven_stdin_forwarding(argument):
    command = f"""{LAUNCHER} -s -- {argument} <<< '"$@"'"""
    if argument == "true":
        assert classify(command) == classify("true")
    else:
        assert_verdict(command, "privileged", True, OPAQUE, "unreadable command word", opaque=True)


def test_proven_stdin_forwards_feed_policy():
    command = f"""{LAUNCHER} -s -- sudo true <<< '"$@"'"""
    assert_verdict(command, "privileged", True, "forbidden stdin feed")


def test_file_backed_script_remains_opaque():
    assert_verdict(f"{LAUNCHER} script.sh true", "destructive", False, OPAQUE, opaque=True)


@pytest.mark.parametrize(
    ("action", "terminator"),
    [
        ("-exec", r"\;"),
        ("-execdir", r"\;"),
        ("-ok", r"\;"),
        ("-okdir", r"\;"),
        ("-exec", "+"),
        ("-execdir", "+"),
    ],
)
@pytest.mark.parametrize("fixed", [True, False])
def test_find_forwarding(action, terminator, fixed):
    if fixed:
        child = "sh -c '$0' true" + (" {}" if terminator == "+" else "")
    else:
        child = """sh -c '"$@"' _ {}"""
    command = f"find . {action} {child} {terminator}"
    assert_verdict(
        command,
        "destructive" if fixed else "privileged",
        not fixed,
        "find executes a command",
        *(["unreadable command word"] if not fixed else []),
        opaque=not fixed,
    )


@pytest.mark.parametrize(
    ("command", "cls", "rejected", "opaque"),
    [
        ("xargs sh -c '$0' true", "mutating", False, False),
        ("""xargs sh -c '"$@"' _""", "privileged", True, True),
        ("xargs -I% %", "privileged", True, False),
    ],
)
def test_xargs_forwarding(command, cls, rejected, opaque):
    reason = "unreadable command word" if rejected else WRAPPER
    assert_verdict(command, cls, rejected, reason, opaque=opaque)


@pytest.mark.parametrize(
    "command",
    ["find . -exec sh -c '$0 -i' sudo {} +", "xargs sh -c '$0 -i' sudo"],
)
def test_wrappers_keep_forwarded_elevation(command):
    assert_verdict(command, "privileged", True, "opens a shell")


@pytest.mark.parametrize(
    ("script", "cls", "rejected", "reasons"),
    [
        ("sudo -i $x", "privileged", True, ("opens a shell", "indeterminate elevation option")),
        ("sudo -S $x", "privileged", True, ("forbidden stdin option",)),
        ("sudo -i", "privileged", True, ("opens a shell",)),
        ("sudo --unknown", "privileged", True, ("indeterminate elevation option",)),
        ("sudo true $x", "privileged", True, ("unreadable elevated argv",)),
        ("sud${x}o -i", "destructive", False, ()),
        ("sudo -i $x (", "destructive", False, ()),
    ],
)
def test_partial_bash_policy(script, cls, rejected, reasons):
    assert_verdict(f"bash -c {shlex.quote(script)}", cls, rejected, *reasons, opaque=True)


@pytest.mark.parametrize("launcher", ["sh", LAUNCHER])
@pytest.mark.parametrize("origin", ["typed", "proposal"])
def test_forwarded_exit_trap(launcher, origin):
    assert_verdict(
        f"""{launcher} -c '"$@"' _ trap 'echo exit' EXIT""",
        "destructive",
        False,
        "session builtin",
        opaque=True,
        origin=origin,
    )


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("; ".join([":"] * 685), "work budget exceeded"),
        ("env -i " * 128 + "true", "command work budget exhausted"),
    ],
    ids=["walker", "command"],
)
def test_shared_allowances(text, reason):
    # The only double quoting here belongs to env's split grammar.
    plain = f"{LAUNCHER} -c {shlex.quote(text)}"
    split = f"""/usr/bin/env -S '-i LC_MESSAGES=C {BASH} -c "{text}"'"""
    ordinary = gate.Result("mutating", (WRAPPER,), False)
    exhausted = gate.Result("privileged", ("could not class", reason), True)
    assert (classify(plain), classify(split), classify(f"{plain}; {split}")) == (
        ordinary,
        ordinary,
        exhausted,
    )
