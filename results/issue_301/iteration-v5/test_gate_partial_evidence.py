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
        # Where the blank is a command name, bash runs " " and the words after it are data.
        "x=1; \\  y=2 true; bash -c 'sudo -S $x'",
        "x=1; \\  [[ a == b ]]; bash -c 'sudo -S $x'",
        "x=1; y=1 \\ ; bash -c 'sudo -S $x'",
        # The walk drops a bare Unicode space too.
        "x=1; echo \u2003 a\u3000b; bash -c 'sudo -S $x'",
        # A close or a blank that the grammar reads as part of something else.
        "x=1; bash -c 'sudo -S $x'; y=a>&-b",
        "x=1; echo ${y\\ }; bash -c 'sudo -S $x'",
        # Text that looks like what the second walk puts in place of a blank.
        "x=1; echo A0_ B0_\\ ABCDEFGHIJKLMNOPQRSTUVWXYZ0_; bash -c 'sudo -S $x'",
        # Where the second walk does not parse, a command the first one places still counts.
        "bash -c 'sudo -S $x'; [ a ] \\ ;",
    ],
)
def test_the_invocation_may_stand_anywhere(origin, command):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {STDIN, OPAQUE} <= set(result.reasons)


@both_origins
@pytest.mark.parametrize("quote", ["'", '"'])
@pytest.mark.parametrize(
    "delimiter", ["ab", "a>&-b", "2<&-", "a\vb", "a\fb", ">&-\v", "a b\v", "A0_\v", "-"]
)
@pytest.mark.parametrize(
    "command",
    [
        ": <<{0}\n{1}\nbash -c 'sudo -S $x'",
        "x=1; bash -c 'sudo -S $x'\n: <<{0}\n{1}",
        # An escaped blank asks for the second walk with any delimiter.
        ": <<{0} a\\ b\ny\\ z\n{1}\nbash -c 'sudo -S $x'",
        "x=1; bash -c 'sudo -S $x'\n: <<{0} a\\ b\ny\\ z\n{1}",
        ": <<{0}\n{1}\nx=1; bash -c 'sudo -S $x'\n: <<'<&-\v'\ny {1}\n<&-\v",
    ],
)
def test_a_here_doc_does_not_hide_the_command(origin, command, delimiter, quote):
    result = classify(command.format(quote + delimiter + quote, delimiter), origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {STDIN, OPAQUE} <= set(result.reasons)


@both_origins
@pytest.mark.parametrize("delimiter", ["ab", "a>&-b", "a\vb"])
@pytest.mark.parametrize(
    "command",
    [
        ": <<'{0}'\nbash -c 'sudo -S $x'\n{0}\nbash -c \\  'sudo -S $x'",
        "x=1; bash -c \\  'sudo -S $x'\n: <<'{0}'\nbash -c 'sudo -S $x'\n{0}",
        # Only the whole delimiter ends the body.
        "x=1; bash -c \\  'sudo -S $x'\n: <<'{0}'\ny{0}\nbash -c 'sudo -S $x'\n{0}",
    ],
)
def test_a_here_doc_body_does_not_vouch(origin, command, delimiter):
    result = classify(command.format(delimiter), origin)
    assert result.cls == "destructive"
    assert OPAQUE in result.reasons and STDIN not in result.reasons


@both_origins
@pytest.mark.parametrize("other", ["[ a ] \\ ;", ": ${y[1]\\ }"])
def test_a_blank_the_grammar_cannot_replace_keeps_the_floor(origin, other):
    # The documented limit (spec §4.1): the second walk does not parse.
    assert verdict(f"x=1; bash -c 'sudo -S $x'; {other}", origin) == FLOOR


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
        "sudo rm -- -f $x",
        "sudo -u -- -S $x",  # `-u` is not complete before the marker
        "sudo bash -- -x $x",
        "env -C sudo -i -- -x $x",  # `sudo` is a value here, and `-i` belongs to env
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
@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("sudo -S -- -x $x", STDIN),
        ("sudo -S /usr/bin/rm -- -f $x", STDIN),
        ("sudo -S -- rm -- -f $x", STDIN),
        ("nice sudo -S -- -x $x", STDIN),
        ("sudo -i -- -S $x", SHELL),
    ],
)
def test_option_before_the_marker_keeps_its_effect(origin, text, reason):
    rejected = reason == STDIN or origin == "proposal"
    direct = classify(text, origin)
    assert (direct.cls, direct.rejected) == ("privileged", rejected)
    assert reason in direct.reasons
    # Only that option counts, not the elevation or anything after the marker.
    assert verdict(f"bash -c '{text}'", origin) == ("privileged", rejected, (NA, OPAQUE, reason))


@both_origins
def test_other_facts_before_the_marker(origin):
    assert verdict("bash -c 'rm -r -- -f $x'", origin) == (
        "destructive",
        False,
        (NA, OPAQUE, "recursive removal"),
    )
    assert verdict("bash -c 'env SUDO_PROMPT=y true -- -x $x'", origin) == (
        "destructive",
        True,
        (NA, OPAQUE, "assignment to SUDO_PROMPT is rejected"),
    )


@both_origins
def test_split_string_exception_is_an_under_raise(origin):
    # The direct command is `privileged`; its text form keeps the floor (spec §4.1).
    direct = classify("env -S sudo true $x", origin)
    assert (direct.cls, direct.rejected) == ("privileged", origin == "proposal")
    assert verdict("bash -c 'nice env -S sudo true $x'", origin) == FLOOR


@both_origins
@pytest.mark.parametrize("builtin", ["export", "declare -x"])
def test_declaration_operand_exception_is_an_under_raise(origin, builtin):
    # The direct command is rejected; its text form keeps the floor (spec §4.1).
    direct = classify(f"{builtin} SUDO_PROMPT=a $x", origin)
    assert direct.rejected
    assert "assignment to SUDO_PROMPT is rejected" in direct.reasons
    assert verdict(f"bash -c '{builtin} SUDO_PROMPT=a $x'", origin) == FLOOR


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
        "x=1; bash -c 'sudo -S $x' <&-\\ ;",
        # Bash runs " y=2", which is no assignment, and passes it the words after it. The last
        # command asks for the second walk.
        "x=1; \\ y=2 bash -c 'sudo -S $x'; bash -c \\  'sudo -S $x'",
        "x=1; \\ y+=2 bash -c 'sudo -S $x'; bash -c \\  'sudo -S $x'",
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
@pytest.mark.parametrize("word", ["{a\\ }", "{a\v}", "{\\ a}"])
def test_a_brace_word_before_a_redirect_is_an_argument(origin, word):
    # `{a}>f` names a descriptor. Bash passes these words on.
    assert STDIN in classify("x=1; echo \\ ; bash -c 'sudo -S $x' {a}>f", origin).reasons
    for command in (f"bash -c 'sudo -S $x' {word}>f", f"bash -c {word}>f 'sudo -S $x'"):
        # The last command asks for the second walk.
        result = classify(f"x=1; {command}; bash -c \\  'sudo -S $x'", origin)
        assert result.cls == "destructive"
        assert OPAQUE in result.reasons and STDIN not in result.reasons


@pytest.mark.parametrize("space", ["\u1680", "\u2003", "\u2028", "\u3000", "\u00a0", "\u202f"])
@pytest.mark.parametrize(
    "command",
    [
        "bash {} -c 'sudo -S $x'",
        "bash {}-c 'sudo -S $x'",
        "bash -c {} 'sudo -S $x'",
        "bash -c {}'sudo -S $x'",
        'bash {} -c "sudo -S $x"',
        "x=1; bash {} -c 'sudo -S $x'; echo \"bash -c 'sudo -S $x'\"",
    ],
)
def test_unicode_space_is_an_argument(command, space):
    # Bash passes it on. The walk drops some of them, which ones depends on the locale.
    assert verdict(command.format(space), "typed") == (
        "destructive",
        False,
        ("hidden character (shown escaped)", NA, OPAQUE),
    )
    proposal = classify(command.format(space), "proposal")
    assert (proposal.cls, proposal.rejected) == ("destructive", True)
    assert {"proposal holds a hidden character", OPAQUE} <= set(proposal.reasons)
    assert STDIN not in proposal.reasons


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
    command = "x=1; cp a\\ b c; bash -c 'sudo -S A0_a\\ b $x'; bash -c 'sudo -S $y'"
    result = classify(command)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert STDIN in result.reasons
    sources, allowances = zip(*walks)
    # Each text is read as the input spells it.
    assert (sources[0], *sources[2:]) == (command, "sudo -S A0_a\\ b $x", "sudo -S $y")
    assert len(sources) == 4
    # Every walk spends the one allowance.
    assert sorted(allowances, reverse=True) == list(allowances)
    assert len(set(allowances)) == 4


@both_origins
def test_a_neighbour_does_not_vouch_for_a_command(monkeypatch, walks, origin):
    text = "printf %s $x"
    # Bash passes " " as the text of the first command. Only the second runs `text`.
    command = f"x=1; bash -c \\  '{text}'; bash -c '{text}'"
    assert verdict(command, origin) == FLOOR
    assert [source for source, _ in walks if source == text] == [text]
    # So an allowance for the input, its second walk and that one text is enough.
    outer, shown = bashwalker.walk(command).work, bashwalker.walk(walks[1][0]).work
    limit = outer + shown + bashwalker.walk(text).work
    monkeypatch.setattr(parse.WalkBudget.__init__, "__defaults__", (limit,))
    walks.clear()
    assert verdict(command, origin) == FLOOR
    assert [allowance for _, allowance in walks] == [limit, limit - outer, limit - outer - shown]


@both_origins
def test_second_walk_can_exhaust_the_allowance(monkeypatch, walks, origin):
    # It fails closed (spec §4.1), also when the blank is in another command.
    command = "x=1; cp a\\ b c; bash -c 'sudo -S $x'"
    limit = bashwalker.walk(command).work
    monkeypatch.setattr(parse.WalkBudget.__init__, "__defaults__", (limit,))
    assert verdict(command, origin) == (
        "privileged",
        True,
        ("could not class", "work budget exceeded"),
    )
    assert [allowance for _, allowance in walks] == [limit, 0]


def test_second_walk_is_not_refused_for_its_size():
    # The input meets the size cap. What the second walk reads is longer.
    command = "x=1; echo " + "\\ " * 3000 + "; bash -c 'sudo -S $x'"
    assert len(command) < parse.MAX_INPUT_BYTES
    result = classify(command)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert STDIN in result.reasons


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
