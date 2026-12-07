"""Turn-boundary regressions. The only executor here records Session.run calls."""
import io
import json
from types import SimpleNamespace

import pytest

from nl_shell import cli, confirm, gate, prompts, repl
from nl_shell.backend import RecordingStub
from nl_shell.reader import StateItem
from nl_shell.session import Session, SessionError

REVIEW = "Approve with y [No]: "
STAGED = "Approve staged command with y [No]: "
EXPLICIT = "Approve [No]: "
TYPED_YES = "Type yes to approve [No]: "
EDIT = "Edit command: "
CLOSED = "Command not submitted: execution authority unavailable."
REFUSE = '{"kind":"refuse","reason":"unsafe-request"}'
CLARIFY = '{"kind":"clarify","reason":"missing-information"}'
FOREGROUND = b"foreground-must-not-be-model-state"
BACKGROUND = b"background-must-not-be-model-state"
PRIVILEGED = "sudo echo original-privileged"
REPLACEMENT = "sudo echo clean-replacement"
FRESH = "sudo echo independently-typed"
DESTRUCTIVE = "rm -rf ~"


def command(source, risk="read-only"):
    return json.dumps({"kind": "command", "command": source, "risk": risk})


def assessed(source, origin, label=None, *, snapshot="current"):
    return ("assess", source, origin, label, snapshot)


def reply(prompt, value):
    return ("reply", prompt, value)


def submit(source, terminal=None):
    return ("submit", source, terminal)


class Script:
    """Reserve replies for the named prompt within each turn, even on the RED leg."""

    def __init__(self, trace, turns):
        self.trace = trace
        self.turns = iter(turns)
        self.replies = iter(())

    def __call__(self, prompt):
        if prompt == "nl> ":
            step = next(self.turns, None)
            if step is None:
                raise EOFError
            source, *replies = (step,) if isinstance(step, str) else step
            self.replies = iter(replies)
            return source
        expected, value, *callbacks = next(self.replies, ("", ""))
        if prompt != expected:
            return ""
        self.trace.append(reply(prompt, value))
        for callback in callbacks:
            callback()
        return value


class RecordingSession:
    def __init__(self, trace, outcomes=None):
        self.trace = trace
        self.outcomes = outcomes or {}
        self.snapshot = SimpleNamespace(name="current")
        self.protected = object()
        self.background_waiting = True
        self.submissions = []

    def take_background_output(self):
        return BACKGROUND

    def close(self):
        self.trace.append(("close",))

    def run(self, source, *, terminal=None):
        self.trace.append(submit(source, terminal))
        self.submissions.append(source)
        outcome = self.outcomes.get(source, (True, 0))
        if isinstance(outcome, Exception):
            raise outcome
        ran, status = outcome
        self.snapshot = SimpleNamespace(name=f"after {source}")
        return SimpleNamespace(
            ran=ran, status=status, snapshot=self.snapshot, output=FOREGROUND,
            text=FOREGROUND.decode(),
        )


def authority(trace, verdicts, *, protected=True):
    """Report a complete fixture verdict, deliberately independent of the model label."""

    def assess(source, *, origin, label, session, snapshot):
        trace.append(assessed(source, origin, label, snapshot=snapshot.name))
        cls, operand, rejected = verdicts.get(source, ("read-only", confirm.Operand.UNKNOWN, False))
        if cls is None:
            return None
        return repl.Authorization(
            confirm.Assessment(gate.Result(cls, (), rejected), operand),
            session.protected if protected else None,
        )

    return assess


def verdict(cls, operand=confirm.Operand.ABSENT, *, rejected=False):
    return cls, operand, rejected


@pytest.fixture
def run(monkeypatch, tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setenv("COLUMNS", "80")

    def exercise(turns, responses=(), verdicts=None, *, state=(), outcomes=None):
        trace = []
        session = RecordingSession(trace, outcomes)
        stub = RecordingStub(responses)
        out = io.StringIO()
        runner = repl.Repl(
            Script(trace, turns),
            out,
            backend=stub,
            prompts=prompts.Prompts("One command per request.", (), "{state}\n{request}", ()),
        )
        monkeypatch.setattr(runner, "_session", session, raising=False)
        monkeypatch.setattr(runner, "_authority", authority(trace, verdicts or {}), raising=False)
        if state:
            monkeypatch.setattr(runner, "_state_items", lambda: state, raising=False)
        assert runner.run() == 0
        return SimpleNamespace(trace=trace, session=session, stub=stub, out=out.getvalue())

    return exercise


def test_routes_bind_source_origin_snapshot_and_consent(run):
    plain = "echo plain"
    forced = "echo 'forced   source'"
    routed = "printf '%s' 'routed  source'"
    staged = "echo staged\nprintf '%s' 'second line'"
    declined = "echo declined"
    rejected = "echo rejected"
    reviewed = "echo before-edit"
    edited = "echo  after-edit "
    run_result = run(
        [
            "", ":status", "?ask only", "@@agent only", plain, "\\" + forced, "list the things",
            ("@stage this", (STAGED, "y")), ("@stage and decline", (STAGED, "no")),
            "\\" + rejected,
            ("@edit and decline", (REVIEW, "e"), (EDIT, edited), (STAGED, "")),
            ("@edit and approve", (REVIEW, "e"), (EDIT, edited), (STAGED, "y")),
            "@refusal", "@clarification", "@malformed", ":quit",
        ],
        [
            command(routed), command(staged), command(declined), command(reviewed),
            command(reviewed), REFUSE, CLARIFY, "{",
        ],
        {rejected: verdict("mutating", rejected=True), reviewed: verdict("mutating")},
    )
    assert run_result.trace == [
        assessed(plain, "typed"), submit(plain),
        assessed(forced, "typed", snapshot=f"after {plain}"), submit(forced),
        assessed(routed, "proposal", "read-only", snapshot=f"after {forced}"), submit(routed),
        assessed(staged, "proposal", "read-only", snapshot=f"after {routed}"),
        reply(STAGED, "y"), submit(staged),
        assessed(declined, "proposal", "read-only", snapshot=f"after {staged}"), reply(STAGED, "no"),
        assessed(rejected, "typed", snapshot=f"after {staged}"),
        assessed(reviewed, "proposal", "read-only", snapshot=f"after {staged}"), reply(REVIEW, "e"),
        reply(EDIT, edited), assessed(edited, "typed", snapshot=f"after {staged}"), reply(STAGED, ""),
        assessed(reviewed, "proposal", "read-only", snapshot=f"after {staged}"), reply(REVIEW, "e"),
        reply(EDIT, edited), assessed(edited, "typed", snapshot=f"after {staged}"), reply(STAGED, "y"),
        submit(edited),
    ]
    assert run_result.session.submissions == [plain, forced, routed, staged, edited]
    assert len(run_result.stub.inputs) == 8
    assert rejected not in run_result.out
    assert "  | echo staged\n  | printf '%s' 'second line'" in run_result.out


def test_destructive_class_requires_its_literal_operand(run):
    result = run(
        [("@destroy", (EXPLICIT, answer)) for answer in ("", "no", "y", "~")],
        [command(DESTRUCTIVE)] * 4,
        {DESTRUCTIVE: verdict("destructive", "~")},
    )
    assert result.trace == [
        event
        for answer in ("", "no", "y", "~")
        for event in (assessed(DESTRUCTIVE, "proposal", "read-only"), reply(EXPLICIT, answer))
    ] + [submit(DESTRUCTIVE)]
    assert result.session.submissions == [DESTRUCTIVE]
    assert result.out.count("Confirmation: destructive") == 4


def test_model_label_can_raise_complete_fixture_class_but_not_skip_consent(run):
    result = run(
        [("list possible changes", (EXPLICIT, "y")), ("list possible changes", (EXPLICIT, "~"))],
        [command(DESTRUCTIVE, "destructive")] * 2,
        {DESTRUCTIVE: verdict("read-only", "~")},
    )
    assert result.trace == [
        assessed(DESTRUCTIVE, "proposal", "destructive"), reply(EXPLICIT, "y"),
        assessed(DESTRUCTIVE, "proposal", "destructive"), reply(EXPLICIT, "~"), submit(DESTRUCTIVE),
    ]
    assert result.session.submissions == [DESTRUCTIVE]
    assert result.out.count("Confirmation: destructive") == 2


def test_tainted_privilege_is_discarded_and_each_new_candidate_needs_consent(run):
    result = run(
        [
            "@unusable clean-room reply",
            ("@decline clean-room replacement", (TYPED_YES, "no")),
            ("@approve clean-room replacement", (TYPED_YES, "yes")),
            ("\\" + FRESH, (TYPED_YES, "y")),
            ("\\" + FRESH, (TYPED_YES, "yes")),
        ],
        [
            command(PRIVILEGED), CLARIFY,
            command(PRIVILEGED), command(REPLACEMENT),
            command(PRIVILEGED), command(REPLACEMENT),
        ],
        {s: verdict("privileged") for s in (PRIVILEGED, REPLACEMENT, FRESH)},
        state=(
            StateItem("untrusted", "untrusted-source-marker"),
            StateItem("trusted", "trusted-metadata-marker"),
            StateItem("local-reference", "local-reference-marker"),
            StateItem("secret", "secret-marker"),
            StateItem("SECRET", "mixed-case-secret-marker"),
            StateItem("unknown", "unknown-label-marker"),
            StateItem("", "unlabelled-marker"),
        ),
    )
    terminal = result.session.protected
    snapshot = f"after {REPLACEMENT}"
    assert result.trace == [
        assessed(PRIVILEGED, "proposal", "read-only"),
        assessed(PRIVILEGED, "proposal", "read-only"),
        assessed(REPLACEMENT, "proposal", "read-only"), reply(TYPED_YES, "no"),
        assessed(PRIVILEGED, "proposal", "read-only"),
        assessed(REPLACEMENT, "proposal", "read-only"), reply(TYPED_YES, "yes"),
        submit(REPLACEMENT, terminal),
        assessed(FRESH, "typed", snapshot=snapshot), reply(TYPED_YES, "y"),
        assessed(FRESH, "typed", snapshot=snapshot), reply(TYPED_YES, "yes"),
        submit(FRESH, terminal),
    ]
    assert result.session.submissions == [REPLACEMENT, FRESH]
    assert PRIVILEGED not in result.out
    assert "  * " + REPLACEMENT in result.out
    assert len(result.stub.inputs) == 6
    for i, messages in enumerate(result.stub.inputs):
        request = messages[-1].content
        assert ("untrusted-source-marker" in request) == (i % 2 == 0)
        assert "trusted-metadata-marker" in request and "local-reference-marker" in request
        outbound = "\n".join(message.content for message in messages)
        assert "secret-marker" not in outbound
        assert "unknown-label-marker" not in outbound and "unlabelled-marker" not in outbound


def test_unclassified_tainted_preview_is_withheld_but_clean_fixture_can_submit(run):
    source = "echo incomplete"
    control = "echo complete"
    result = run(
        [("@incomplete", (STAGED, "y")), ("@complete", (STAGED, "y"))],
        [command(source), command(control)],
        {source: verdict(None)},
        state=(StateItem("untrusted", "file source"),),
    )
    assert result.trace == [
        assessed(source, "proposal", "read-only"),
        assessed(control, "proposal", "read-only"), reply(STAGED, "y"), submit(control),
    ]
    assert result.session.submissions == [control]
    assert "file source" in result.stub.inputs[0][-1].content
    assert source not in result.out and CLOSED in result.out


@pytest.mark.parametrize(
    ("cls", "prompt", "approved"),
    [("mutating", REVIEW, "y"), ("session-altering", REVIEW, "y"), ("destructive", TYPED_YES, "yes")],
)
def test_tainted_nonprivileged_proposals_disclose_sources_and_still_require_consent(
    run, cls, prompt, approved,
):
    source = "echo tainted-proposal"
    result = run(
        [("@no", (prompt, "no")), ("@approve", (prompt, approved))],
        [command(source)] * 2,
        {source: verdict(cls)},
        state=(StateItem("untrusted", "file: checkout README"),),
    )
    assert result.trace == [
        assessed(source, "proposal", "read-only"), reply(prompt, "no"),
        assessed(source, "proposal", "read-only"), reply(prompt, approved), submit(source),
    ]
    assert result.session.submissions == [source]
    assert result.out.count(
        "Suggested after reading untrusted text:\n  | file: checkout README\n"
    ) == 2
    assert result.out.count(f"Confirmation: {cls}") == 2


def test_model_gets_only_the_last_completed_control_status(run):
    completed, not_run, error, declined = ("echo " + name for name in (
        "completed", "not-run", "session-error", "declined",
    ))
    result = run(
        [
            "@before", completed, "@after completion", ("\\" + declined, (REVIEW, "no")),
            "@after decline", not_run, "@after no start", error, "@after error",
        ],
        [REFUSE] * 5,
        {declined: verdict("mutating")},
        outcomes={
            completed: (True, 37), not_run: (False, 81), error: SessionError("not submitted"),
        },
    )
    assert result.trace == [
        assessed(completed, "typed"), submit(completed),
        assessed(declined, "typed", snapshot=f"after {completed}"), reply(REVIEW, "no"),
        assessed(not_run, "typed", snapshot=f"after {completed}"), submit(not_run),
        assessed(error, "typed", snapshot=f"after {not_run}"), submit(error),
    ]
    assert result.session.submissions == [completed, not_run, error]
    assert len(result.stub.inputs) == 5
    for i, messages in enumerate(result.stub.inputs):
        outbound = "\n".join(message.content for message in messages)
        assert ("[trusted] Previous command exit status: 37" in outbound) == bool(i)
        assert "81" not in outbound
        assert FOREGROUND.decode() not in outbound and BACKGROUND.decode() not in outbound


def test_approval_is_invalidated_by_snapshot_change(monkeypatch):
    trace = []
    session = RecordingSession(trace)
    source = "echo snapshot-bound"

    def change_snapshot():
        session.snapshot = SimpleNamespace(name="changed-during-review")

    runner = repl.Repl(
        Script(trace, [
            ("\\" + source, (REVIEW, "y", change_snapshot)),
            ("\\" + source, (REVIEW, "y")),
        ]),
        io.StringIO(),
    )
    monkeypatch.setattr(runner, "_session", session, raising=False)
    monkeypatch.setattr(runner, "_authority", authority(trace, {source: verdict("mutating")}),
                        raising=False)
    assert runner.run() == 0
    assert trace == [
        assessed(source, "typed"), reply(REVIEW, "y"),
        assessed(source, "typed", snapshot="changed-during-review"), reply(REVIEW, "y"),
        submit(source),
    ]
    assert session.submissions == [source]


@pytest.mark.parametrize("missing", ["snapshot", "protected terminal"])
def test_missing_session_evidence_blocks_same_privileged_turn(monkeypatch, missing):
    trace = []
    session = RecordingSession(trace)
    out = io.StringIO()
    source = "sudo echo protected-control"
    current = session.snapshot
    if missing == "snapshot":
        session.snapshot = None

    def restore_evidence():
        session.snapshot = current
        monkeypatch.setattr(runner, "_authority", authority(trace, verds), raising=False)

    def transitions(prompt):
        # Restore the missing capability before the second turn, never during its review.
        if prompt == "nl> " and out.getvalue():
            restore_evidence()
        return script(prompt)

    script = Script(trace, [("\\" + source, (TYPED_YES, "yes"))] * 2)
    runner = repl.Repl(transitions, out)
    verds = {source: verdict("privileged")}
    monkeypatch.setattr(runner, "_session", session, raising=False)
    monkeypatch.setattr(
        runner, "_authority", authority(trace, verds, protected=(missing != "protected terminal")),
        raising=False,
    )
    assert runner.run() == 0
    denied = [assessed(source, "typed")] if missing == "protected terminal" else []
    assert trace == denied + [
        assessed(source, "typed"), reply(TYPED_YES, "yes"), submit(source, session.protected),
    ]
    assert session.submissions == [source]
    assert CLOSED in out.getvalue()


def test_cli_incomplete_gate_never_authorizes_confirmation(monkeypatch, tmp_path):
    source = "echo cli-control"
    trace = []
    session = RecordingSession(trace)
    release = tmp_path / "os-release"
    release.write_text("ID=ubuntu\nVERSION_ID=26.04\n", encoding="utf-8")
    real_classify = gate.classify

    def record_real(source, *, origin, label):
        result = real_classify(source, origin=origin, label=label)
        trace.append(("real assessment", source, origin, label, result.cls, result.rejected))
        return result

    def start():
        trace.append(("start", session.snapshot.name))
        return session

    def launch():
        out = io.StringIO()
        stub = RecordingStub([command(source)])
        monkeypatch.setattr(cli.teacher_client, "TeacherClient", lambda *args, **kwargs: stub)

        def interactive(cls, status_lines=(), **kwargs):
            script = Script(trace, [("@perform harmless control", (REVIEW, "y"))])
            return cls(script, out, status_lines, **kwargs)

        monkeypatch.setattr(repl.Repl, "interactive", classmethod(interactive))
        assert cli.main(["--target", "ubuntu-26.04"], os_release_paths=[release]) == 0
        return out.getvalue(), stub

    monkeypatch.setattr(gate, "classify", record_real)
    monkeypatch.setattr(Session, "start", staticmethod(start))
    closed_output, first_stub = launch()
    denied_trace = trace[:]
    monkeypatch.setattr(
        cli, "_turn_authority", lambda: authority(trace, {source: verdict("mutating")}),
        raising=False,
    )
    authorized_output, second_stub = launch()
    assert denied_trace == [("real assessment", source, "proposal", "read-only", "mutating", False)]
    assert trace == denied_trace + [
        ("start", "current"), assessed(source, "proposal", "read-only"), reply(REVIEW, "y"),
        submit(source), ("close",),
    ]
    assert session.submissions == [source]
    assert first_stub.inputs == second_stub.inputs and len(first_stub.inputs) == 1
    assert CLOSED in closed_output and "Confirmation:" not in closed_output
    assert "Confirmation: mutating" in authorized_output
