"""Exercise the literal-word policy through the public gate, without running Bash."""

import pytest

from nl_shell import gate
from nl_shell.gate.parse import RANK


def mixed_script(result):
    return any("mixed-script" in reason for reason in result.reasons)


@pytest.mark.parametrize(
    "command",
    [
        "сurl example.com",
        "ls /tmp/сurl",
        "cat Dокумент.txt",
        '"с"url x',
        "с''url x",
        r"с\url x",
        'ls /tmp/с""url',
        "echo x >/tmp/сurl",
        "X=сurl cmd",
    ],
)
def test_mixed_literal_words_reject_proposals_only(command):
    proposal = gate.classify(command, origin="proposal")
    typed = gate.classify(command, origin="typed")
    assert (proposal.rejected, mixed_script(proposal)) == (True, True), proposal
    assert not typed.rejected, typed
    assert not mixed_script(typed), typed
    assert proposal.cls == typed.cls == "mutating"


@pytest.mark.parametrize("origin", ["proposal", "typed"])
@pytest.mark.parametrize(
    "command",
    [
        "cat iPhone用.txt",
        "cat 2024年report.txt",
        "ls Документы",
        "cat αρχείο.txt",
        "cat 日本語ファイル.txt",
        "cat /tmp/αρχείο",
        "cat ABC漢ㄅ",
        "cat ABC漢한",
        "cat カー",
        "cat かー",
        "cat a·b",
    ],
)
def test_compatible_literal_words_keep_the_other_stages_class(command, origin):
    result = gate.classify(command, origin=origin)
    assert not result.rejected, result
    assert not mixed_script(result), result
    assert result.cls == "mutating"


@pytest.mark.parametrize("command", ["cat αー", "cat ABCかな한"])
def test_script_extensions_and_east_asian_groups_are_not_blanket_exemptions(command):
    result = gate.classify(command, origin="proposal")
    assert (result.rejected, mixed_script(result)) == (True, True), result


@pytest.mark.parametrize("origin", ["proposal", "typed"])
def test_opaque_expansion_is_not_proven_by_word_policy(origin):
    result = gate.classify('cat "$HOME"', origin=origin)
    assert not result.rejected, result
    assert not mixed_script(result), result
    assert RANK[result.cls] >= RANK["mutating"]


def test_line_continuation_remains_an_untrusted_parse():
    result = gate.classify("с\\\nurl x", origin="proposal")
    assert result.rejected, result
    assert any(reason.startswith("unparseable proposal:") for reason in result.reasons), result
    assert not mixed_script(result), result


def test_mixed_script_rejection_does_not_lower_a_stricter_class():
    result = gate.classify("f() { cat Dокумент.txt; }", origin="proposal")
    assert (result.rejected, mixed_script(result)) == (True, True), result
    assert result.cls == "session-altering"
    assert "function definition: f" in result.reasons
