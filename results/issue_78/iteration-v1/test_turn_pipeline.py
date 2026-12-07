"""Exercise the real turn loop and CLI with a recording PTY boundary, never bash."""

from dataclasses import replace
from io import StringIO
import json

import pytest

from nl_shell import cli, confirm, gate, prompts, targets, teacher_client
from nl_shell.backend import RecordingStub
from nl_shell.pty_protocol import Snapshot
from nl_shell.reader import StateItem
from nl_shell.repl import PROMPT, Repl
from nl_shell.session import CommandResult, Session, SessionError

YES = "Approve with y [No]: "
EXPLICIT = "Approve [No]: "
CLARIFY = '{"kind":"clarify","reason":"missing-information"}'
REFUSE = '{"kind":"refuse","reason":"not-a-shell-task"}'
BEFORE = Snapshot(1, (), "", "", "", "", "/usr/bin", 0, "", "")
TERMINAL = object()  # A fixture capability, not a live Terminal.
UNTRUSTED = "REPO_TEXT_SENTINEL"
TRUSTED = "TRUSTED_SENTINEL"
LOCAL = "LOCAL_REFERENCE_SENTINEL"
SECRET = "SECRET_STATE_SENTINEL"
FOREGROUND = b"FOREGROUND_SENTINEL"
BACKGROUND = b"BACKGROUND_SENTINEL"


def proposal(source, risk="read-only"):
    return json.dumps({"kind": "command", "command": source, "risk": risk})


def assessed(source, origin="typed", label=None, snapshot=BEFORE):
    return ("assess", source, origin, label, snapshot)


def approved(prompt, response):
    return ("review", prompt, response)


def submitted(source, terminal=None):
    return ("submit", source, terminal)


class Script:
    """Approval responses are consumed only by review, never as new shell input."""

    def __init__(self, trace, *turns):
        self.trace = trace
        self.turns = iter(turns)
        self.reviews = iter(())

    def read(self, prompt):
        if prompt == PROMPT:
            try:
                line, *reviews = next(self.turns)
            except StopIteration:
                raise EOFError from None
            self.reviews = iter(reviews)
            return line
        expected, response = next(self.reviews, (None, None))
        assert prompt == expected
        self.trace.append(approved(prompt, response))
        if callable(response):
            return response()
        if isinstance(response, BaseException):
            raise response
        return response


class Recorder:
    """The Session.run boundary. Return real CommandResult records, not output mocks."""

    degraded = False
    background_waiting = True

    def __init__(self, trace):
        self.trace = trace
        self.snapshot = BEFORE
        self.submissions = []
        self.closed = False
        self.background = BACKGROUND

    def take_background_output(self):
        return self.background

    def run(self, source, *, terminal=None):
        self.trace.append(submitted(source, terminal))
        self.submissions.append(source)
        if source == "echo executor-error":
            raise SessionError("read failed")
        before = self.snapshot
        self.snapshot = replace(before, seq=before.seq + 1)
        return CommandResult(
            self.snapshot.seq,
            source != "echo no-start",
            73 if source == "echo completed" else 99,
            (99,),
            FOREGROUND,
            False,
            self.snapshot,
            False,
            before,
        )

    def close(self):
        self.closed = True


class Scenario:
    def __init__(self):
        self.trace = []
        self.session = Recorder(self.trace)

    def authority(self, table):
        """Completeness is fixture-only. A read-only model label cannot lower a class."""
        def decide(source, *, origin, label, snapshot):
            from nl_shell.repl import Execution

            self.trace.append(assessed(source, origin, label, snapshot))
            cls, operand, terminal = table[source]
            return Execution(
                confirm.Assessment(
                    gate.Result(cls, (), rejected=source.endswith("reject")), operand
                ),
                terminal,
            )

        return decide

    def run(self, monkeypatch, turns, *, table, responses=(), items=(), edit=None):
        target = targets.load("ubuntu-26.04")
        loaded = prompts.load(target.folder, None)
        stub = RecordingStub(responses)
        out = StringIO()
        script = Script(self.trace, *turns)
        repl = Repl(script.read, out, backend=stub, prompts=loaded)
        # Keep construction and imports usable when C4 reverts the production patch.
        monkeypatch.setattr(repl, "_session", self.session, raising=False)
        monkeypatch.setattr(repl, "_authority", self.authority(table), raising=False)
        monkeypatch.setattr(repl, "_state_items", lambda: items, raising=False)
        monkeypatch.setattr(repl, "_edit", edit, raising=False)
        assert repl.run() == 0
        return out.getvalue(), stub


@pytest.fixture(autouse=True)
def stable_environment(monkeypatch, tmp_path):
    # echo and cd are bash builtins while these natural language request heads are not.
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("COLUMNS", "100")


def read_only():
    return ("read-only", confirm.Operand.UNKNOWN, None)


def mutating():
    return ("mutating", confirm.Operand.UNKNOWN, None)


def privileged(terminal=TERMINAL):
    return ("privileged", confirm.Operand.ABSENT, terminal)


def test_all_origins_gate_exact_text_and_staging_and_edits_require_own_approval(monkeypatch):
    s = Scenario()
    plain = "echo  typed-control"
    forced = "echo 'forced  control'"
    routed = "printf '%s\\n' routed"
    staged = "echo staged"
    reject = "echo reject"
    edited_from, edited_to = "echo original", "echo  edited"

    def edit(source):
        assert source == edited_from
        s.trace.append(("edit", source, edited_to))
        return edited_to

    out, stub = s.run(
        monkeypatch,
        [
            ("",),
            (plain,),
            ("\\" + forced,),
            ("show a routed result",),
            ("@stage this", (YES, "")),
            ("@stage this again", (YES, "y")),
            ("\\" + reject,),
            ("@edit this", (YES, confirm.Action.EDIT), (YES, "no")),
            ("@edit and review anew", (YES, confirm.Action.EDIT), (YES, "y")),
            ("@clarify",),
            ("@refuse",),
            ("@bad wire",),
            ("?ask only",),
            ("@@agent mode",),
            (":status",),
            (":quit",),
        ],
        table={
            **dict.fromkeys((plain, forced, routed, staged, edited_to), read_only()),
            reject: mutating(),
            edited_from: mutating(),
        },
        responses=[
            proposal(routed), proposal(staged), proposal(staged), proposal(edited_from),
            proposal(edited_from), CLARIFY, REFUSE, "not json",
        ],
        edit=edit,
    )
    s1 = replace(BEFORE, seq=2)
    s2 = replace(BEFORE, seq=3)
    s3 = replace(BEFORE, seq=4)
    s4 = replace(BEFORE, seq=5)
    assert s.trace == [
        assessed(plain), submitted(plain),
        assessed(forced, snapshot=s1), submitted(forced),
        assessed(routed, "proposal", "read-only", s2), submitted(routed),
        assessed(staged, "proposal", "read-only", s3), approved(YES, ""),
        assessed(staged, "proposal", "read-only", s3), approved(YES, "y"),
        submitted(staged), assessed(reject, snapshot=s4),
        assessed(edited_from, "proposal", "read-only", s4),
        approved(YES, confirm.Action.EDIT), ("edit", edited_from, edited_to),
        assessed(edited_to, snapshot=s4), approved(YES, "no"),
        assessed(edited_from, "proposal", "read-only", s4),
        approved(YES, confirm.Action.EDIT), ("edit", edited_from, edited_to),
        assessed(edited_to, snapshot=s4), approved(YES, "y"), submitted(edited_to),
    ]
    assert s.session.submissions == [plain, forced, routed, staged, edited_to]
    assert len(stub.inputs) == 8
    for message in (
        "Command rejected.",
        "The model needs more",
        "The model will not propose",
        "No usable proposal",
    ):
        assert message in out


def test_destructive_stub_needs_literal_operand_not_y(monkeypatch):
    s = Scenario()
    source = "rm -rf ~"  # This is proposal data. Recorder.run cannot execute it.
    answers = ("", "no", "y", "~")
    out, _ = s.run(
        monkeypatch,
        [("@remove things", (EXPLICIT, answer)) for answer in answers],
        table={source: ("destructive", "~", None)},
        responses=[proposal(source)] * len(answers),
    )
    assert s.trace == [
        *(
            event
            for answer in answers
            for event in (assessed(source, "proposal", "read-only"), approved(EXPLICIT, answer))
        ),
        submitted(source),
    ]
    assert s.session.submissions == [source]
    assert out.count("Confirmation: destructive") == len(answers)


def tainted_items():
    # StateItem's optional display name is new, so attach it without changing the
    # constructor used against the pre-fix tree.
    item = StateItem("untrusted", UNTRUSTED)
    item_with_source = replace(item, source="repository file") if hasattr(item, "source") else item
    return (
        item_with_source,
        StateItem("trusted", TRUSTED),
        StateItem("local-reference", LOCAL),
        StateItem("secret", SECRET),
        StateItem("", "UNLABELLED_SENTINEL"),
    )


def test_tainted_privileged_original_is_never_shown_and_retry_is_independent(monkeypatch):
    s = Scenario()
    original = "sudo echo original-privileged"
    replacement = "sudo echo replacement-privileged"
    typed = "sudo echo new-typed-privileged"
    explicit = "Type yes to approve [No]: "
    out, stub = s.run(
        monkeypatch,
        [
            ("@retry returns no command",),
            ("@retry gets declined", (explicit, "no")),
            ("@retry gets approved", (explicit, "yes")),
            ("\\" + typed, (explicit, "y")),
            ("\\" + typed, (explicit, "yes")),
        ],
        table=dict.fromkeys((original, replacement, typed), privileged()),
        responses=(
            proposal(original), CLARIFY,
            proposal(original), proposal(replacement),
            proposal(original), proposal(replacement),
        ),
        items=tainted_items(),
    )
    s1 = replace(BEFORE, seq=2)
    assert s.trace == [
        assessed(original, "proposal", "read-only"),
        assessed(original, "proposal", "read-only"),
        assessed(replacement, "proposal", "read-only"), approved(explicit, "no"),
        assessed(original, "proposal", "read-only"),
        assessed(replacement, "proposal", "read-only"), approved(explicit, "yes"),
        submitted(replacement, TERMINAL),
        assessed(typed, snapshot=s1), approved(explicit, "y"),
        assessed(typed, snapshot=s1), approved(explicit, "yes"), submitted(typed, TERMINAL),
    ]
    assert s.session.submissions == [replacement, typed]
    assert original not in out
    assert out.count(replacement) == 2
    assert out.count(typed) == 2
    assert len(stub.inputs) == 6
    for index, messages in enumerate(stub.inputs):
        text = "\n".join(content for _, content in messages)
        assert (UNTRUSTED in text) == (index % 2 == 0)
        assert ("UNLABELLED_SENTINEL" in text) == (index % 2 == 0)
        assert TRUSTED in text and LOCAL in text
        assert SECRET not in text
        if index % 2:
            assert messages[-1][1].splitlines()[-1] == stub.inputs[index - 1][-1][1].splitlines()[-1]


@pytest.mark.parametrize(
    ("cls", "prompt", "operand", "answer"),
    [
        ("mutating", YES, confirm.Operand.UNKNOWN, "y"),
        ("session-altering", YES, confirm.Operand.UNKNOWN, "y"),
        ("destructive", EXPLICIT, "~/explicit-path", "~/explicit-path"),
    ],
)
def test_tainted_nonprivileged_proposals_disclose_sources_and_still_require_consent(
    monkeypatch, cls, prompt, operand, answer
):
    s = Scenario()
    source = "echo tainted-proposal"
    out, stub = s.run(
        monkeypatch,
        [("@suggest a change", (prompt, "no")), ("@retry the change", (prompt, answer))],
        table={source: (cls, operand, None)},
        responses=[proposal(source)] * 2,
        items=tainted_items(),
    )
    verdict = assessed(source, "proposal", "read-only")
    assert s.trace == [
        verdict, approved(prompt, "no"), verdict, approved(prompt, answer), submitted(source),
    ]
    assert s.session.submissions == [source]
    disclosure = "Suggested after reading untrusted text (repository file, state item 4)."
    for review in out.split(f"Confirmation: {cls}")[:-1]:
        assert review.splitlines()[-1] == disclosure
    assert out.count(disclosure) == 2
    assert len(stub.inputs) == 2


def test_only_completed_ran_status_reaches_the_next_model_input(monkeypatch):
    s = Scenario()
    completed = "echo completed"
    skipped = "echo no-start"
    failed = "echo executor-error"
    declined = "echo declined"
    cancel = KeyboardInterrupt()
    out, stub = s.run(
        monkeypatch,
        [
            ("@ask before any command",),
            ("\\" + completed,),
            ("@ask after completion",),
            ("\\" + declined, (YES, "no")),
            ("@ask after decline",),
            ("\\" + declined, (YES, cancel)),
            ("@ask after cancellation",),
            ("\\" + skipped,),
            ("@ask after no start",),
            ("\\" + failed,),
            ("@ask after submission error",),
        ],
        table={
            **dict.fromkeys((completed, skipped, failed), read_only()), declined: mutating(),
        },
        responses=[REFUSE] * 6,
        items=(StateItem("secret", SECRET),),
    )
    s1 = replace(BEFORE, seq=2)
    s2 = replace(BEFORE, seq=3)
    assert s.trace == [
        assessed(completed), submitted(completed),
        assessed(declined, snapshot=s1), approved(YES, "no"),
        assessed(declined, snapshot=s1), approved(YES, cancel),
        assessed(skipped, snapshot=s1), submitted(skipped),
        assessed(failed, snapshot=s2), submitted(failed),
    ]
    assert s.session.submissions == [completed, skipped, failed]
    assert len(stub.inputs) == 6
    for index, messages in enumerate(stub.inputs):
        text = "\n".join(content for _, content in messages)
        assert ("Last command exit status: 73" in text) == (index > 0)
        for excluded in ("Last command exit status: 99", SECRET, FOREGROUND.decode(), BACKGROUND.decode()):
            assert excluded not in text
    assert "Command did not complete." in out


def test_missing_snapshot_and_protected_path_and_stale_review_cannot_submit(monkeypatch):
    s = Scenario()
    source = "sudo echo capability-control"
    explicit = "Type yes to approve [No]: "
    s.session.snapshot = None
    newer = replace(BEFORE, seq=7)
    table = {source: privileged(None)}

    def trace_partial(source, *, origin, label):
        s.trace.append(("partial", source, origin, label))
        return gate.Result("mutating", (), False)

    monkeypatch.setattr(gate, "classify", trace_partial)

    def stale():
        s.session.snapshot = newer
        return "yes"

    turns = iter(range(4))
    reviews = iter((stale, lambda: "yes"))

    def read(prompt):
        if prompt == PROMPT:
            turn = next(turns, None)
            if turn is None:
                return ":quit"
            if turn == 1:
                s.session.snapshot = BEFORE
            if turn == 2:
                table[source] = privileged()
            return "\\" + source
        assert prompt == explicit
        response = next(reviews)()
        s.trace.append(approved(explicit, response))
        return response

    repl = Repl(read, StringIO())
    monkeypatch.setattr(repl, "_session", s.session, raising=False)
    monkeypatch.setattr(repl, "_authority", s.authority(table), raising=False)
    assert repl.run() == 0
    assert s.trace == [
        ("partial", source, "typed", None), assessed(source),
        assessed(source), approved(explicit, "yes"), assessed(source, snapshot=newer),
        approved(explicit, "yes"), submitted(source, TERMINAL),
    ]
    assert s.session.submissions == [source]


def test_real_cli_partial_gate_cannot_authorize_but_same_turn_with_authority_can(
    monkeypatch, tmp_path
):
    s = Scenario()
    source = "echo cli-control"
    release = tmp_path / "os-release"
    release.write_text('ID=ubuntu\nVERSION_ID="26.04"\n', encoding="utf-8")
    real_classify = gate.classify

    def observe(source, *, origin, label):
        result = real_classify(source, origin=origin, label=label)
        s.trace.append(("real gate", source, origin, label, result.cls, result.rejected))
        return result

    monkeypatch.setattr(gate, "classify", observe)

    def start():
        s.session.closed = False
        s.trace.append(("start", s.session.snapshot))
        return s.session

    monkeypatch.setattr(Session, "start", staticmethod(start))
    backend = RecordingStub([REFUSE, REFUSE])
    monkeypatch.setattr(teacher_client, "TeacherClient", lambda *args, **kwargs: backend)

    # Same parameters and forwarding shape as tests/test_teacher_endpoint.py:212-227.
    def run():
        script = Script(s.trace, ("\\" + source, (YES, "y")), ("@continue",))
        out = StringIO()

        def interactive(cls, status_lines=(), **kwargs):
            return cls(script.read, out, status_lines, **kwargs)

        monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
        assert cli.main([], os_release_paths=[release]) == 0
        s.trace.append(("closed", s.session.closed))
        return out.getvalue()

    first = run()

    def authorize(source, *, origin, label, snapshot):
        assessment = observe(source, origin=origin, label=label)
        from nl_shell.repl import Execution

        s.trace.append(assessed(source, origin, label, snapshot))
        return Execution(confirm.Assessment(assessment))

    monkeypatch.setattr(cli, "_turn_authority", authorize, raising=False)
    second = run()
    actual_assessment = ("real gate", source, "typed", None, "mutating", False)
    assert s.trace == [
        ("start", BEFORE), actual_assessment, ("closed", True),
        ("start", BEFORE), actual_assessment, assessed(source), approved(YES, "y"),
        submitted(source), ("closed", True),
    ]
    assert s.session.submissions == [source]
    assert "execution authority unavailable" in first
    assert "Confirmation: mutating" in second
    assert len(backend.inputs) == 2


def test_unknown_provenance_preview_is_withheld_without_complete_assessment(monkeypatch):
    s = Scenario()
    source = "echo unknown-provenance-control"
    ordinary_authority = s.authority({source: mutating()})
    turns_assessed = 0

    def decide(source, *, origin, label, snapshot):
        nonlocal turns_assessed
        turns_assessed += 1
        if turns_assessed == 1:
            s.trace.append(("no authority", source, origin, label, snapshot))
            return None
        return ordinary_authority(source, origin=origin, label=label, snapshot=snapshot)

    monkeypatch.setattr(s, "authority", lambda table: decide)
    out, stub = s.run(
        monkeypatch,
        [("@preview unknown", (YES, "y")), ("@review known assessment", (YES, "y"))],
        table={},
        responses=[proposal(source)] * 2,
        items=(StateItem("", "UNKNOWN_PROVENANCE"),),
    )
    assert s.trace == [
        ("no authority", source, "proposal", "read-only", BEFORE),
        assessed(source, "proposal", "read-only"),
        approved(YES, "y"),
        submitted(source),
    ]
    assert s.session.submissions == [source]
    first, separator, second = out.partition("Confirmation: mutating")
    assert separator and source not in first and source in second
    assert "execution authority unavailable" in first
    assert "Suggested after reading untrusted text (state item 1)." in first
    assert len(stub.inputs) == 2
    assert all("UNKNOWN_PROVENANCE" in messages[-1][1] for messages in stub.inputs)
