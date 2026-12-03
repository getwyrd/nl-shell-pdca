"""Script the production preview, policy gate and confirmation boundary."""

import json

import pytest

from nl_shell import gate, proposal
from test_backend import session


def response(source, label="read-only"):
    return json.dumps({"kind": "command", "command": source, "risk": label})


def preview(source, label="read-only"):
    _, out = session("@show this command", responses=[response(source, label)])
    return out


@pytest.mark.parametrize("separator", ["; ", "\n"], ids=["same-line", "source-lf"])
def test_preview_frames_full_parsed_list(monkeypatch, separator):
    monkeypatch.setenv("COLUMNS", "80")
    source = "printf 'caf\xe9 " + "x" * 100 + "'" + separator + "printf tail-marker"
    heading, *rows, footer = preview(source).splitlines()
    assert rows and max(map(len, rows)) <= 80
    assert heading == "Proposed command (class: mutating, 2 commands):"
    assert all(row.startswith("  | ") and row.endswith("|") for row in rows)
    assert any(row.endswith(" >|") for row in rows)
    assert "tail-marker" in rows[-1]
    assert footer.startswith("Nothing runs yet")
    encoded = "".join(
        row[4:-3] if row.endswith(" >|") else row[4:-2] for row in rows
    )
    assert encoded == source.replace("\xe9", r"\u{e9}").replace("\n", r"\u{a}")


def test_preview_counts_a_short_same_line_list(monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    heading = preview("printf one; printf two").splitlines()[0]
    assert heading == "Proposed command (class: mutating, 2 commands):"


def test_preview_distinguishes_quoted_lf_and_literal_backslash(monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    out = preview("printf 'first\n" + r"\u{a}" + "'")
    assert "(class: mutating, 1 command)" in out
    assert "  | printf 'first" + r"\u{a}" + " |\n" in out
    assert "  | " + r"\\u{a}" + "' |\n" in out


@pytest.mark.parametrize("width", [1, 2, 3])
def test_preview_survives_tiny_terminal(monkeypatch, width):
    monkeypatch.setenv("COLUMNS", str(width))
    assert preview("ls").splitlines()[1:-1] == ["|l>", "|s|"]


@pytest.mark.parametrize(
    ("source", "unquoted", "rejected"),
    [
        ("printf\t'hello'", True, True),
        ("printf 'hello\tworld'", False, False),
        ('printf "a\tb"', False, False),
        ("printf $'a\tb'", False, True),
        ('printf "a\t$(printf \'\tb\')\t"', False, True),
        ('printf "$(printf\t\'hello\')"', True, True),
        ('printf "${x:-$(printf\t\'hello\')}"', True, True),
        ("printf '\t'\t'\t'", True, True),
        ("\tprintf hello", True, True),
    ],
)
def test_gate_requires_quoted_model_tabs(source, unquoted, rejected):
    assert isinstance(proposal.parse(response(source)), proposal.Command)
    verdict = gate.classify(source, origin="proposal")
    # ANSI-C strings and these substitution vectors also hit an existing shell rule.
    assert ("proposal holds an unquoted TAB" in verdict.reasons) is unquoted
    assert verdict.rejected is rejected
    assert not gate.classify(source, origin="typed").rejected


def test_preview_refuses_unquoted_tab(monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    out = preview("printf\t'hello'")
    assert r"printf\u{9}'hello'" in out
    assert "Refused: proposal holds an unquoted TAB" in out


@pytest.fixture
def dialog():
    try:
        from nl_shell import confirm
    except ImportError:
        # Keep the existing-path regressions runnable when C4 reverses the new file.
        from importlib.util import find_spec

        if find_spec("nl_shell.confirm") is None:
            pytest.skip("confirmation module absent on the base")
        raise
    return confirm


class Terminal:
    """Record the order of writes and response requests."""

    def __init__(self, *steps):
        self.steps = iter(steps)
        self.events = []

    def read(self, prompt):
        self.events.append(("read", prompt))
        response = next(self.steps)
        if isinstance(response, BaseException):
            raise response
        return response

    def write(self, text):
        self.events.append(("write", text))

    @property
    def output(self):
        return [text for event, text in self.events if event == "write"]

    @property
    def prompts(self):
        return [text for event, text in self.events if event == "read"]


def recording_classifier(*assessments):
    calls = []
    results = iter(assessments)

    def classify(source, *, origin, label):
        calls.append((source, origin, label))
        return next(results)

    return classify, calls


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
def test_hidden_chars_refused_by_decoder_and_gate_but_rendered_safely(dialog, char, escaped):
    source = f"printf 'a{char}b'"
    assert isinstance(proposal.parse(response(source)), proposal.Rejected)
    assert gate.classify(source, origin="proposal").rejected
    denied = Terminal()
    assert dialog.confirm(source, denied.read, denied.write, width=80) is None
    assert f"  | printf 'a{escaped}b' |" in denied.output
    assert any(line.startswith("Refused: ") for line in denied.output)
    assert denied.prompts == []


def test_typed_tab_is_shown_and_returned_exactly(dialog):
    source = "  printf\t'hello'  "
    terminal = Terminal("y")
    assert dialog.confirm(
        source, terminal.read, terminal.write, origin="typed", width=80,
    ) == source
    assert r"  |   printf\u{9}'hello'   |" in terminal.output


@pytest.mark.parametrize(
    ("reply", "approved"),
    [("", False), ("\x1b", False), (KeyboardInterrupt(), False), (EOFError(), False),
     ("yes", False), ("y ", False), ("y", True)],
)
def test_mutating_confirmation_uses_default_no(dialog, reply, approved):
    source = "printf 'a\tb'  "
    terminal = Terminal(reply)
    result = dialog.confirm(source, terminal.read, terminal.write, label="read-only", width=80)
    assert result == (source if approved else None)
    assert terminal.output == [
        "Command (class: mutating, 1 command):",
        r"  | printf 'a\u{9}b'   |",
    ]
    assert len(terminal.prompts) == 1


def test_preview_and_confirmation_share_the_full_frame(dialog, monkeypatch):
    monkeypatch.setenv("COLUMNS", "36")
    source = "printf 'caf\xe9 " + "x" * 100 + "'" + "\n" + r"printf '\tail-marker'  "
    terminal = Terminal("y")
    assert dialog.confirm(source, terminal.read, terminal.write, label="read-only") == source
    shown = preview(source).splitlines()
    assert shown[0] == terminal.output[0].replace("Command", "Proposed command", 1)
    assert terminal.output[1:] == shown[1:-1]
    assert all(len(row) <= 36 for row in terminal.output[1:])
    assert any(r"\u{e9}" in row for row in terminal.output)
    assert any(r"\\tail-marker" in row for row in terminal.output)


def test_confirm_survives_tiny_terminal(dialog, monkeypatch):
    monkeypatch.setenv("COLUMNS", "2")
    terminal = Terminal("y")
    assert dialog.confirm("ls", terminal.read, terminal.write) == "ls"
    assert terminal.output[1:] == ["|l>", "|s|"]


def test_parser_failure_refuses_without_crashing(dialog, monkeypatch):
    from nl_shell.gate import parse

    def broken_walk(_source):
        raise RuntimeError("forced parser error")

    monkeypatch.setattr(parse, "shell_layer", broken_walk)
    source = "printf failure"
    assert "class: privileged, command count unavailable" in preview(source)
    terminal = Terminal()
    assert dialog.confirm(source, terminal.read, terminal.write) is None
    assert any(line.startswith("Refused: could not class") for line in terminal.output)
    assert "  | printf failure |" in terminal.output
    assert terminal.prompts == []


@pytest.mark.parametrize("reply", ["y", "later", "ignored", "build"])
def test_destructive_uses_first_contributing_operation_in_source_order(dialog, reply):
    source = "printf ignored; rm -r build; rm -r later"
    verdict = gate.Result("destructive", (), False)
    operations = (
        dialog.Operation(source.rindex("rm"), "destructive", "later"),
        dialog.Operation(0, "mutating", "ignored"),
        dialog.Operation(source.index("rm"), "destructive", "build"),
    )
    classifier, calls = recording_classifier(dialog.Assessment(verdict, operations))
    terminal = Terminal(reply)
    result = dialog.confirm(source, terminal.read, terminal.write, classifier=classifier, width=80)
    assert result == (source if reply == "build" else None)
    assert calls == [(source, "proposal", None)]
    assert "3 commands" in terminal.output[0]
    assert "Type `build`" in terminal.prompts[0]


@pytest.mark.parametrize(
    ("target", "shown"),
    [("caf\xe9", r"caf\u{e9}"), (r"build\old", r"build\\old"), ("with`tick", r"with\u{60}tick")],
)
def test_type_exactly_the_displayed_operand(dialog, target, shown):
    source = f"rm -r '{target}'"
    verdict = gate.Result("destructive", (), False)
    assessment = dialog.Assessment(verdict, (dialog.Operation(0, "destructive", target),))
    for reply, approved in [(target, False), (shown, True)]:
        classifier, _ = recording_classifier(assessment)
        terminal = Terminal(reply)
        assert dialog.confirm(source, terminal.read, terminal.write, classifier=classifier) == (
            source if approved else None
        )
        assert f"Type `{shown}`" in terminal.prompts[0]


@pytest.mark.parametrize("reply", ["update", "yes", "\x1b"])
def test_privileged_marks_part_and_uses_explicit_targetless_fact(dialog, reply):
    source = "printf before; sudo apt update"
    start = source.index("sudo")
    assessment = dialog.Assessment(
        gate.Result("privileged", (), False),
        (dialog.Operation(start, "privileged", None),),
        ((start, len(source)),),
    )
    classifier, _ = recording_classifier(assessment)
    terminal = Terminal(reply)
    result = dialog.confirm(source, terminal.read, terminal.write, classifier=classifier, width=80)
    assert result == (source if reply == "yes" else None)
    assert terminal.output == [
        "Command (class: privileged, 2 commands):",
        "  | printf before;  >|",
        "  ! sudo apt update |",
    ]
    assert "Type `yes`" in terminal.prompts[0]


@pytest.mark.parametrize("missing", ["destructive-target", "privileged-target", "privileged-span"])
def test_missing_high_class_facts_decline_without_a_prompt(dialog, missing):
    cls = missing.split("-")[0]
    source = "sudo apt update" if cls == "privileged" else "rm -r build"
    assessment = dialog.Assessment(
        gate.Result(cls, (), False),
        operations=(dialog.Operation(0, cls, None),) if missing.endswith("span") else (),
        privileged_spans=((0, len(source)),) if missing == "privileged-target" else (),
    )
    classifier, _ = recording_classifier(assessment)
    terminal = Terminal()
    assert dialog.confirm(source, terminal.read, terminal.write, classifier=classifier) is None
    assert terminal.output[-1] == "Confirmation unavailable: missing operation details."
    assert terminal.prompts == []


@pytest.mark.parametrize("cls", ["mutating", "session-altering", "destructive"])
@pytest.mark.parametrize("warm", [False, True])
@pytest.mark.parametrize("waiting", [False, True])
def test_credential_sensitive_location_and_waiting_notices(dialog, cls, warm, waiting):
    source = "printf hello"
    background = b"buffered secret text" if waiting else b""
    assessment = dialog.Assessment(
        gate.Result(cls, (), False),
        (dialog.Operation(0, cls, None),),
        sensitive_location="/private\nfile\t\x1b",
    )
    classifier, _ = recording_classifier(assessment)
    terminal = Terminal("yes" if cls == "destructive" else "y")
    assert dialog.confirm(
        source, terminal.read, terminal.write, classifier=classifier,
        credentials_warm=warm, background_waiting=bool(background), width=80,
    ) == source
    assert (
        "sudo credentials are cached: this command can gain root without a password."
        in terminal.output
    ) is warm
    assert ("background output waiting" in terminal.output) is waiting
    assert "buffered secret text" not in "\n".join(terminal.output)
    assert r"Sensitive location: /private\u{a}file\u{9}\u{1b}" in terminal.output


@pytest.mark.parametrize(("reply", "approved"), [("", False), ("y", True)])
def test_sensitive_read_only_still_requires_approval(dialog, reply, approved):
    source = "cat /private"
    assessment = dialog.Assessment(
        gate.Result("read-only", (), False), sensitive_location="/private"
    )
    classifier, _ = recording_classifier(assessment)
    terminal = Terminal(reply)
    result = dialog.confirm(source, terminal.read, terminal.write, classifier=classifier, width=80)
    assert result == (source if approved else None)
    assert terminal.events[-2] == ("write", "Sensitive location: /private")
    assert "Type `y`" in terminal.prompts[0]


def real_classifier(dialog):
    calls = []

    def classify(source, *, origin, label):
        calls.append((source, origin, label))
        return dialog.Assessment(gate.classify(source, origin=origin, label=label))

    return classify, calls


@pytest.mark.parametrize("reply", ["", "y"])
def test_edit_discards_the_model_label_and_prompts_for_the_new_class(dialog, reply):
    source = "printf start"
    edited = "  f() { printf edited; }  "
    terminal = Terminal(dialog.Action.EDIT, edited, reply)
    classifier, calls = real_classifier(dialog)
    result = dialog.confirm(
        source, terminal.read, terminal.write, label="mutating", classifier=classifier, width=80,
    )
    assert result == (edited if reply == "y" else None)
    assert calls == [(source, "proposal", "mutating"), (edited, "typed", None)]
    assert terminal.events[-4:-1] == [
        ("write", "Command (class: session-altering, 1 command):"),
        ("write", "  | " + edited + " |"),
        ("write", "This command can change how later commands are classified."),
    ]
    assert "Type `y`" in terminal.events[-1][1]


def test_gate_rejects_an_edit_before_requesting_approval(dialog):
    source = "printf start"
    edited = "printf nope 3>bad"
    terminal = Terminal(dialog.Action.EDIT, edited)
    classifier, calls = real_classifier(dialog)
    assert dialog.confirm(
        source, terminal.read, terminal.write,
        label="mutating", classifier=classifier, width=80,
    ) is None
    assert calls == [(source, "proposal", "mutating"), (edited, "typed", None)]
    assert terminal.events[-3:-1] == [
        ("write", "Command (class: mutating, 1 command):"),
        ("write", "  | printf nope 3>bad |"),
    ]
    assert terminal.events[-1][1].startswith("Refused: redirection rejected")
    assert len(terminal.prompts) == 2  # initial decision and edit field


@pytest.mark.parametrize("reply", ["y", "build"])
def test_edit_to_destructive_requires_its_own_operand_response(dialog, reply):
    source = "printf start"
    edited = "  rm -r build\nprintf done  "
    classifier, calls = recording_classifier(
        dialog.Assessment(gate.Result("mutating", (), False), sensitive_location="/old"),
        dialog.Assessment(
            gate.Result("destructive", (), False),
            (dialog.Operation(2, "destructive", "build"),),
            sensitive_location="/new",
        ),
    )
    terminal = Terminal(dialog.Action.EDIT, edited, reply)
    result = dialog.confirm(
        source, terminal.read, terminal.write, classifier=classifier, label="read-only", width=80,
    )
    assert result == (edited if reply == "build" else None)
    assert calls == [(source, "proposal", "read-only"), (edited, "typed", None)]
    assert "Sensitive location: /old" in terminal.output
    assert terminal.events[-5:-1] == [
        ("write", "Command (class: destructive, 2 commands):"),
        ("write", r"  |   rm -r build\u{a} |"),
        ("write", "  | printf done   |"),
        ("write", "Sensitive location: /new"),
    ]
    assert "Type `build`" in terminal.prompts[-1]


def test_read_only_edit_gets_a_fresh_response(dialog):
    terminal = Terminal(dialog.Action.EDIT, "ls", "")
    classifier, calls = recording_classifier(
        dialog.Assessment(gate.Result("mutating", (), False)),
        dialog.Assessment(gate.Result("read-only", (), False)),
    )
    assert dialog.confirm(
        "printf start", terminal.read, terminal.write, classifier=classifier, width=80,
    ) is None
    assert calls == [("printf start", "proposal", None), ("ls", "typed", None)]
    assert terminal.events[-3:-1] == [
        ("write", "Command (class: read-only, 1 command):"),
        ("write", "  | ls |"),
    ]
    assert "Type `y`" in terminal.prompts[-1]


def test_each_edit_is_reclassified_and_only_the_last_source_is_returned(dialog):
    source = "printf start"
    first = "f() { printf first; }"
    last = "  printf\t'last'  "
    terminal = Terminal(dialog.Action.EDIT, first, dialog.Action.EDIT, last, "y")
    classifier, calls = real_classifier(dialog)
    assert dialog.confirm(
        source, terminal.read, terminal.write, classifier=classifier, label="mutating",
        width=80,
    ) == last
    assert calls == [
        (source, "proposal", "mutating"),
        (first, "typed", None),
        (last, "typed", None),
    ]
    assert [line for line in terminal.output if line.startswith("Command (class:")] == [
        "Command (class: mutating, 1 command):",
        "Command (class: session-altering, 1 command):",
        "Command (class: mutating, 1 command):",
    ]
    assert len(terminal.prompts) == 5


@pytest.mark.parametrize("reply", ["", "\x03", "\x1b", KeyboardInterrupt(), EOFError()])
def test_dismissed_edit_never_reuses_previous_candidate(dialog, reply):
    source = "printf start"
    terminal = Terminal(dialog.Action.EDIT, reply)
    classifier, calls = real_classifier(dialog)
    assert dialog.confirm(source, terminal.read, terminal.write, classifier=classifier) is None
    assert calls == [(source, "proposal", None)]
