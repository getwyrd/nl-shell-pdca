"""Issue #74 through the scripted REPL and confirmation entry points."""

import importlib.util
import io
import json

import pytest

from nl_shell import gate, proposal
from test_backend import session


def preview(source, label="read-only"):
    raw = json.dumps({"kind": "command", "command": source, "risk": label})
    stub, output = session("@show a command", responses=[raw])
    assert len(stub.inputs) == 1
    return output.splitlines()


@pytest.fixture(autouse=True)
def terminal_width(monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")


@pytest.mark.parametrize("separator", ["\n", "; "], ids=["newline", "same-line"])
def test_preview_shows_complete_bounded_command_list(separator):
    source = "printf 'café " + "x" * 100 + "'" + separator + "printf tail-marker"
    heading, *rows, _ = preview(source)
    assert all(len(row) <= 80 for row in rows), rows
    assert heading == "Proposed command (class: mutating, 2 commands):"
    assert all(row.startswith("  | ") for row in rows)
    assert any(row.endswith(" >") for row in rows)
    assert any(r"caf\u{e9}" in row for row in rows)
    assert all("é" not in row for row in rows)
    assert any("printf tail-marker" in row for row in rows)
    encoded = "".join(row[4:-2] for row in rows)
    assert encoded == source.replace("é", r"\u{e9}").replace("\n", r"\u{a}")


def test_preview_shows_one_command_with_quoted_newline_and_distinct_backslash():
    rows = preview("printf 'first\nsecond é " + r"\u{e9}" + "'")
    assert rows[:-1] == [
        "Proposed command (class: mutating, 1 command):",
        r"  | printf 'first\u{a} |",
        r"  | second \u{e9} \\u{e9}' |",
    ]


def test_preview_refuses_unquoted_tab():
    rows = preview("printf\t'hello'")
    assert any("unquoted TAB" in row for row in rows)
    assert any("Refused" in row for row in rows)


@pytest.mark.parametrize("width", ["1", "2"])
def test_narrow_terminal_still_shows_the_command(monkeypatch, width):
    monkeypatch.setenv("COLUMNS", width)
    heading, *rows, _ = preview("ls")
    assert "1 command" in heading
    assert rows == ["|l>", "|s|"]


@pytest.mark.parametrize(
    ("source", "rejected"),
    [
        ("printf\t'hello'", True),
        ("printf 'a\tb'\t", True),
        ('printf "a\t$(printf\t\'hello\')\tz"', True),
        ("printf 'a\tb'", False),
        ('printf "\t"', False),
        ('printf "é\tword"', False),
    ],
)
def test_gate_requires_positive_quoting_evidence_for_proposal_tabs(source, rejected):
    action = gate.classify(source, origin="proposal")
    assert action.rejected is rejected
    if rejected:
        assert "proposal holds an unquoted TAB" in action.reasons


@pytest.mark.parametrize("char", ["\x01", "\x1b", "\x7f", "\x85", "\u202e", "\u2067", "\u200b"])
def test_hidden_characters_are_ineligible_even_inside_quotes(char):
    source = f"printf 'a{char}b'"
    raw = json.dumps({"kind": "command", "command": source, "risk": "read-only"})
    assert isinstance(proposal.parse(raw), proposal.Rejected)
    assert gate.classify(source, origin="proposal").rejected


def test_decoder_preserves_admitted_characters_and_combining_mark_limit():
    def decode(source):
        return proposal.parse(
            json.dumps({"kind": "command", "command": source, "risk": "read-only"})
        )

    source = "printf 'café\t\ne\u0301\u0301'"
    assert decode(source).command == source
    assert isinstance(decode(source.replace("\u0301" * 2, "\u0301" * 3)), proposal.Rejected)


@pytest.fixture
def dialog():
    if importlib.util.find_spec("nl_shell.confirm") is None:
        pytest.skip("confirmation entry point is absent on the target base")
    from nl_shell import confirm

    return confirm


class Terminal:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.out = io.StringIO()
        self.requests = []

    def read(self, prompt):
        self.requests.append((self.out.getvalue(), prompt))
        response = next(self.responses)
        if isinstance(response, BaseException):
            raise response
        return response

    def text(self):
        return self.out.getvalue()


def assessment(dialog, cls, **facts):
    return dialog.Assessment(gate.Result(cls, (), False), **facts)


@pytest.mark.parametrize("width", [1, 2])
def test_confirmation_terminal_width_fallback(dialog, monkeypatch, width):
    monkeypatch.setenv("COLUMNS", str(width))
    terminal = Terminal("y")
    assert dialog.confirm("ls", terminal.read, terminal.out) == "ls"
    assert terminal.text().splitlines()[1:] == ["|l>", "|s|"]


def test_confirm_and_preview_share_the_rendered_command(dialog):
    source = "printf 'café " + "x" * 100 + "'\nprintf tail-marker"
    _, *rows, _ = preview(source)
    terminal = Terminal("y")
    assert dialog.confirm(source, terminal.read, terminal.out, origin="proposal",
                          label="read-only") == source
    assert terminal.text().splitlines()[1:] == rows


def test_confirm_escapes_admitted_typed_input(dialog):
    source = " printf\t'\x1b\n\té'  "
    terminal = Terminal("y")
    assert dialog.confirm(source, terminal.read, terminal.out) == source
    assert terminal.text().splitlines()[1:] == [
        r"  |  printf\u{9}'\u{1b}\u{a} |", r"  | \u{9}\u{e9}'   |",
    ]


def test_renderer_escapes_ineligible_characters_at_the_display_boundary(dialog):
    from nl_shell.render import command_rows

    source = "\x00\x1b\x7f\x85\u202e\u2067\u200b\t\n\\"
    assert command_rows(source, 80) == [
        r"  | \u{0}\u{1b}\u{7f}\u{85}\u{202e}\u{2067}\u{200b}\u{9}\u{a} |",
        r"  | \\ |",
    ]


@pytest.mark.parametrize("answer", ["", "yes", "\x1b", "\x03", KeyboardInterrupt(), EOFError()])
def test_confirmation_defaults_to_decline(dialog, answer):
    terminal = Terminal(answer)
    assert dialog.confirm("printf hello", terminal.read, terminal.out) is None
    assert len(terminal.requests) == 1


@pytest.mark.parametrize(("answer", "approved"), [("build", True), ("y", False), ("other", False)])
def test_destructive_approval_uses_the_contributing_operation(dialog, answer, approved):
    source = "printf hello; rm -r build other"
    terminal = Terminal(answer)
    verdict = assessment(dialog, "destructive", target="build", command_count=2)
    assert dialog.confirm(source, terminal.read, terminal.out,
                          classifier=lambda *args, **kwargs: verdict) == (source if approved else None)
    display, prompt = terminal.requests[0]
    assert source in display and "2 commands" in display
    assert "Type build then Enter" in prompt


@pytest.mark.parametrize(
    ("target", "shown"),
    [("café", r"caf\u{e9}"), (r"a\b", r"a\\b"), ("edit", "edit")],
)
def test_exact_displayed_target_is_accepted(dialog, target, shown):
    source = f"rm -r '{target}'"
    terminal = Terminal(shown)
    verdict = assessment(dialog, "destructive", target=target)
    assert dialog.confirm(source, terminal.read, terminal.out,
                          classifier=lambda *args, **kwargs: verdict) == source
    assert f"Type {shown} then Enter" in terminal.requests[0][1]


@pytest.mark.parametrize("spans", [((13, 28),), (), ((13, 29),)])
def test_privileged_targetless_approval_requires_valid_highlighting(dialog, spans):
    source = "printf ready;sudo apt update"
    terminal = Terminal("yes")
    verdict = assessment(dialog, "privileged", targetless=True, privileged_spans=spans)
    valid = spans == ((13, len(source)),)
    assert dialog.confirm(source, terminal.read, terminal.out,
                          classifier=lambda *args, **kwargs: verdict) == (source if valid else None)
    if valid:
        assert r"printf ready;\[sudo apt update\]" in terminal.text()
        assert "Type yes then Enter" in terminal.requests[0][1]
    else:
        assert not terminal.requests


@pytest.mark.parametrize("cls", ["destructive", "privileged"])
def test_missing_high_class_target_cannot_approve(dialog, cls):
    terminal = Terminal()
    verdict = assessment(dialog, cls, privileged_spans=((0, 7),))
    assert dialog.confirm("echo hi", terminal.read, terminal.out,
                          classifier=lambda *args, **kwargs: verdict) is None
    assert "approval unavailable" in terminal.text()
    assert not terminal.requests


@pytest.mark.parametrize("answer", ["", "y"])
def test_sensitive_read_only_candidate_requires_approval(dialog, answer):
    terminal = Terminal(answer)
    source = "cat ~/.config/credentials"
    verdict = assessment(dialog, "read-only", sensitive_location="~/.config/credentials")
    assert dialog.confirm(source, terminal.read, terminal.out,
                          classifier=lambda *args, **kwargs: verdict) == (source if answer else None)
    display, prompt = terminal.requests[0]
    assert "Sensitive location: ~/.config/credentials" in display
    assert "Type y then Enter" in prompt


def test_read_only_without_a_sensitive_match_can_proceed(dialog):
    terminal = Terminal()
    verdict = assessment(dialog, "read-only")
    assert dialog.confirm("ls", terminal.read, terminal.out,
                          classifier=lambda *args, **kwargs: verdict) == "ls"
    assert not terminal.requests


@pytest.mark.parametrize("warm", [False, True])
@pytest.mark.parametrize("waiting", [False, True])
@pytest.mark.parametrize("cls", ["mutating", "session-altering", "destructive", "privileged"])
def test_notices_are_independent_and_confined_to_the_dialog(dialog, warm, waiting, cls):
    terminal = Terminal("y" if cls in ("mutating", "session-altering") else "yes")
    source = "cat token"
    verdict = assessment(dialog, cls, targetless=True, privileged_spans=((0, len(source)),),
                         sensitive_location="token\nSPOOF\x1b\t")
    assert dialog.confirm(source, terminal.read, terminal.out, credentials_warm=warm,
                          background_waiting=waiting,
                          classifier=lambda *args, **kwargs: verdict) == source
    display, _ = terminal.requests[0]
    warning = "sudo credentials are cached: this command can gain root without a password."
    assert (warning in display) is (warm and cls != "privileged")
    assert r"Sensitive location: token\u{a}SPOOF\u{1b}\u{9}" in display.splitlines()
    assert ("background output waiting" in display) is waiting
    assert "[background output]" not in display


def test_rejected_proposal_exposes_no_approval(dialog):
    terminal = Terminal()
    source = "printf\t'hello'"
    assert dialog.confirm(source, terminal.read, terminal.out, origin="proposal") is None
    assert "Refused" in terminal.text()
    assert r"printf\u{9}'hello'" in terminal.text()
    assert not terminal.requests


@pytest.mark.parametrize(
    ("edited", "accepted"),
    [(" f() { printf 'ok'; }  ", True), ("echo text >&3", False)],
)
def test_every_edit_is_redisplayed_and_classified_by_the_real_gate(dialog, edited, accepted):
    calls = []

    def classify(source, *, origin, label):
        calls.append((source, origin, label))
        return dialog.classify_candidate(source, origin=origin, label=label)

    source = "printf original"
    terminal = Terminal(dialog.Edit(edited), "y")
    assert dialog.confirm(source, terminal.read, terminal.out, origin="proposal", label="mutating",
                          classifier=classify) == (edited if accepted else None)
    assert calls == [(source, "proposal", "mutating"), (edited, "typed", None)]
    first_display, first_prompt = terminal.requests[0]
    assert source in first_display and "class: mutating" in first_display
    assert "Type y then Enter" in first_prompt
    assert f"  | {edited} |" in terminal.text().splitlines()
    if accepted:
        second_display, second_prompt = terminal.requests[1]
        assert "class: session-altering" in second_display
        assert edited in second_display and "Type y then Enter" in second_prompt
    else:
        assert "Refused" in terminal.text()
        assert len(terminal.requests) == 1


@pytest.mark.parametrize(("answer", "accepted"), [("y", False), ("build", True)])
def test_multiple_edits_discard_prior_source_class_and_facts(dialog, answer, accepted):
    source, middle, edited = "printf first", "printf second", "  rm -r build  "
    terminal = Terminal(dialog.Edit(middle), dialog.Edit(edited), answer)
    calls = []

    def classify(candidate, *, origin, label):
        calls.append((candidate, origin, label))
        if candidate == edited:
            return assessment(dialog, "destructive", target="build")
        location = "first-only" if candidate == source else None
        return assessment(dialog, "mutating", sensitive_location=location)

    assert dialog.confirm(source, terminal.read, terminal.out, origin="proposal", label="read-only",
                          classifier=classify) == (edited if accepted else None)
    assert calls == [(source, "proposal", "read-only"), (middle, "typed", None),
                     (edited, "typed", None)]
    first, second, third = terminal.requests
    assert "first-only" in first[0]
    assert "first-only" not in second[0].removeprefix(first[0])
    assert middle in second[0]
    assert "class: destructive" in third[0] and edited in third[0]
    assert "Type build then Enter" in third[1]


def test_gate_failure_does_not_trigger_a_second_walk(monkeypatch):
    from nl_shell.gate import parse

    calls = []

    def explode(source):
        calls.append(source)
        raise RuntimeError("internal detail")

    monkeypatch.setattr(parse, "shell_layer", explode)
    lines = preview("printf hello")
    assert "command count unavailable" in lines[0]
    assert any("Refused" in line for line in lines)
    assert calls == ["printf hello"]
