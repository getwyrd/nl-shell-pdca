"""Drive the REPL preview, gate, and scripted confirmation without running commands."""

import importlib
import json

import pytest

from nl_shell import gate, proposal
from test_backend import session


def preview(command, *, label="read-only"):
    raw = json.dumps({"kind": "command", "command": command, "risk": label})
    stub, output = session("@show this command", responses=[raw])
    assert len(stub.inputs) == 1
    return output


@pytest.mark.parametrize("separator", ["\n", "; "])
def test_preview_shows_the_complete_command_within_terminal_width(monkeypatch, separator):
    monkeypatch.setenv("COLUMNS", "80")
    source = "printf 'caf\xe9 " + "x" * 100 + "'" + separator + "printf tail-marker"
    output = preview(source)
    rows = output.splitlines()[1:-1]
    assert len(rows) >= 2
    assert all(row.startswith("  | ") and len(row) <= 80 for row in rows)
    assert any(row.endswith(" |>") for row in rows)
    assert "caf\\u{e9}" in output
    assert "\xe9" not in output
    assert "tail-marker" in rows[-1]
    chunks = [row[4:-3] if row.endswith(" |>") else row[4:-2] for row in rows]
    boundary = r"\u{a}" if separator == "\n" else "; "
    assert "".join(chunks) == r"printf 'caf\u{e9} " + "x" * 100 + "'" + boundary + (
        "printf tail-marker"
    )
    assert ("\\u{a}" in output) == (separator == "\n")
    assert output.splitlines()[0] == "Proposed command (risk: mutating, 2 commands):"


def test_preview_counts_a_quoted_newline_within_one_command(monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    output = preview("printf 'first\nsecond \\u{a}'")
    assert "risk: mutating, 1 command" in output
    assert "  | printf 'first\\u{a} |\n  | second \\\\u{a}' |" in output


def test_proposal_gate_requires_positive_evidence_tab_is_quoted():
    result = gate.classify("printf\t'hello'", origin="proposal")
    assert result.rejected
    assert "proposal holds an unquoted TAB" in result.reasons
    for quoted in ("printf 'a\tb'", 'printf "a\tb"', 'printf "caf\xe9\ttext"', 'printf "\t"'):
        assert not gate.classify(quoted, origin="proposal").rejected
    nested = gate.classify('printf "result: $(printf\tfoo)"', origin="proposal")
    assert nested.rejected
    assert "proposal holds an unquoted TAB" in nested.reasons


def test_preview_reports_gate_refusal(monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    output = preview("printf\t'hello'")
    assert "  | printf\\u{9}'hello' |" in output
    assert "Refused: proposal holds an unquoted TAB" in output


@pytest.fixture
def dialog():
    try:
        return importlib.import_module("nl_shell.confirm")
    except ModuleNotFoundError as exc:
        if exc.name != "nl_shell.confirm":
            raise
        pytest.skip("confirmation module is absent on the reverted tree")


class Terminal:
    def __init__(self, *answers):
        self.events = []
        self.answers = iter(answers)

    def write(self, text):
        self.events.append(("show", text))

    def read(self, prompt):
        self.events.append(("ask", prompt))
        answer = next(self.answers)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def decide(self, dialog, source, **kwargs):
        return dialog.confirm(source, self.read, self.write, width=80, **kwargs)


@pytest.mark.parametrize(
    ("char", "escaped"),
    [
        ("\x00", r"\u{0}"),
        ("\x1b", r"\u{1b}"),
        ("\x7f", r"\u{7f}"),
        ("\x85", r"\u{85}"),
        ("\u202e", r"\u{202e}"),
        ("\u2066", r"\u{2066}"),
        ("\u200b", r"\u{200b}"),
    ],
)
def test_decoder_gate_and_command_renderer_handle_hidden_characters(dialog, char, escaped):
    source = f"printf 'a{char}b'"
    raw = json.dumps({"kind": "command", "command": source, "risk": "read-only"})
    assert not isinstance(proposal.parse(raw), proposal.Command)
    assert gate.classify(source, origin="proposal").rejected
    terminal = Terminal()
    assert terminal.decide(dialog, source, origin="proposal") is None
    [(kind, display)] = terminal.events
    assert kind == "show"
    assert f"  | printf 'a{escaped}b' |" in display
    assert char not in display
    assert "Refused:" in display


def test_typed_input_is_displayed_and_returned_exactly(dialog):
    source = "  printf\t'caf\xe9\x1b\ntext \\u{1b}'  "
    terminal = Terminal("y")
    assert terminal.decide(dialog, source) == source
    assert terminal.events[0] == (
        "show",
        "Command (risk: mutating, 1 command):\n"
        "  |   printf\\u{9}'caf\\u{e9}\\u{1b}\\u{a} |\n"
        "  | text \\\\u{1b}'   |",
    )


def test_confirm_and_preview_share_the_complete_command_display(dialog, monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    source = "printf 'caf\xe9 " + "x" * 100 + "'\nprintf tail-marker"
    terminal = Terminal("y")
    assert terminal.decide(dialog, source, origin="proposal", label="read-only") == source
    assert terminal.events[0][1].splitlines()[1:] == preview(source).splitlines()[1:-1]


def test_preview_preserves_source_in_narrow_terminal(monkeypatch):
    monkeypatch.setenv("COLUMNS", "5")
    rows = preview("printf '\U0001f600'").splitlines()[1:-1]
    assert all(len(row) <= 5 and row.startswith("|") for row in rows)
    assert all(row.endswith(">") for row in rows[:-1])
    assert rows[-1].endswith("|")
    assert "".join(row[1:-1] for row in rows) == r"printf '\u{1f600}'"


@pytest.mark.parametrize(
    ("answer", "approved"),
    [("y", True), ("Y", False), ("", False), (KeyboardInterrupt(), False), ("\x1b", False)],
)
def test_mutating_confirmation_response_table(dialog, answer, approved):
    source = "printf test"
    terminal = Terminal(answer)
    assert terminal.decide(dialog, source) == (source if approved else None)
    assert terminal.events[1][1].startswith("Type y then Enter")


@pytest.mark.parametrize(("answer", "approved"), [("build", True), ("y", False), ("out", False)])
def test_first_invocation_contributing_the_effective_class_supplies_the_target(
    dialog, answer, approved
):
    source = "printf earlier; rm -r build; rm -r out"

    def classify(candidate, origin, label):
        assert (candidate, origin, label) == (source, "proposal", "read-only")
        return dialog.Assessment(
            gate.Result("destructive", (), False),
            operations=(
                dialog.Operation(source.index("rm -r out"), "destructive", dialog.Target("out")),
                dialog.Operation(0, "mutating", dialog.Target("earlier")),
                dialog.Operation(source.index("rm -r build"), "destructive", dialog.Target("build")),
            ),
        )

    terminal = Terminal(answer)
    assert terminal.decide(
        dialog, source, origin="proposal", label="read-only", classifier=classify
    ) == (source if approved else None)
    assert "risk: destructive, 3 commands" in terminal.events[0][1]
    assert terminal.events[1][1].startswith("Type build then Enter")


@pytest.mark.parametrize(
    ("targetless", "spans", "approved"),
    [
        (True, ((0, 4),), True),
        (False, ((0, 4),), False),
        (True, (), False),
        (True, ((0, 70),), False),
    ],
)
def test_privileged_approval_requires_target_and_highlight(dialog, targetless, spans, approved):
    source = "sudo apt update"
    terminal = Terminal("yes")

    def classify(candidate, origin, label):
        assert candidate == source
        return dialog.Assessment(
            gate.Result("privileged", (), False),
            operations=(
                dialog.Operation(0, "privileged", dialog.Target(None) if targetless else None),
            ),
            privileged_spans=spans,
        )

    assert terminal.decide(dialog, source, classifier=classify) == (source if approved else None)
    if spans == ((0, 4),):
        assert "  ! sudo |>\n  |  apt update |" in terminal.events[0][1]
    if approved:
        assert terminal.events[-1][1].startswith("Type yes then Enter")
    else:
        assert "required policy facts are missing" in terminal.events[-2][1]
        assert terminal.events[-1][1].startswith("Edit the command or press Enter to decline.")


def test_user_can_edit_an_eligible_command_with_missing_approval_facts(dialog):
    source = "sudo apt update"
    edited = "printf ordinary"
    terminal = Terminal(dialog.Edit(edited), "y")
    assert terminal.decide(dialog, source, origin="proposal", label="privileged") == edited
    assert "required policy facts are missing" in terminal.events[1][1]
    assert "risk: mutating" in terminal.events[3][1]


def test_gate_rejection_requires_no_response_even_with_an_answer_available(dialog):
    terminal = Terminal("y")
    source = "printf\t'hello'"
    assert terminal.decide(dialog, source, origin="proposal", label="mutating") is None
    assert len(terminal.events) == 1
    assert "Refused: proposal holds an unquoted TAB" in terminal.events[0][1]
    assert next(terminal.answers) == "y"


@pytest.mark.parametrize("rejected", [False, True])
def test_edit_is_classified_as_typed_before_requesting_a_new_response(dialog, rejected):
    source = "printf first"
    edited = "printf second >/dev/sda" if rejected else "  example() { printf second; }  "
    terminal = Terminal(dialog.Edit(edited), "y")
    calls = []

    def classify(candidate, origin, label):
        calls.append((candidate, origin, label))
        return dialog.assess(candidate, origin, label)

    result = terminal.decide(
        dialog, source, origin="proposal", label="mutating", classifier=classify
    )
    assert calls == [(source, "proposal", "mutating"), (edited, "typed", None)]
    assert "risk: mutating" in terminal.events[0][1]
    assert terminal.events[1][0] == "ask"
    assert edited in terminal.events[2][1]
    if rejected:
        assert result is None
        assert "Refused:" in terminal.events[2][1]
        assert len(terminal.events) == 3
        assert next(terminal.answers) == "y"
    else:
        assert "risk: session-altering" in terminal.events[2][1]
        assert terminal.events[-1][1].startswith("Type y then Enter")
        assert result == edited


@pytest.mark.parametrize(("answer", "approved"), [("y", False), ("build", True)])
def test_multiple_edits_discard_prior_approval_facts(dialog, answer, approved):
    source = "printf initial"
    intermediate = " rm -r old "
    edited = "  rm -r build\n "
    terminal = Terminal(dialog.Edit(intermediate), dialog.Edit(edited), answer)
    calls = []

    def classify(candidate, origin, label):
        calls.append((candidate, origin, label))
        if candidate == source:
            return dialog.assess(candidate, origin, label)
        target = "old" if candidate == intermediate else "build"
        return dialog.Assessment(
            gate.Result("destructive", (), False),
            operations=(dialog.Operation(candidate.index("rm"), "destructive", dialog.Target(target)),),
        )

    result = terminal.decide(
        dialog, source, origin="proposal", label="mutating", classifier=classify
    )
    assert calls == [
        (source, "proposal", "mutating"),
        (intermediate, "typed", None),
        (edited, "typed", None),
    ]
    assert terminal.events[1][1].startswith("Type y then Enter")
    assert "risk: destructive" in terminal.events[2][1]
    assert "  |  rm -r old  |" in terminal.events[2][1]
    assert terminal.events[3][1].startswith("Type old then Enter")
    assert "  |   rm -r build\\u{a} |\n  |   |" in terminal.events[4][1]
    assert terminal.events[5][1].startswith("Type build then Enter")
    assert result == (edited if approved else None)


@pytest.mark.parametrize("cls", ["mutating", "session-altering", "destructive", "privileged"])
@pytest.mark.parametrize("warm", [False, True])
def test_credential_sensitive_location_and_waiting_notices(dialog, cls, warm):
    source = "printf data"
    location = "/somewhere/secret\n\x1b\tname"
    background = "buffered job output"
    terminal = Terminal("data" if cls in ("destructive", "privileged") else "y")

    def classify(candidate, origin, label):
        assert candidate == source
        return dialog.Assessment(
            gate.Result(cls, (), False),
            operations=(dialog.Operation(0, cls, dialog.Target("data")),),
            privileged_spans=((0, 6),) if cls == "privileged" else (),
            sensitive_location=location,
        )

    assert terminal.decide(
        dialog,
        source,
        classifier=classify,
        credentials_warm=warm,
        background_waiting=bool(background) if warm else False,
    ) == source
    shows = [value for kind, value in terminal.events if kind == "show"]
    assert ("background output waiting" in shows) == warm
    assert (
        "sudo credentials are cached: this command can gain root without a password." in shows
    ) == (warm and cls != "privileged")
    assert r"Sensitive location: /somewhere/secret\u{a}\u{1b}\u{9}name" in shows
    assert all(background not in value and location not in value for value in shows)
    assert terminal.events[-1][0] == "ask"
