"""Public Ubuntu 26.04 policy verdicts for reviewed text operands and forwarding."""

import shlex

import pytest

from nl_shell import gate

OPAQUE = "runs code the gate cannot read"
LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
PROTECTED = "assignment to SUDO_PROMPT is rejected"


def classify(command, origin="proposal"):
    result = gate.classify(command, origin=origin, target_id="ubuntu-26.04")
    return result


def assert_policy(result, cls, rejected, *reasons, opaque=False):
    assert "could not class" not in result.reasons
    assert (result.cls, result.rejected) == (cls, rejected)
    assert (OPAQUE in result.reasons) is opaque
    for reason in reasons:
        assert any(reason in actual for actual in result.reasons), result


@pytest.mark.parametrize(
    ("text", "cls", "rejected", "reason", "opaque"),
    [
        ("-S 'true'", "mutating", False, "not allowlisted", False),
        (r"-S '\_sudo\_-i'", "privileged", True, "opens a shell", False),
        ("--split-string='sudo -i'", "privileged", True, "opens a shell", False),
        (r"""-S 'sudo "-p\_prompt" true'""", "privileged", True, "prompt option", False),
        (r"""-S '"sudo\_-i"'""", "mutating", False, "not allowlisted", False),
        ("-S sudo true", "privileged", False, "requests elevation", False),
        ("-S '${X}'", "destructive", False, OPAQUE, True),
        ("""-S '"true'""", "destructive", False, OPAQUE, True),
    ],
)
def test_env_split(text, cls, rejected, reason, opaque):
    assert_policy(classify(f"env {text}"), cls, rejected, reason, opaque=opaque)


@pytest.mark.parametrize("builtin", ["declare -i", "typeset -i", "local -i", "let"])
@pytest.mark.parametrize("resolved", [True, False])
def test_arithmetic_operands(builtin, resolved):
    operand = "n=1+2" if resolved else "'n=a[$v]'"
    result = classify(f"{builtin} {operand}")
    if not resolved:
        assert_policy(result, "destructive", True, "unparseable proposal", opaque=True)
    elif builtin == "let":
        assert_policy(result, "mutating", False, "not allowlisted")
    else:
        assert_policy(result, "session-altering", False, "variable assignment")


@pytest.mark.parametrize(
    ("command", "cls", "reason"),
    [
        ("unset -v '{name}'", "session-altering", "session builtin"),
        ("test -v '{name}'", "mutating", "not allowlisted"),
        ("[ -v '{name}' ]", "mutating", "not allowlisted"),
        ("printf -v '{name}' %s value", "mutating", "not allowlisted"),
        ("read '{name}'", "mutating", "not allowlisted"),
        ("read -a '{name}'", "mutating", "not allowlisted"),
        ("mapfile -n 1 '{name}'", "mutating", "not allowlisted"),
        ("readarray -n 1 '{name}'", "mutating", "not allowlisted"),
        ("getopts v '{name}' -v", "mutating", "not allowlisted"),
        ("wait -n -p '{name}' 123", "mutating", "not allowlisted"),
        ("declare '{name}=x'", "session-altering", "variable assignment"),
    ],
)
@pytest.mark.parametrize("resolved", [True, False])
def test_subscripted_names(command, cls, reason, resolved):
    name = "a[1]" if resolved else "a[$v]"
    result = classify(command.format(name=name))
    if resolved:
        assert_policy(result, cls, False, reason)
    else:
        assert_policy(result, "destructive", True, "unparseable proposal", reason, opaque=True)


@pytest.mark.parametrize(
    ("command", "origin"),
    [
        ("declare -i n=SUDO_PROMPT=1", "proposal"),
        ("declare -i n=SUDO_PROMPT+=1", "typed"),
        ("declare -i 'n=1,SUDO_PROMPT=1'", "typed"),
        ("let 'SUDO_PROMPT+=1'", "typed"),
        ("let '1,SUDO_PROMPT=1'", "typed"),
    ],
)
def test_explicit_arithmetic_write(command, origin):
    assert_policy(classify(command, origin), "destructive", True, PROTECTED, opaque=True)


def test_arithmetic_session_assignment():
    assert_policy(classify("let PATH=1"), "destructive", True, "assignment to PATH", opaque=True)


@pytest.mark.parametrize("shell", ["sh", LAUNCHER])
@pytest.mark.parametrize("text, args", [("$0", "true"), ('"$@"', "_ true")])
@pytest.mark.parametrize("resolved", [True, False])
def test_command_word_forwarding(shell, text, args, resolved):
    if resolved:
        assert classify(f"{shell} -c '{text}' {args}") == classify("true")
    else:
        result = classify(f"""{shell} -c '{text}' {args.replace("true", '"$v"')}""")
        assert_policy(result, "destructive", False, OPAQUE, opaque=True)


@pytest.mark.parametrize("shell", ["sh", "dash", LAUNCHER])
@pytest.mark.parametrize(
    ("text", "args", "cls", "rejected", "reason"),
    [
        ('"$@"', "-- sudo -i", "privileged", True, "opens a shell"),
        ("$0 -i", "-- sudo", "mutating", False, "not allowlisted"),
    ],
)
def test_command_string_double_dash_is_arg_zero(shell, text, args, cls, rejected, reason):
    assert_policy(classify(f"{shell} -c '{text}' {args}"), cls, rejected, reason)


@pytest.mark.parametrize(
    ("command", "cls", "rejected", "reason"),
    [
        ("sh -c '$0 -i' sudo", "privileged", True, "opens a shell"),
        ("sh -c '$0' ./true", "mutating", False, "outside the system directories"),
        ("sh -c '$0' /bin/../bin/true", "mutating", False, "dot component"),
        ("env -S './true'", "mutating", False, "outside the system directories"),
        (r"find . -exec sh -c '$0 -i' sudo \;", "privileged", True, "opens a shell"),
        ("xargs sh -c '$0 -i' sudo", "privileged", True, "opens a shell"),
        (f"""{LAUNCHER} -s -- sudo -i <<< '"$@"'""", "privileged", True, "forbidden stdin feed"),
    ],
)
def test_forwarded_command_policy(command, cls, rejected, reason):
    assert_policy(classify(command), cls, rejected, reason)


@pytest.mark.parametrize("resolved", [True, False])
def test_bash_stdin_forwarding(resolved):
    word = "true" if resolved else '"$v"'
    result = classify(f"""{LAUNCHER} -s -- {word} <<< '"$@"'""")
    if resolved:
        assert result == classify("true")
    else:
        assert_policy(result, "destructive", False, OPAQUE, opaque=True)


@pytest.mark.parametrize("command", ['''bash -c '"$@"' _ "$v"''', f"{LAUNCHER} script true"])
def test_unproven_bash_text(command):
    assert_policy(classify(command), "destructive", False, OPAQUE, opaque=True)


@pytest.mark.parametrize(
    "action, end",
    [(a, r"\;") for a in ("-exec", "-execdir", "-ok", "-okdir")]
    + [(a, "+") for a in ("-exec", "-execdir")],
)
@pytest.mark.parametrize("resolved", [True, False])
def test_find_forwarded_word(action, end, resolved):
    fixed_suffix = " {}" if end == "+" else ""
    invocation = f"sh -c '$0' true{fixed_suffix}" if resolved else """sh -c '"$@"' _ {}"""
    result = classify(f"find . {action} {invocation} {end}")
    assert_policy(result, "destructive", False, "find executes", opaque=not resolved)


def test_xargs_fixed_command_word():
    assert classify("xargs sh -c '$0' true") == classify("true")


def test_xargs_input_supplies_the_command_word():
    assert_policy(classify("""xargs sh -c '"$@"' _"""), "destructive", False, OPAQUE, opaque=True)
    assert_policy(classify("xargs -I% %"), "privileged", True, "unreadable command word")
    assert_policy(classify("xargs ~/bin/tool"), "destructive", False, "indeterminate command")


@pytest.mark.parametrize(
    ("command", "origin", "cls", "rejected", "reason"),
    [
        ('bash -c "sudo -i $x"', "proposal", "privileged", True, "opens a shell"),
        ("""bash -c 'sudo -i $x'""", "typed", "privileged", True, "indeterminate elevation option"),
        ('bash -c "sudo $x"', "proposal", "privileged", True, "indeterminate elevation option"),
        ("""bash -c 'sudo -i'""", "proposal", "privileged", True, "opens a shell"),
        ("""bash -c 'sudo -S true'""", "typed", "privileged", True, "forbidden stdin option"),
        ('bash -c "sud${x}o -i"', "proposal", "destructive", False, OPAQUE),
        ('bash -c "sudo -i $x ("', "proposal", "destructive", False, OPAQUE),
    ],
)
def test_partial_independent_facts(command, origin, cls, rejected, reason):
    assert_policy(classify(command, origin), cls, rejected, reason, opaque=True)


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ("; ".join([":"] * 700), "work budget exceeded"),
        ("env -i " * 128 + "true", "command work budget exhausted"),
    ],
)
@pytest.mark.parametrize("arrangement", ["direct", "split", "direct first", "split first"])
def test_bash_limits_are_shared_with_env_split(payload, reason, arrangement):
    direct = f"{LAUNCHER} -c {shlex.quote(payload)}"
    split = "env -S " + shlex.quote(f'''{LAUNCHER} -c "{payload}"''')
    if arrangement in {"direct", "split"}:
        command = direct if arrangement == "direct" else split
        assert_policy(classify(command), "mutating", False, "not allowlisted")
    else:
        pair = f"{direct}; {split}" if arrangement == "direct first" else f"{split}; {direct}"
        assert classify(pair).as_log() == {
            "class": "privileged",
            "rejected": True,
            "reasons": ["could not class", reason],
        }
