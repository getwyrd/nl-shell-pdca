"""Issue #76, through Repl.run and the assessment-only CLI."""

import io
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from nl_shell import cli, prompts, targets
from nl_shell.backend import BackendError, RecordingStub
from nl_shell.repl import Repl
from nl_shell.session import CommandRefused, Session, SessionError
from test_turn_pipeline import EDIT, EXPLICIT, SIMPLE, SNAPSHOT, STAGE, TERMINAL
from test_turn_pipeline import Recorder, answer, assessment, command

GOAL = "@@record the local steps"
STOP = '{"kind":"stop"}'
SOURCE = "printf '%s' 'candidate  one'"
NEXT = "printf '%s' 'candidate two'"
UNAVAILABLE = "Agent execution unavailable."
CLOSED = "Command not submitted: execution authority unavailable."
DECLINED = "Command not submitted: approval not recorded."
USAGE = "Usage: @@<goal> asks for a bounded loop with approval for each step."


class AgentSession(Recorder):
    pid = 123

    def run(self, source, *, terminal=None):
        outcome = self.outcomes.get(source, (True, 0))
        if isinstance(outcome, BaseException):
            self.trace.append(("submit", source, terminal))
            raise outcome
        self.outcomes[source] = outcome
        result = super().run(source, terminal=terminal)
        if result.ran:
            self.snapshot = replace(self.snapshot)
        return result


class Backend(RecordingStub):
    def __init__(self, trace, responses):
        super().__init__(responses)
        self.trace = trace

    def complete(self, messages, *, schema=None):
        self.trace.append(("model", len(self.inputs) + 1))
        response = super().complete(messages, schema=schema)
        if callable(response):
            return response()
        if isinstance(response, BaseException):
            raise response
        return response


class Harness:
    def __init__(
        self, responses, reviews=(), *, turns=(GOAL,), decision=None, cleanup_error=None
    ):
        self.session = AgentSession()
        self.trace = self.session.trace
        self.backend = Backend(self.trace, responses)
        self.out = io.StringIO()
        self.decisions = {}
        self.assessments = []
        self.reviews = list(reviews)
        self.unexpected = []
        self.cleaned = []
        self.turns = iter(turns)
        self.decision = decision
        self.cleanup_error = cleanup_error
        self.cleanup = SimpleNamespace(session=self.session, invalidate=self.invalidate)
        loaded = prompts.Prompts("agent fixture", (), "State={state}\nRequest={request}", ())
        self.repl = Repl(
            self.read, self.out, backend=self.backend, prompts=loaded,
            session=self.session, authority=self.authorize,
        )
        # Let the behavior tests run against the original entry point on the red leg.
        self.repl._agent_cleanup = self.cleanup
        self.repl._keep_credentials = False

    def read(self, prompt):
        if prompt == "nl> ":
            line = next(self.turns, None)
            if line is None:
                raise EOFError
            self.trace.append(("turn", line))
            return line
        expected, reply = self.reviews.pop(0) if self.reviews else (None, None)
        self.trace.append(("review", prompt))
        if prompt != expected:
            self.unexpected.append((expected, prompt))
            raise EOFError
        if isinstance(reply, BaseException):
            raise reply
        return reply() if callable(reply) else reply

    def authorize(self, source, *, origin, session, snapshot):
        self.trace.append(("gate", source, origin))
        self.assessments.append((session, snapshot, self.session.snapshot))
        if self.decision is not None:
            return self.decision(source)
        return self.decisions.get(source, assessment("read-only"))

    def invalidate(self):
        self.trace.append(("cleanup",))
        self.cleaned.append(self.cleanup.session)
        if self.cleanup_error is not None:
            raise self.cleanup_error

    def run(self, message, *, exit_status=0):
        status = self.repl.run()
        assert message in self.out.getvalue()
        assert status == exit_status
        assert not self.unexpected
        assert not self.reviews
        assert all(
            session is self.session and snapshot is actual
            for session, snapshot, actual in self.assessments
        )


def accepted(source, request, *, prompt=STAGE, terminal=None):
    return [
        ("model", request), ("gate", source, "proposal"),
        ("review", prompt), ("submit", source, terminal),
    ]


def test_cap_fresh_state_and_new_goal():
    steps = [f"echo step-{index}" for index in range(1, 7)]
    ordinary = "echo ordinary"
    h = Harness(
        [*(command(step) for step in steps[:5]), command(steps[5]), STOP],
        [(STAGE, "y")] * 6,
        turns=("\\" + ordinary, GOAL, GOAL),
    )
    h.session.outcomes[ordinary] = True, 37
    h.run("Agent loop reached its 5-step limit.")
    assert h.trace == [
        ("turn", "\\" + ordinary), ("gate", ordinary, "typed"), ("submit", ordinary, None),
        ("turn", GOAL),
        *(event for index, step in enumerate(steps[:5], 1) for event in accepted(step, index)),
        ("cleanup",), ("turn", GOAL), *accepted(steps[5], 6), ("model", 7), ("cleanup",),
    ]
    snapshots = [item[1] for item in h.assessments]
    assert len({id(snapshot) for snapshot in snapshots}) == 7
    assert h.cleaned == [h.session, h.session]
    state_lines = [messages[-1].content.splitlines()[0] for messages in h.backend.inputs]
    state = "State=" + json.dumps([{"label": "trusted", "text": "Last command exit status: 0"}])
    assert state_lines == ["State=", *([state] * 4), "State=", state]
    assert all(GOAL[2:] in messages[-1].content for messages in h.backend.inputs)
    assert h.out.getvalue().count("Staged proposal (read-only)") == 6
    for schema in h.backend.schemas:
        assert schema.name == "agent_loop_v1"
        assert set(schema.schema) == {"type", "additionalProperties", "required", "properties"}
        assert schema.schema["properties"]["kind"]["enum"] == [
            "command", "clarify", "refuse", "stop",
        ]


@pytest.mark.parametrize(("response", "message"), [
    (STOP, "Agent loop stopped at the model's suggestion."),
    ('{ "k\\u0069nd" : "st\\u006fp" }', "Agent loop stopped at the model's suggestion."),
    ('{"kind":"stop","risk":"read-only"}', "No usable proposal"),
    ('{"kind":"stop","kind":"stop"}', "No usable proposal"),
    ('{"kind":"command","kind":"stop","command":"pwd","risk":"read-only"}', "No usable proposal"),
    ('{"kind":"stop","command":"pwd","risk":"read-only"}', "No usable proposal"),
    ('{"kind":"stop","reason":"missing-information"}', "No usable proposal"),
    ('{"kind":"stop","approve":true}', "No usable proposal"),
    ('{"kind":"stop","extra":NaN}', "No usable proposal"),
    ('{"kind":"stop"} {}', "No usable proposal"),
    ('[{"kind":"stop"}]', "No usable proposal"),
    ("not JSON", "No usable proposal"),
    (answer("clarify"), "The model needs more"),
    (answer("refuse"), "The model will not propose"),
    (BackendError("backend failed"), "The model server could not be used"),
    (RuntimeError("unexpected backend error"), "Agent loop did not complete."),
    (EOFError(), "Agent loop interrupted."),
    (KeyboardInterrupt(), "Agent loop interrupted."),
])
def test_model_exit_submits_no_further_step(response, message):
    h = Harness([command(SOURCE), response, command(NEXT)], [(STAGE, "y")])
    h.run(message)
    assert h.trace == [
        ("turn", GOAL), *accepted(SOURCE, 1), ("model", 2), ("cleanup",),
    ]
    assert h.cleaned == [h.session]


@pytest.mark.parametrize(("fault", "message", "reviewed", "submitted"), [
    ("decline", DECLINED, True, False),
    ("read-eof", DECLINED, True, False),
    ("read-interrupt", DECLINED, True, False),
    ("stale", CLOSED, True, False),
    ("degraded", CLOSED, True, False),
    ("replace-session", CLOSED, True, False),
    ("lose-authority", CLOSED, True, False),
    ("reject", "Command rejected.", False, False),
    ("missing-decision", CLOSED, False, False),
    ("gate-error", CLOSED, False, False),
    ("no-run", "No command ran.", True, True),
    ("nonzero", "Command exited with status 37.", True, True),
    ("session-refused", "Command submission did not complete.", True, True),
    ("session-error", "Command submission did not complete.", True, True),
    ("session-oserror", "Command submission did not complete.", True, True),
    ("session-interrupt", "Command submission did not complete.", True, True),
    ("session-exception", "Agent loop did not complete.", True, True),
])
def test_step_failure_submits_no_further_step(fault, message, reviewed, submitted):
    def decide(source):
        if source == NEXT:
            if fault == "reject":
                return assessment("read-only", rejected=True)
            if fault == "missing-decision":
                return None
            if fault == "gate-error":
                raise RuntimeError("gate unavailable")
        return assessment("read-only")

    replacement = AgentSession()

    def approve():
        if fault == "stale":
            h.session.snapshot = replace(h.session.snapshot)
        elif fault == "degraded":
            h.session.degraded = True
        elif fault == "replace-session":
            h.repl._session = replacement
        elif fault == "lose-authority":
            h.repl._authority = None
        return "n" if fault == "decline" else "y"

    replies = {"read-eof": EOFError(), "read-interrupt": KeyboardInterrupt()}
    reviews = [(STAGE, "y"), *([(STAGE, replies.get(fault, approve))] if reviewed else [])]
    h = Harness([command(SOURCE), command(NEXT), command("echo must-not-run")], reviews,
                decision=decide)
    h.session.outcomes[NEXT] = {
        "no-run": (False, 99),
        "nonzero": (True, 37),
        "session-refused": CommandRefused("refused"),
        "session-error": SessionError("session error"),
        "session-oserror": OSError("IO failed"),
        "session-interrupt": KeyboardInterrupt(),
        "session-exception": RuntimeError("unexpected session error"),
    }.get(fault, (True, 0))
    h.run(message)
    tail = [
        *([("review", STAGE)] if reviewed else []),
        *([("submit", NEXT, None)] if submitted else []),
    ]
    assert h.trace == [
        ("turn", GOAL), *accepted(SOURCE, 1), ("model", 2), ("gate", NEXT, "proposal"),
        *tail, ("cleanup",),
    ]
    assert h.cleaned == [h.session]
    assert replacement.trace == []


@pytest.mark.parametrize(("cls", "prompt", "reply", "terminal"), [
    ("mutating", SIMPLE, "y", None),
    ("session-altering", SIMPLE, "y", None),
    ("destructive", EXPLICIT, "candidate", None),
    ("privileged", EXPLICIT, "candidate", TERMINAL),
])
def test_candidate_keeps_class_appropriate_review(cls, prompt, reply, terminal):
    h = Harness([command(SOURCE), STOP], [(prompt, reply)])
    h.decisions[SOURCE] = assessment(cls, "candidate", terminal=terminal)
    h.run("Agent loop stopped")
    assert h.trace == [
        ("turn", GOAL), *accepted(SOURCE, 1, prompt=prompt, terminal=terminal),
        ("model", 2), ("cleanup",),
    ]
    assert f"Confirmation: {cls}" in h.out.getvalue()


@pytest.mark.parametrize(("cls", "reply", "runs"), [
    ("read-only", None, False),
    ("destructive", "y", False),
    ("destructive", "edited", True),
])
def test_edit_does_not_inherit_approval(cls, reply, runs):
    reviews = [(SIMPLE, "edit"), (EDIT, NEXT)]
    if reply is not None:
        reviews.append((EXPLICIT, reply))
    h = Harness([command(SOURCE), STOP], reviews)
    h.decisions.update({SOURCE: assessment("mutating"), NEXT: assessment(cls, "edited")})
    h.run("Agent loop stopped" if runs else DECLINED)
    assert h.trace == [
        ("turn", GOAL), ("model", 1), ("gate", SOURCE, "proposal"),
        ("review", SIMPLE), ("review", EDIT), ("gate", NEXT, "typed"),
        *([("review", EXPLICIT)] if reply is not None else []),
        *([("submit", NEXT, None), ("model", 2)] if runs else []), ("cleanup",),
    ]


@pytest.mark.parametrize("reason", [
    "no-session", "no-pid", "no-snapshot", "degraded", "no-cleanup", "wrong-binding",
    "no-authority", "no-backend", "no-prompts", "opt-out-without-cleanup", "bare-prefix",
])
def test_unadmitted_never_requests_model_or_cleanup(reason):
    line = "@@" if reason == "bare-prefix" else GOAL
    h = Harness([command(SOURCE)], turns=(line,))
    if reason == "no-session":
        h.repl._session = None
    elif reason == "no-pid":
        h.session.pid = None
    elif reason == "no-snapshot":
        h.session.snapshot = None
    elif reason == "degraded":
        h.session.degraded = True
    elif reason in ("no-cleanup", "opt-out-without-cleanup"):
        h.repl._session = Recorder()  # No pid, as in the older turn-pipeline fixture.
        h.repl._agent_cleanup = None
        h.repl._keep_credentials = reason == "opt-out-without-cleanup"
    elif reason == "wrong-binding":
        h.cleanup.session = Recorder()
    elif reason == "no-authority":
        h.repl._authority = None
    elif reason == "no-backend":
        h.repl._backend = None
    elif reason == "no-prompts":
        h.repl._prompts = None
    h.run(USAGE if line == "@@" else UNAVAILABLE)
    assert h.trace == [("turn", line)]
    assert h.cleaned == []


def test_authority_lost_during_model_request_cleans_original_session():
    def model_response():
        h.repl._authority = None
        return command(NEXT)

    h = Harness([command(SOURCE), model_response], [(STAGE, "y")])
    h.run(CLOSED)
    assert h.trace == [
        ("turn", GOAL), *accepted(SOURCE, 1), ("model", 2), ("cleanup",),
    ]
    assert h.cleaned == [h.session]


def test_trusted_opt_out():
    h = Harness([STOP])
    h.run("Agent loop stopped")
    h.trace.clear()
    h.backend.respond(STOP)
    h.turns = iter([GOAL])
    # The new trusted constructor inputs are checked after real run behavior on both legs.
    repl = Repl(
        h.read, h.out, backend=h.backend, prompts=h.repl._prompts,
        session=h.session, authority=h.authorize, agent_cleanup=h.cleanup,
        keep_credentials=True,
    )
    assert repl.run() == 0
    assert h.out.getvalue().count("Agent loop stopped") == 2
    assert h.trace == [("turn", GOAL), ("model", 2)]
    assert h.cleaned == [h.session]


@pytest.mark.parametrize(("reason", "message"), [
    (STOP, "Agent loop stopped at the model's suggestion."),
    (answer("refuse"), "The model will not propose"),
    (BackendError("failed"), "The model server could not be used"),
])
def test_cleanup_failure_preserves_outcome_and_ends_repl(reason, message):
    h = Harness(
        [command(SOURCE), reason, command(NEXT)], [(STAGE, "y")],
        turns=(GOAL, GOAL, "\\" + NEXT), cleanup_error=OSError("cleanup error"),
    )
    h.run(message, exit_status=1)
    out = h.out.getvalue()
    assert out.index(message) < out.index("Agent credential cleanup failed")
    assert h.trace == [
        ("turn", GOAL), *accepted(SOURCE, 1), ("model", 2), ("cleanup",),
    ]
    assert h.cleaned == [h.session]


def test_shipped_cli_never_starts_session_or_requests_completion(monkeypatch, tmp_path):
    release = tmp_path / "os-release"
    release.write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    stub = RecordingStub([command(SOURCE)])
    starts = []
    calls = []
    out = io.StringIO()

    def interactive(cls, *args, **kwargs):
        calls.append(kwargs)
        turns = iter(["@@", GOAL, ":context", ":exit"])
        return cls(lambda _prompt: next(turns), out, *args, **kwargs)

    def start(**kwargs):
        starts.append(kwargs)
        return AgentSession()

    monkeypatch.setattr(cli.teacher_client, "TeacherClient", lambda *args, **kwargs: stub)
    monkeypatch.setattr(Session, "start", start)
    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    assert cli.main([], targets_root=targets.TARGETS_ROOT, os_release_paths=[release]) == 0
    assert UNAVAILABLE in out.getvalue()
    assert USAGE in out.getvalue()
    assert "No model input yet" in out.getvalue()
    assert len(calls) == 1 and "session" not in calls[0] and "authority" not in calls[0]
    assert starts == []
    assert stub.inputs == []
