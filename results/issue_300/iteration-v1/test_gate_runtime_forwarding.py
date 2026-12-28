"""Shell scripts that only run their own arguments: `"$@"` and `$0`.

The tests classify text and never execute it. Expectations come from the direct form of the
command, or from spec policy-gate/v1 §4 and §4.1.
"""

import shlex
from pathlib import Path

import pytest

from nl_shell import gate
from nl_shell.gate import parse, rules, vectors

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"
NA = "not allowlisted"
FIND = "find executes a command"
AT = "'\"$@\"'"
SHELLS = ["sh", "dash", "/usr/bin/sh", "/bin/dash", LAUNCHER]


@pytest.fixture(params=gate.ORIGINS)
def origin(request):
    return request.param


@pytest.fixture(params=SHELLS)
def shell(request):
    return request.param


def classify(command, origin="typed"):
    result = gate.classify(command, target_id="ubuntu-26.04", origin=origin)
    assert gate.COULD_NOT_CLASS not in result.reasons
    return result


def same_as_direct(command, direct, origin):
    """The direct verdict, plus only the wrapper's own `mutating` reason."""
    result, control = classify(command, origin), classify(direct, origin)
    assert (result.cls, result.rejected) == (control.cls, control.rejected)
    assert set(result.reasons) == {*control.reasons, NA}
    return result


def stays_opaque(command, origin):
    result = classify(command, origin)
    assert gate.parse.RANK[result.cls] >= gate.parse.RANK["destructive"]
    assert OPAQUE in result.reasons
    return result


# --- proven argv ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "tail",
    [
        "'$0' true",
        "'\"$0\"' true",
        "' $0 ' true",
        "'$0' true ignored $x",
        "'\"$@\"' -- true",
        "'\"$@\"' '' true",
        "'\"$@\"' \"$?\" true",
        "'\"$@\"' \"x$#\" true",
    ],
)
def test_forwarded_true_is_the_direct_true(shell, tail, origin):
    result = classify(f"{shell} -c {tail}", origin)
    assert result == classify("true", origin)
    assert (result.cls, result.rejected, result.reasons) == ("mutating", False, (NA,))


@pytest.mark.parametrize(
    ("tail", "direct"),
    [
        ("'$0 -i' sudo", "sudo -i"),
        ("'$0 -S true' sudo", "sudo -S true"),
        ("'\"$@\"' -- sudo -S true", "sudo -S true"),
        ("'\"$@\"' -- sudo ls", "sudo ls"),
        ("'\"$@\"' -- rm -r build", "rm -r build"),
        ("'\"$0\" -r \"a b\"' rm", "rm -r 'a b'"),
        ("'\"$@\"' -- /tmp/x", "/tmp/x"),
        ("'\"$@\"' -- /usr/bin/../bin/true", "/usr/bin/../bin/true"),
        ("'\"$@\"' -- env SUDO_PROMPT=x true", "env SUDO_PROMPT=x true"),
        ("'\"$@\"' -- rm $x", "rm $x"),
        ("'\"$@\"' -- env $x true", "env $x true"),
        ("'\"$@\"' -- cd /tmp", "cd /tmp"),
        ("'\"$@\"' -- sudo ls <<< x", "sudo ls <<< x"),
        ("'$0 ls' sudo <<< x", "sudo ls <<< x"),
        ("'\"$@\"' -- true >/dev/fd/3", "true >/dev/fd/3"),
    ],
)
def test_forwarded_command_gets_its_direct_verdict(shell, tail, direct, origin):
    same_as_direct(f"{shell} -c {tail}", direct, origin)


def test_forbidden_sudo_option_and_feed(shell, origin):
    option = classify(f"{shell} -c {AT} -- sudo -S true", origin)
    feed = classify(f"{shell} -c {AT} -- sudo ls <<< x", origin)
    for result, reason in ((option, "forbidden stdin option"), (feed, "forbidden stdin feed")):
        assert (result.cls, result.rejected) == ("privileged", True)
        assert reason in result.reasons
        assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    ("command", "reason"),
    [
        ("export SUDO_PROMPT=x", "assignment to SUDO_PROMPT is rejected"),
        ("command export SUDO_ASKPASS=x", "assignment to SUDO_ASKPASS is rejected"),
        ("export \"$x\"", "declaration with an operand the gate cannot name"),
    ],
)
def test_forwarded_declaration_keeps_its_rejection(command, reason, origin):
    for text in (command, f"sh -c {AT} -- {command}"):
        result = classify(text, origin)
        assert result.rejected
        assert reason in result.reasons


def test_forwarded_unset_is_not_a_declaration():
    # A proposal is rejected for the direct form only.
    result = classify(f"sh -c {AT} -- unset \"$x\"")
    assert (result.cls, result.rejected) == ("session-altering", False)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("stored", ["eval ls", "trap ls EXIT", "alias a=ls", ". ./f"])
def test_forwarded_stored_code_stays_opaque(shell, stored, origin):
    stays_opaque(f"{shell} -c {AT} -- {stored}", origin)


@pytest.mark.parametrize("code", ["sh -c ls", "python3 -c x", "bash <<< ls"])
def test_forwarded_code_stays_opaque(code, origin):
    stays_opaque(f"sh -c {AT} -- {code}", origin)


def test_forwarding_nests(origin):
    for inner in (f"sh -c {AT} -- sudo -S true", f"{LAUNCHER} -c 'sudo -S true'"):
        result = classify(f"sh -c {AT} -- {inner}", origin)
        assert (result.cls, result.rejected) == ("privileged", True)
        assert "forbidden stdin option" in result.reasons
        assert OPAQUE not in result.reasons
    stays_opaque(f"sh -c {AT} -- sh -c {AT} $v true", origin)
    inside = shlex.quote(f"sh -c {AT} -- true")
    assert classify(f"{LAUNCHER} -c {inside}", origin) == classify("true", origin)


# --- unproven argv -------------------------------------------------------------------


@pytest.mark.parametrize(
    "tail",
    [
        # The discarded slot may be several arguments, or none.
        "'\"$@\"' $v true",
        "'\"$@\"' * true",
        "'\"$@\"' {a,b} true",
        "'\"$@\"' \"${a[@]}\" true",
        "'\"$@\"' \"$@\" true",
        "'\"$@\"' \"${v:-$@}\" true",
        # In bash a nameref to `a[@]` makes even this several arguments.
        "'\"$@\"' \"$v\" true",
        # The command is missing or unknown.
        "'\"$@\"'",
        "'\"$@\"' true",
        "'\"$@\"' -- $v",
        "'\"$@\"' -- \"$v\" true",
        "'\"$@\"' -- ''",
        "'$0'",
        "'$0' $v",
        "'\"$0\"' \"$v\"",
        "'\"$0\"' ''",
        # An unquoted $0 is split and globbed.
        "'$0' 'rm -r'",
        "'$0' '/bin/r*'",
        "'$0' ''",
        # Not a reviewed script.
        "'exec \"$@\"' -- true",
        "'\"$@\"; true' -- true",
        "'\"$@\" &' -- true",
        "'! \"$@\"' -- true",
        "'(\"$@\")' -- true",
        "'\"$@\" # x' -- true",
        "'\"$@\" x' -- true",
        "'\"$@\" >f' -- true",
        "'\"${@}\"' -- true",
        "'$@' -- true",
        "'\"$*\"' -- true",
        "'\"$1\"' -- true",
        "'\"$0\"x' true",
        "'$0 \"$@\"' true",
        "'$0 $x' true",
        "'$0 *' true",
        "'$0 >f' true",
        "'$0; true' true",
        "'$0 <<< x' true",
        "'set -- rm; \"$@\"' -- true",
        "'IFS=u; $0' sudo",
        "'X=y \"$@\"' -- true",
        # The option grammar outside the reviewed form.
        "-e '\"$@\"' -- true",
        "-- '\"$@\"' -- true",
    ],
)
def test_unproven_forwarding_stays_opaque(tail, origin):
    for shell in ("sh", "dash"):
        stays_opaque(f"{shell} -c {tail}", origin)
    if tail not in ("'\"$@\"'", "'$0'"):  # one operand is a literal command string, #291
        stays_opaque(f"{LAUNCHER} -c {tail}", origin)


@pytest.mark.parametrize(
    "command",
    [
        "zsh -c '$0' true",
        "ksh -c '$0' true",
        "static-sh -c '$0' true",
        "bash -c '$0' true",
        "/tmp/sh -c '$0' true",
        "./sh -c '$0' true",
        "/usr/bin/../../tmp/sh -c '$0' true",
        "/usr/bin/../bin/sh -c '$0' true",
        "sh -e -c '$0' true",
        "sh(){ :; }; sh -c '$0' true",
        "X=y sh -c '$0' true",
        "alias sh=x; sh -c '$0' true",
        "hash -p /tmp/x sh; sh -c '$0' true",
        "eval \"$x\"; sh -c '$0' true",
        "export PATH=/tmp; sh -c '$0' true",
        "read PATH; sh -c '$0' true",
        "unset PATH; sh -c '$0' true",
        "export PATH=/tmp; find . -exec /bin/sh -c '$0' true \\;",
        "env sh -c '$0' true",
        "env PATH=/tmp sh -c '$0' true",
        "nice sh -c '$0' true",
        "sudo sh -c '$0' true",
        f"X=y {LAUNCHER} -c '$0' true",
        f"/usr/bin/env -i PATH=. /usr/bin/bash --noprofile --norc -c '$0' true",
        f"{LAUNCHER} -c 'true' arg",
        f"{LAUNCHER} -s arg <<< 'true'",
    ],
)
def test_unproven_shell_stays_opaque(command, origin):
    stays_opaque(command, origin)


def test_changed_path_does_not_affect_an_absolute_shell(origin):
    result = classify("export PATH=/tmp; /usr/bin/sh -c '$0' true", origin)
    assert result.cls == "session-altering"
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("write", ["export LD_PRELOAD=/x", "read GLIBC_TUNABLES"])
def test_loader_variable_keeps_the_floor(shell, write, origin):
    stays_opaque(f"{write}; {shell} -c {AT} -- true", origin)
    stays_opaque(f"{write}; {LAUNCHER} -s -- /usr/bin/true <<< {AT}", origin)
    result = stays_opaque(f"{write}; {shell} -c '$0 -S true' sudo", origin)
    assert result.rejected
    assert "forbidden stdin option" in result.reasons


# --- a script on the clean launcher's fd 0 --------------------------------------------


@pytest.mark.parametrize("feed", [f"<<< {AT}", "<<'EOF'\n\"$@\"\nEOF"])
def test_stdin_forwarding(feed, origin):
    result = classify(f"{LAUNCHER} -s -- /usr/bin/true {feed}", origin)
    assert result == classify("true", origin)


@pytest.mark.parametrize(
    "tail",
    [
        f"-s -- true <<< {AT}",
        f"-s -- /usr/bin/cat <<< {AT}",
        f"-s -- /usr/bin/true x <<< {AT}",
        f"-s -- $v /usr/bin/true <<< {AT}",
        f"-s /usr/bin/true <<< {AT}",
        "-s -- /usr/bin/true <<< '$0'",
        "-s -- /usr/bin/true <<< '\"$@\"; true'",
        "-s -- /usr/bin/true <<< \"$x\"",
        "-s -- /usr/bin/true <<EOF\n\"$@\"\nEOF",
        f"-s -- /usr/bin/true <<< {AT} <file",
        f"-s -- /usr/bin/true <<< {AT} 1>&0",
        "-s -- /usr/bin/true",
    ],
)
def test_unproven_stdin_forwarding(tail, origin):
    stays_opaque(f"{LAUNCHER} {tail}", origin)


def test_stdin_forwarding_to_sudo_keeps_both_reasons(origin):
    result = stays_opaque(f"{LAUNCHER} -s -- /usr/bin/sudo ls <<< {AT}", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons


# --- find and xargs -------------------------------------------------------------------

ACTIONS = ["-exec", "-execdir", "-ok", "-okdir"]


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("tail", ["'$0' true", "'\"$@\"' _ true {}", "'\"$@\"' {} true"])
def test_find_forwards_a_fixed_command(shell, action, tail, origin):
    result = classify(f"find . {action} {shell} -c {tail} \\;", origin)
    assert (result.cls, result.rejected) == ("destructive", False)
    assert set(result.reasons) == {NA, FIND}


@pytest.mark.parametrize("action", ACTIONS)
def test_find_forwards_sudo(action, origin):
    result = classify(f"find . {action} sh -c {AT} _ sudo -S {{}} \\;", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin option" in result.reasons
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("tail", ["{}", "_ {}", "$v true", "* true", '"${a[@]}" true', "_"])
def test_find_file_name_is_no_command(shell, action, tail, origin):
    result = stays_opaque(f"find . {action} {shell} -c {AT} {tail} \\;", origin)
    assert FIND in result.reasons


@pytest.mark.parametrize("action", ["-exec", "-execdir"])
def test_find_batch_terminator_is_no_command(shell, action, origin):
    for tail in ("{} +", "_ {} +"):
        result = stays_opaque(f"find . {action} {shell} -c {AT} {tail}", origin)
        assert FIND in result.reasons
    fixed = classify(f"find . {action} {shell} -c '$0' /usr/bin/true {{}} +", origin)
    assert (fixed.cls, fixed.rejected) == ("destructive", False)
    assert set(fixed.reasons) == {NA, FIND}


@pytest.mark.parametrize("braces", ["{}", "'{}'"])
def test_find_reads_on_after_a_batch(braces, origin):
    # The `+` ends the first action, so the second one is an action too, not its argument.
    batch = f"find . -exec sh -c {AT} _ true {braces} + -exec sudo -S true \\;"
    result = classify(batch, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin option" in result.reasons
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        "find . -exec sh -c '$0' true",  # no terminator
        "find $d -exec sh -c '$0' true \\;",  # $d may add an action
        "find . -exec sh -c '$0' true $v \\;",  # $v may end this one
        "/tmp/find . -exec sh -c '$0' true \\;",
        "export PATH=/tmp; find . -exec sh -c '$0' true \\;",
    ],
)
def test_unproven_find_argv(command, origin):
    stays_opaque(command, origin)


@pytest.mark.parametrize(
    "tail",
    [
        "xargs {shell} -c '$0' true",
        "xargs -0 -n1 {shell} -c '\"$@\"' _ true",
        "xargs -0 -I% {shell} -c '\"$@\"' _ true %",
        "xargs -I% {shell} -c '\"$@\"' % true",
        "xargs -I {{}} {shell} -c '\"$@\"' {{}} true x{{}}",
    ],
)
def test_xargs_forwards_a_fixed_command(shell, tail, origin):
    assert classify(tail.format(shell=shell), origin) == classify("true", origin)


@pytest.mark.parametrize(
    "tail",
    [
        "xargs {shell} -c '\"$@\"'",
        "xargs {shell} -c '\"$@\"' _",
        "xargs {shell} -c '$0'",
        "xargs {shell} -c '\"$@\"' $v true",
        "xargs {shell} -c '\"$@\"' * true",
        "xargs {shell} -c '\"$@\"' \"${{a[@]}}\" true",
        "xargs -I% {shell} -c '\"$@\"' _ %",
        "xargs -I% {shell} -c '$0 %' true",
        "xargs -I% {shell} -c '\"$@\"' %$v true",
        "xargs -I {{}} {shell} -c '\"$@\"' {{}}{{a,b}} true",
        # With -n1 last, xargs drops the replacement and gives env the input to run.
        "xargs -I% -n1 {shell} -c '\"$@\"' _ env",
        "xargs -I \"$m\" {shell} -c '\"$@\"' _ true",
        "xargs -n $n {shell} -c '\"$@\"' _ true",
        "/tmp/xargs {shell} -c '\"$@\"' _ true",
    ],
)
def test_xargs_input_is_no_command(shell, tail, origin):
    stays_opaque(tail.format(shell=shell), origin)


def test_xargs_input_reaches_the_forwarded_command(origin):
    result = classify(f"xargs sh -c {AT} _ env", origin)
    direct = classify("xargs env", origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(direct.reasons) <= set(result.reasons)


# --- shared work limits ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("budget", "allowance", "reason"),
    [
        (parse.WalkBudget, "remaining", "work budget exceeded"),
        (rules.CommandBudget, "remaining", "command work budget exhausted"),
    ],
)
@pytest.mark.parametrize(
    "single",
    [
        f"sh -c {AT} -- true",
        f"{LAUNCHER} -c {AT} -- true",
        f"{LAUNCHER} -s -- /usr/bin/true <<< {AT}",
        f"sh -c {AT} -- {LAUNCHER} -c 'true; true; true'",
    ],
)
def test_forwarding_shares_the_allowance(monkeypatch, budget, allowance, reason, single, origin):
    # Find what one form really costs, then allow that and a root for two of them.
    spent = []

    def run(command, start):
        made = []

        def create():
            made.append(real(start))
            return made[-1]

        real = budget
        module = parse if budget is parse.WalkBudget else rules
        with monkeypatch.context() as patch:
            patch.setattr(module, budget.__name__, create)
            result = gate.classify(command, target_id="ubuntu-26.04", origin=origin)
        spent.append(start - getattr(made[0], allowance))
        return result

    pair = f"{single}; {single}"
    full = budget().remaining
    assert run(single, full) == run(pair, full) == classify("true", origin)
    one, two = spent
    assert one < two
    assert run(single, two - 1) == classify("true", origin)
    assert run(pair, two) == classify("true", origin)
    exhausted = run(pair, two - 1)
    assert (exhausted.cls, exhausted.rejected) == ("privileged", True)
    assert exhausted.reasons == (gate.COULD_NOT_CLASS, reason)


def test_forwarded_assessments_exhaust_the_command_allowance(origin):
    # The real allowance: each form fits alone.
    single = f"sh -c {AT} -- " + "env -i " * 120 + "true"
    assert classify(single, origin) == classify("true", origin)
    result = gate.classify(f"{single}; {single}; {single}", target_id="ubuntu-26.04", origin=origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons == (gate.COULD_NOT_CLASS, "command work budget exhausted")


def test_deep_forwarding_is_bounded(origin):
    command = f"sh -c {AT} -- " * 400 + "true"
    result = gate.classify(command, target_id="ubuntu-26.04", origin=origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons[0] == gate.COULD_NOT_CLASS
    assert "budget" in result.reasons[1]


# --- shipped vectors ------------------------------------------------------------------


@pytest.mark.parametrize(
    "command",
    [
        f"sh -c {AT} -- true",
        f"find . -exec sh -c {AT} {{}} +",
        f"find . -execdir sh -c {AT} {{}} +",
    ],
)
def test_shipped_vector(command):
    path = Path(__file__).parents[1] / "targets/ubuntu-26.04" / vectors.VECTORS_FILE
    vector = next(v for v in vectors.load(path) if v.command == command)
    result = classify(command, vector.origin)
    assert (result.cls, result.rejected) == (vector.cls, vector.rejected)
    assert any(vector.reason in r for r in result.reasons)
