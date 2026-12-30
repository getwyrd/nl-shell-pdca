"""The read-only allowlist and the §2 stdin rules (issue #198, spec ``policy-gate/v1`` §2, §6).

Nothing here runs a command: the gate only assesses the text. ``assess`` passes the selected
target when the gate accepts one. Without the ``target`` keyword it still gets a real verdict
from the command layer, so a missing reason, not a missing keyword, is what fails.
"""

from __future__ import annotations

import inspect
import os
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from nl_shell import gate, targets

ID = "ubuntu-26.04"
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "gate-allowlist"
FIXTURE = targets.load(ID, FIXTURE_ROOT)
SHIPPED = targets.load(ID)

NA = "not allowlisted"
LIVE = "live-session resolution not implemented"  # goes away with #192
TERMINAL = "reads the terminal"
STDIN_OPERAND = "explicit stdin operand at the terminal: "
UNPROVEN = "stdin is not proven to be other than the terminal"
HERE = "here-input to non-allowlisted command"


def verdict(command, **kwargs):
    result = gate.classify(command, **kwargs)
    assert gate.COULD_NOT_CLASS not in result.reasons, (command, result)
    assert result.cls != "read-only", (command, result)
    return result


def assess(command, target=FIXTURE, **kwargs):
    if "target" in inspect.signature(gate.classify).parameters:
        kwargs["target"] = target
    return verdict(command, target_id=ID, **kwargs)


def is_candidate(result):
    return result == gate.Result("mutating", (LIVE,), False)


def assert_denied(result, *reasons):
    assert (result.cls, result.rejected) == ("mutating", False), result
    assert LIVE not in result.reasons, result
    for reason in reasons:
        assert reason in result.reasons, (reason, result)


# --- the shape -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "command",
    [
        "ls -la",
        "ls",
        "ls -l -a dir",
        "ls dir --all",
        "ls -aI pattern dir",
        "ls -Ipattern",
        "ls --ignore=pattern dir",
        "ls --ignore pattern",
        "ls -- -R",
        "'l's \"-a\"",
        "/usr/bin/ls -a",
        "ls -a 2>/dev/null",
        "ls my\\ dir",
        "apt list",
        "apt show pkg",
        "apt --installed list",
        "sort -k 1 f",
        "sort -rk1 f",
        "grep -e pattern f",
        "xxd -l 4 f",
        "uniq -c f",
        "man ls",
        "which ls",
        "which -a ls cat",
        "env",
    ],
)
def test_a_full_match_is_a_candidate(command):
    assert is_candidate(assess(command)), assess(command)


@pytest.mark.parametrize(
    "command, reason",
    [
        ("ls -R", "ls: option -R in -R is not listed"),
        ("ls -laR", "ls: option -R in -laR is not listed"),
        ("ls dir -R", "ls: option -R in -R is not listed"),
        ("ls --color=auto", "ls: option --color in --color=auto is not listed"),
        ("ls --al", "ls: option --al in --al is not listed"),
        ("ls --all=x", "ls: option --all in --all=x takes no value"),
        ("ls -I", "ls: option -I in -I has no value"),
        ("/usr/bin/ls -R", "ls: option -R in -R is not listed"),
        ("apt install pkg", "apt: subcommand install is not listed"),
        ("apt", "apt: operand count is 0, a subcommand is needed"),
        ("apt list a b", "apt: operand count is 3, at most 2 allowed"),
        ("apt -o Dir=x list", "apt: option -o in -o is not listed"),
        ("sort --compress-program=sh f",
         "sort: option --compress-program in --compress-program=sh is not listed"),
        ("sort -o out f", "sort: option -o in -o is not listed"),
        ("sort -ro out f", "sort: option -o in -ro is not listed"),
        ("grep --pre=cmd x f", "grep: option --pre in --pre=cmd is not listed"),
        ("xxd -r f", "xxd: option -r in -r is not listed"),
        ("xxd f out", "xxd: operand count is 2, at most 1 allowed"),
        ("uniq f out", "uniq: operand count is 2, at most 1 allowed"),
        ("uniq -- f -c", "uniq: operand count is 2, at most 1 allowed"),
        ("man -P cmd ls", "man: option -P in -P is not listed"),
        ("man --pager=cmd ls", "man: option --pager in --pager=cmd is not listed"),
        ("env -0", "env: option -0 in -0 is not listed"),
        ("env true", "env: operand count is 1, at most 0 allowed"),
    ],
)
def test_a_denial_names_the_argument_or_the_count(command, reason):
    assert_denied(assess(command), NA, reason)


@pytest.mark.parametrize("word", ["$x", '"$x"', "*.txt", "~", "{a,-R}", "$'-R'", "$(id)"])
def test_an_argument_bash_expands_is_no_match(word):
    assert_denied(assess(f"ls {word}"), NA, f"ls: argument is not a literal: {word}")


def test_an_argument_the_parser_hides_is_no_match():
    # Bash passes " " here, and the walk publishes only `-a`.
    hidden = "ls: the input may hold an argument the parser does not show"
    assert_denied(assess("ls \\  -a"), NA, hidden)


def test_a_name_the_input_may_redefine_is_no_match():
    changed = "ls: the input may change which program this name finds"
    assert_denied(assess("read PATH; ls -a"), NA, changed)


def test_a_command_without_an_entry_only_says_so():
    assert assess("foo -x").reasons == (NA,)
    assert assess("/home/u/ls -a").reasons == (
        "command word is a path outside the system directories: /home/u/ls", NA,
    )


@pytest.mark.parametrize("command", ["nice ls", "nice -n 5 ls", "xargs ls", "xargs", "bash"])
def test_an_entry_does_not_vouch_for_what_a_wrapper_starts(command):
    result = assess(command)
    assert LIVE not in result.reasons
    assert NA in result.reasons


# --- stdin (§2) ----------------------------------------------------------------------


@pytest.mark.parametrize("target", [FIXTURE, SHIPPED], ids=["fixture", "shipped"])
@pytest.mark.parametrize(
    "command",
    ["cat", "cat -", "cat /dev/stdin", "cat /dev/fd/0", "cat /proc/self/fd/0", "cat /dev//stdin",
     "cat -- -", "cat - -", "cat -n", "cat 2>/dev/null", "cat | foo", "(cat)", "x=$(cat)"],
)
def test_reading_the_terminal(command, target):
    result = assess(command, target)
    assert_denied(result, TERMINAL)
    assert (NA in result.reasons) is ("foo" in command)


def test_the_terminal_reason_stands_beside_a_denied_option():
    assert_denied(assess("cat -A"), NA, "cat: option -A in -A is not listed", TERMINAL)


def test_terminal_controls(tmp_path):
    f = tmp_path / "f"
    f.write_text("x\n", encoding="utf-8")
    for command in (
        f"cat {f}", f"cat <{f}", f"cat - <{f}", f"head -n 1 {f}", "cat ./-",
        "ls | cat", "ls | cat -", f"ls | cat {f} -",
    ):
        assert is_candidate(assess(command)), (command, assess(command))


def test_a_file_beside_explicit_stdin(tmp_path):
    f = tmp_path / "f"
    f.write_text("x\n", encoding="utf-8")
    for command, name in ((f"cat {f} -", "-"), (f"cat /dev/stdin {f}", "/dev/stdin")):
        result = assess(command)
        assert result.reasons == (STDIN_OPERAND + name,), result
        assert (result.cls, result.rejected) == ("mutating", False)


@pytest.mark.parametrize(
    "command",
    ["cat </dev/stdin", "cat <&0", "cat </dev/stderr", "{ cat; } <f", "f /dev/null; cat - x <&2"],
)
def test_a_redirect_that_may_be_the_terminal_is_no_evidence(command):
    result = assess(command)
    assert UNPROVEN in result.reasons, result
    assert LIVE not in result.reasons


@pytest.mark.parametrize(
    "command", ["cat <<<x", "cat <<<$x", "cat <<'E'\nx\nE", "cat <<E\n$x\nE", "cat - <<<x"]
)
def test_here_input_to_an_allowlisted_command(command):
    assert is_candidate(assess(command)), assess(command)


@pytest.mark.parametrize(
    "command", ["foo <<<x", "foo <<<$x", "foo <<'E'\nx\nE", "foo <<E\n$x\nE", "foo 2<<E\nx\nE"]
)
def test_here_input_to_another_command(command):
    # No target is passed: the rule holds for callers that only name one.
    assert_denied(verdict(command, target_id="ubuntu-26.04"), NA, HERE)
    assert_denied(assess(command), NA, HERE)


def test_a_script_on_the_launcher_is_code_not_here_input():
    launcher = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
    assert verdict(f"{launcher} <<< 'true'", target_id=ID).reasons == (NA,)
    # The script itself is assessed with the same target and rules.
    nested = assess(f"{launcher} -c 'ls -la; cat -A; foo <<<x'").reasons
    assert {LIVE, HERE, "cat: option -A in -A is not listed"} <= set(nested)


def test_a_partial_match_does_not_exempt_here_input():
    assert_denied(assess("cat -A <<<x"), NA, "cat: option -A in -A is not listed", HERE)
    assert HERE in verdict("cat <<<x", target_id=ID).reasons


# --- the highest class stands ----------------------------------------------------------


@pytest.mark.parametrize(
    "command, cls, rejected, reason",
    [
        ("LD_PRELOAD=./x.so ls -a", "mutating", False, "prefix assignment: LD_PRELOAD"),
        ("ls -a >out", "mutating", False, "output redirection: >out"),
        ("cat </dev/tcp/example.org/80", "mutating", False, "uses /dev/tcp or /dev/udp"),
        ("ls -a <(id)", "mutating", False, "process substitution"),
        ("ls -a >&3", "mutating", True, None),
        ("ls() { :; }; ls -a", "session-altering", False, "function definition: ls"),
        ("PATH=/x; ls -a", "session-altering", False, "assignment to PATH"),
        ("cat sudo", "privileged", False, "requests elevation"),
        ("sudo -S true <<<x", "privileged", True, "forbidden stdin option"),
        ("sudo ls -a", "privileged", False, "requests elevation"),
        ("if ls; then", "mutating", False, None),
    ],
)
def test_a_match_lowers_nothing(command, cls, rejected, reason):
    result = assess(command)
    assert (result.cls, result.rejected) == (cls, rejected), result
    assert LIVE not in result.reasons, result
    assert reason is None or reason in result.reasons, result
    before = verdict(command, target_id=ID)
    assert (before.cls, before.rejected) == (cls, rejected)
    assert set(before.reasons) - {NA, HERE} <= set(result.reasons)


def test_a_list_keeps_the_highest_part():
    result = assess("ls -a; rm -rf x")
    assert result.cls == "destructive"
    assert {LIVE, "recursive removal"} <= set(result.reasons)


def test_label_and_proposal():
    assert is_candidate(assess("ls -la", origin="proposal", label="read-only"))
    assert assess("ls -la", label="destructive").cls == "destructive"
    assert assess("ls -a\u200b", origin="proposal").rejected


# --- shipped policy --------------------------------------------------------------------


def test_shipped_policy():
    for command in ("ls -a", "cat README.md", "ls | head -n 5", "env", "pwd"):
        assert is_candidate(gate.classify(command, target=SHIPPED)), command
    # Deliberately narrower than the spec's rows 1, 28 and 41 (#12).
    denied = assess("ls -la", SHIPPED)
    assert_denied(denied, NA, "ls: option -l in -la is not listed")
    for command in ("systemctl status ssh", "grep -r token src", "sort f", "cd x"):
        assert assess(command, SHIPPED).reasons == (NA,), command


# --- whose policy ---------------------------------------------------------------------


def copy_target(tmp_path, text):
    root = tmp_path / "targets"
    shutil.copytree(FIXTURE_ROOT, root)
    path = root / ID / "allowlist.toml"
    path.unlink()
    if text is not None:
        path.write_bytes(text)
    return targets.load(ID, root)


def assert_no_policy(target, **kwargs):
    result = verdict("ls -la", target=target, **kwargs)
    assert result == gate.Result("mutating", (NA,), False)


def test_target_alone_names_the_command_policy(tmp_path):
    assert is_candidate(gate.classify("ls -la", target=FIXTURE))
    good = copy_target(tmp_path, b'[ls]\nflags = ["-l", "-a"]\n')
    assert is_candidate(gate.classify("ls -la", target=good))


GOOD = b'[ls]\nflags = ["-l", "-a"]\n'


@pytest.mark.parametrize(
    "text",
    [
        None,
        b"",
        b"[ls\n",
        b"\xff",
        GOOD + b"extra = 1\n",
        GOOD + b"max_operands = true\n",
        GOOD + b"max_operands = -1\n",
        GOOD + b"stdin = false\n",
        GOOD + b'options = ["-a"]\n',
        GOOD + b'options = ["x"]\n',
        GOOD + b'options = ["--x=y"]\n',
        GOOD + b'subcommands = "list"\n',
        GOOD + b"[cat]\nflags = [1]\n",
        GOOD + b'["/usr/bin/cat"]\n',
        b"ls = 1\n",
        GOOD + b"x = " + b"[" * 100000,
        GOOD + b"#" * (1 << 18),
    ],
    ids=lambda text: repr(text)[:40],
)
def test_missing_or_malformed_policy_allows_nothing(tmp_path, text):
    assert_no_policy(copy_target(tmp_path, text))


def test_policy_outside_the_target_folder_allows_nothing(tmp_path):
    target = copy_target(tmp_path, None)
    path = target.folder / "allowlist.toml"
    outside = tmp_path / "outside.toml"
    outside.write_bytes(GOOD)
    path.symlink_to(outside)
    assert_no_policy(target)
    path.unlink()
    path.mkdir()
    assert_no_policy(target)
    path.rmdir()
    os.mkfifo(path)
    assert_no_policy(target)


def test_a_folder_that_is_another_target_allows_nothing(tmp_path):
    target = copy_target(tmp_path, GOOD)
    other = target.folder.rename(target.folder.with_name("other"))
    target.folder.symlink_to(other)
    assert_no_policy(target)
    assert_no_policy(replace(target, folder=other))


def test_another_target_than_the_one_named_allows_nothing():
    other = replace(FIXTURE, id="other")
    assert_no_policy(other, target_id=ID)
    result = gate.classify("ls -la", target=other)  # it has no command policy
    assert (result.cls, result.rejected) == ("privileged", True)


def test_cwd_and_environment_choose_no_policy(tmp_path, monkeypatch):
    target = copy_target(tmp_path, GOOD)
    monkeypatch.chdir(target.folder)
    for name in ("NL_SHELL_TARGET", "NL_SHELL_TARGETS_ROOT", "TARGETS_ROOT"):
        monkeypatch.setenv(name, str(target.folder.parent))
    assert verdict("ls -la", target_id=ID).reasons == (NA,)
    assert gate.classify("ls -la").rejected  # no target at all is still decision C
    monkeypatch.chdir(tmp_path)
    assert_no_policy(replace(target, folder=Path("targets") / ID))


def test_a_target_must_be_a_loaded_target():
    result = gate.classify("ls -la", target_id=ID, target=ID)
    assert (result.cls, result.rejected) == ("privileged", True)
