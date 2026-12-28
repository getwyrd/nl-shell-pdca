"""Decision B′ (spec ``policy-gate/v1`` §4.1): facts added to the unreadable-code floor."""

import shutil

import bashwalker
import pytest

from nl_shell import gate, targets
from nl_shell.gate import parse

OPAQUE = "runs code the gate cannot read"
NA = "not allowlisted"
STDIN = "forbidden stdin option"
ARGV = "unreadable elevated argv"
ELEVATES = "requests elevation"
SHELL = "opens a shell"
FLOOR = ("destructive", False, (NA, OPAQUE))
LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c"

both_origins = pytest.mark.parametrize("origin", ["typed", "proposal"])


def classify(command, origin="typed"):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def verdict(command, origin):
    result = classify(command, origin)
    return result.cls, result.rejected, result.reasons


# --- Rule 1: complete text -----------------------------------------------------------


@both_origins
@pytest.mark.parametrize("shell", ["bash", "rbash", "/usr/bin/bash"])
@pytest.mark.parametrize(
    ("text", "reason", "rejected"),
    [
        ("sudo -S $x", STDIN, {"typed", "proposal"}),
        ('sudo /usr/bin/true "$x"', ARGV, {"proposal"}),
        ("/opt/sudo -S $x", STDIN, {"typed", "proposal"}),
    ],
)
def test_complete_text_adds_the_direct_verdict(origin, shell, text, reason, rejected):
    direct = classify(text, origin)
    result = classify(f"{shell} -c '{text}'", origin)
    assert (result.cls, result.rejected) == ("privileged", origin in rejected)
    assert (direct.cls, direct.rejected) == (result.cls, result.rejected)
    assert {NA, OPAQUE, *direct.reasons} == set(result.reasons)
    assert (reason in result.reasons) == (origin in rejected)


@both_origins
def test_wholly_literal_controls(origin):
    for command in ("sudo -S true", f"{LAUNCHER} 'sudo -S true'"):
        control = classify(command, origin)
        assert (control.cls, control.rejected) == ("privileged", True)
        assert STDIN in control.reasons
    # Without the expansion the elevated argv is readable, so that reason came from it.
    for command in ("sudo /usr/bin/true x", f"{LAUNCHER} 'sudo /usr/bin/true x'"):
        control = classify(command, origin)
        assert (control.cls, control.rejected) == ("privileged", False)
        assert ARGV not in control.reasons


@both_origins
@pytest.mark.parametrize(
    "scalar", ["$x", '"$x"', "${x}", '"${x}"', "$1", '"${10}"', '"$?"', "$x "]
)
def test_scalar_spellings(origin, scalar):
    result = classify(f"bash -c 'sudo -S {scalar}'", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {STDIN, OPAQUE} <= set(result.reasons)


@both_origins
@pytest.mark.parametrize(
    "command",
    [
        "x=1; bash -c 'sudo -S $x'",
        "x=1 bash -c 'sudo -S $x'",
        "( bash -c 'sudo -S $x' )",
        "if true; then bash -c 'sudo -S $x'; fi",
        "f() { :; }; bash -c 'sudo -S $x'",
        "true && bash -c 'sudo -S $x' >/dev/null",
        "bash -c 'sudo -S $x' <<<\"$y\"",
        "bash -c 'sudo -S $x' 2>&-",
        # An escaped blank in another command hides nothing in this one.
        "if test -d My\\ Dir; then bash -c 'sudo -S $x'; fi",
        "x=1; echo a\\ b; bash -c 'sudo -S $x'",
        "x=1; printf '\\ '; bash -c 'sudo -S $x'",
        "x=1; echo a \\  b; bash -c 'sudo -S $x'",
        "x=1; cp My\\ bash b; bash -c 'sudo -S $x'",
        "x=1; bash -c 'sudo -S $x' >/dev/null; echo \\  b",
        "y=a\\ b bash -c 'sudo -S $x'",
        # Nor does one that reads like a gap in this command.
        "x=1; printf '[%s]' bash\\ -c; bash -c 'sudo -S $x'",
        "x=1; bash\\ -c 'sudo -S $x'; bash -c 'sudo -S $x'",
        "x=1; bash -c \\  'sudo -S $x'; bash -c 'sudo -S $x'",
        "x=1; printf %s $\\ bash -c; bash -c 'sudo -S $x'",
        "x=1; echo >&- \\ ; bash -c 'sudo -S $x' >&-",
        "x=1; echo $$\\  b; ( bash -c <<<$y 'sudo -S $x' )",
        "x=1; echo \v bash -c; bash -c 'sudo -S $x'",
    ],
)
def test_the_invocation_may_stand_anywhere(origin, command):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {STDIN, OPAQUE} <= set(result.reasons)


@both_origins
@pytest.mark.parametrize(
    "text",
    [
        "sudo -S true",  # no expansion: not a reviewed form
        "$x -S",
        "su$x -S",
        "sudo $x -S",  # a hole before the option
        "sudo -S$x",  # the option is not completed
        'sudo -S "$@"',
        "sudo -S ${x[@]}",
        "sudo -S ${x:-y}",
        "sudo -S $(id)",
        "sudo -S y$x",
        "sudo -S $x $y",
        "sudo -S $x (",
        "sudo -S ( $x",
        "sudo -S \\  $x",  # the walk hides the argument " "
        "A=1 sudo -S $x",
        ">/dev/null sudo -S $x",
        "sudo -S <f $x",
        ": ; sudo -S $x",
        "sudo -S $x ;",
        "sudo -S $x &",
        "true | sudo -S $x",
        "! sudo -S $x",
        "( sudo -S $x )",
        "true # sudo -S $x",
        "sudo -- -S $x",
        "bash -c sudo $x",
        "sh -c sudo $x",
        "python3 -c sudo $x",
        "su $x",
        "env bash -c sudo $x",
        "unknown bash -c sudo $x",
        "env -S sudo true $x",  # a split string is code the gate does not read here
        'env -S "bash -c" sudo $x',
        "enable -f sudo $x",
    ],
)
def test_other_literal_text_stays_opaque(origin, text):
    assert verdict(f"bash -c '{text}'", origin) == FLOOR


@both_origins
def test_split_string_exception_is_an_under_raise(origin):
    # The direct command is `privileged`; its text form keeps the floor (spec §4.1).
    direct = classify("env -S sudo true $x", origin)
    assert (direct.cls, direct.rejected) == ("privileged", origin == "proposal")
    assert verdict("bash -c 'nice env -S sudo true $x'", origin) == FLOOR


@both_origins
def test_elevation_before_nested_code_still_counts(origin):
    result = classify("bash -c 'sudo bash $x'", origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal")
    assert {ELEVATES, OPAQUE} <= set(result.reasons)


@both_origins
@pytest.mark.parametrize("inner", ["bash", "sh", "rbash"])
def test_nested_bash_stays_opaque(origin, inner):
    assert verdict(f"bash -c \"{inner} -c 'sudo -S \\$x'\"", origin) == FLOOR
    assert verdict(f"{LAUNCHER} \"{inner} -c 'sudo -S \\$x'\"", origin)[:2] == FLOOR[:2]


@both_origins
@pytest.mark.parametrize("shell", ["sh", "dash", "zsh"])
def test_other_rows_stay_opaque(origin, shell):
    for operand in ("'sudo -S $x'", '"sudo -i $x"'):
        assert verdict(f"{shell} -c {operand}", origin) == FLOOR


# --- Rule 2: expanding operand -------------------------------------------------------


@both_origins
@pytest.mark.parametrize("shell", ["bash", "rbash"])
@pytest.mark.parametrize(
    "text",
    ["sudo -i $x", "sudo  --login ${x}", " sudo -u root -i $1", "sudo --preserve-env=A -i $x"],
)
def test_completed_option_adds_its_effect(origin, shell, text):
    control = classify("sudo -i", origin)
    result = classify(f'{shell} -c "{text}"', origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal")
    assert (control.cls, control.rejected) == (result.cls, result.rejected)
    assert SHELL in control.reasons
    # The option's effect alone: nothing claims to know the argv.
    assert result.reasons == (NA, OPAQUE, SHELL)


@both_origins
@pytest.mark.parametrize("text", ["sudo -S $x", "sudo -n -S $x", "sudo -h -S $x"])
def test_completed_forbidden_option_rejects(origin, text):
    assert verdict(f'bash -c "{text}"', origin) == ("privileged", True, (NA, OPAQUE, STDIN))


@both_origins
@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("sudo -S -u $x", STDIN),
        ("sudo -S -p $x", STDIN),
        ("sudo -S --user $x", STDIN),
        ("sudo -S -u -i $x", STDIN),
        ("sudo -S -z $x", STDIN),
        ("sudo -S --login=y $x", STDIN),
        # One sudo runs `true` here, the other takes it as the value.
        ("sudo -S --preserve-env true -i $x", STDIN),
        ("sudo -S -h true -i $x", STDIN),
        ("sudo -i -u $x", SHELL),
        ("sudo -iu $x", SHELL),
    ],
)
def test_open_option_keeps_the_completed_ones_before_it(origin, text, reason):
    rejected = reason == STDIN or origin == "proposal"
    # Only the completed option counts, not the open one or anything after it.
    assert verdict(f'bash -c "{text}"', origin) == (
        "privileged",
        rejected,
        (NA, OPAQUE, reason),
    )


@both_origins
@pytest.mark.parametrize(
    "operand",
    [
        '"sud${x}o -i"',
        '"sudo -i $x ("',
        "\"sudo '-i $x'\"",
        '"sudo\\\\ -i $x"',
        '"sudo -i$x"',
        '"sudo -u -i $x"',
        '"sudo -p $x"',
        '"sudo --login=y $x"',
        '"env -S sudo -i $x"',
        '"sudo $x"',
        '"sudo $x -i"',
        '"sudo -i $x "',
        '"sudo -i $x$y"',
        '"sudo -i $(id)"',
        '"sudo -i ${x:-y}"',
        '"sudo -i $@"',
        '"sudo -- -i $x"',
        '"sudo true -i $x"',
        '"sudo --preserve-env true -i $x"',
        # sudo-rs has no value for `-h`: it reads `true` as the command.
        '"sudo -h true -S $x"',
        '"sudo -h true -i $x"',
        '"sudo -nh true -S $x"',
        '"sudo -hS $x"',
        '"sudoedit -h f -S $x"',
        '"A=1 sudo -i $x"',
        '">f sudo -i $x"',
        '": ; sudo -i $x"',
        '"true | sudo -i $x"',
        '"# sudo -i $x"',
        '"bash -i $x"',
        '"bash -c sudo -i $x"',
        '"unknown sudo -i $x"',
        "\"sudo -i \"$x",
        "'sudo -i '\"$x\"",
        "$'sudo -i '$x",
    ],
)
def test_other_expanding_text_stays_opaque(origin, operand):
    assert verdict(f"bash -c {operand}", origin) == FLOOR


# --- Both rules ----------------------------------------------------------------------


@both_origins
@pytest.mark.parametrize(
    "command",
    [
        "bash -x -c 'sudo -S $x'",
        "bash -xc 'sudo -S $x'",
        "bash -c 'sudo -S $x' name",
        "bash -c \\  'sudo -S $x'",  # bash runs " "; the walk hides that argument
        "x=1; bash -c \\  'sudo -S $x'",
        "nice bash -c 'sudo -S $x'",
        "bash -c 'sudo /usr/bin/true \"$x\"' <<< y",
        "echo y | bash -c 'sudo /usr/bin/true \"$x\"'",
    ],
)
def test_unpinned_forms_keep_the_floor(origin, command):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons
    assert "could not class" not in result.reasons


@both_origins
@pytest.mark.parametrize(
    "command",
    [
        "bash -c \\  'sudo -S $x'",
        "x=1; bash -c \\  'sudo -S $x'",
        "x=1; bash \\  -c 'sudo -S $x'",
        "x=1; bash -c \\\t 'sudo -S $x'",
        "x=1; \\  bash -c 'sudo -S $x'",
        "x=1; \\  ! bash -c 'sudo -S $x'",
        "if true; then \\  bash -c 'sudo -S $x'; fi",
        "x=1; bash -c 'sudo -S $x' \\ ;",
        # The same text elsewhere does not vouch for the command.
        "x=1; bash -c \\  'sudo -S $x'; echo \"bash -c 'sudo -S $x'\"",
        "x=1; bash -c \\  'sudo -S $x' # bash -c 'sudo -S $x'",
        # Here `bash -c` is one word, the name of another program.
        "x=1; bash -c true; bash\\ -c 'sudo -S $x'",
        # The published redirect holds the argument `_`, which is the text.
        "x=1; bash -c <<<$ _ 'sudo -S $x'",
        # The walk drops a word after a close.
        "x=1; bash -c 'sudo -S $x' <&- \\ ;",
    ],
)
def test_hidden_argument_adds_nothing(origin, command):
    assert verdict(command, origin) == FLOOR


@both_origins
@pytest.mark.parametrize("gap", ["\v", "\f", "\r", ">f \\ ", "\\  \\ "])
def test_other_hidden_arguments_add_nothing(origin, gap):
    for command in (f"x=1; bash -c {gap} 'sudo -S $x'", f"x=1; y=2 {gap} bash -c 'sudo -S $x'"):
        result = classify(command, origin)
        assert result.cls == "destructive"
        assert OPAQUE in result.reasons and STDIN not in result.reasons


@both_origins
def test_existing_rejections_survive(origin):
    result = classify("export SUDO_PROMPT=x; bash -c 'sudo -S $x'", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {"assignment to SUDO_PROMPT is rejected", OPAQUE, STDIN} <= set(result.reasons)

    result = classify("sudo bash -c 'true $x'", origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal")
    assert {ELEVATES, OPAQUE} <= set(result.reasons)


@pytest.fixture
def walks(monkeypatch):
    """What each walk reads, and the allowance it starts with."""
    walk, seen = parse.walk, []

    def observe(source, *args, **kwargs):
        seen.append((source, kwargs["limits"].max_work))
        return walk(source, *args, **kwargs)

    monkeypatch.setattr(parse, "walk", observe)
    return seen


@both_origins
def test_partial_text_spends_the_shared_walker_allowance(monkeypatch, walks, origin):
    text = "sudo -S $x"
    single = f"bash -c '{text}'"
    pair = f"{single}; {single}"
    pair_work, text_work = bashwalker.walk(pair).work, bashwalker.walk(text).work
    expected = verdict(single, origin)
    assert expected[:2] == ("privileged", True) and STDIN in expected[2]
    limit = pair_work + text_work
    monkeypatch.setattr(parse.WalkBudget.__init__, "__defaults__", (limit,))
    assert verdict(single, origin) == expected
    walks.clear()
    assert verdict(pair, origin) == (
        "privileged",
        True,
        ("could not class", "work budget exceeded"),
    )
    # The pair and one text use the whole allowance; the second text has none left.
    assert walks == [(pair, limit), (text, text_work), (text, 0)]


@pytest.mark.parametrize("before", ["", "x=1; cp a\\ b c; "])
def test_text_that_cannot_match_is_not_walked(walks, before):
    command = f"{before}bash -c 'echo $x; true'"
    assert verdict(command, "typed") == FLOOR
    assert [source for source, _ in walks] == [command]


def test_input_with_an_escaped_blank_is_walked_once_more(walks):
    command = "x=1; cp a\\ b c; bash -c 'sudo -S $x'; bash -c 'sudo -S $y'"
    result = classify(command)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert STDIN in result.reasons
    sources, allowances = zip(*walks)
    assert (sources[0], *sources[2:]) == (command, "sudo -S $x", "sudo -S $y")
    assert len(sources) == 4
    # Every walk spends the one allowance.
    assert sorted(allowances, reverse=True) == list(allowances)
    assert len(set(allowances)) == 4


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("partial_evidence = true", "partial_evidence = false"),
        ('grammar = "shell"', 'grammar = "shell"\npartial_evidence = true'),
    ],
)
def test_invalid_policy_is_refused(monkeypatch, tmp_path, old, new):
    shutil.copytree(targets.TARGETS_ROOT / "ubuntu-26.04", tmp_path / "ubuntu-26.04")
    path = tmp_path / "ubuntu-26.04" / "commands.toml"
    policy = path.read_text(encoding="utf-8")
    assert old in policy
    path.write_text(policy.replace(old, new, 1), encoding="utf-8")
    monkeypatch.setattr(targets, "TARGETS_ROOT", tmp_path)
    assert verdict("true", "typed") == (
        "privileged",
        True,
        ("could not class", "invalid or missing command policy"),
    )
