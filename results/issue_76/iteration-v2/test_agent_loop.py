"""Issue #76. Exercise real turn orchestration without executing shell text."""

import io
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from nl_shell import cli, confirm, gate, prompts, proposal, targets
from nl_shell.backend import BackendError, RecordingStub
from nl_shell.repl import Repl
from nl_shell.session import CommandRefused, CommandResult, Session, SessionError, Snapshot

UNAVAILABLE = "Agent execution unavailable."
USAGE = "Usage: @@<goal> proposes up to five steps, each requiring approval."
CLOSED = "Command not submitted: execution authority unavailable."
DECLINED = "Command not submitted: approval not recorded."
INVALID = "No usable proposal came back from the model."
STOP = '{"kind":"stop"}'
STAGE = "Run this proposal with y [No]: "
SIMPLE = "Approve with y [No]: "
EXPLICIT = "Approve [No]: "
EDIT = "Edit command: "
SOURCE = "printf '%s' 'exact  text'"
SNAPSHOT = Snapshot(0, (), "", "", "", "", "/usr/bin", 0, "hook", "")
TERMINAL = object()
PROMPTS = prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ())


def command(source=SOURCE, risk="read-only"):
    return json.dumps({"kind": "command", "command": source, "risk": risk})


class ProtectedSession:
    pid = 123
    degraded = False
    background_waiting = True

    def __init__(self, trace):
        self.trace = trace
        self.snapshot = replace(SNAPSHOT)
        self.outcome = (True, 0)
        self.after_run = lambda: None

    def run(self, source, *, terminal=None):
        before = self.snapshot
        self.trace.append(("submit", self, source, terminal))
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        ran, status = self.outcome
        self.snapshot = replace(before)
        result = CommandResult(
            1, ran, status, (status,), b"untrusted-output-canary", False,
            self.snapshot, False, before,
        )
        self.after_run()
        return result


class Cleanup:
    def __init__(self, session):
        self.session = session
        self.failure = None

    def invalidate(self):
        self.session.trace.append(("cleanup", self.session))
        if self.failure is not None:
            raise self.failure


class Backend(RecordingStub):
    failure = None
    after_request = None

    def __init__(self, trace, responses):
        super().__init__(responses)
        self.trace = trace

    def complete(self, messages, *, schema=None):
        result = super().complete(messages, schema=schema)
        self.trace.append(("model", len(self.inputs)))
        if self.after_request is not None:
            self.after_request()
        if self.failure is not None:
            raise self.failure
        return result


class Harness:
    def __init__(self, responses, turns, *, keep=False):
        self.trace = []
        self.session = ProtectedSession(self.trace)
        self.cleanup = Cleanup(self.session)
        self.backend = Backend(self.trace, responses)
        self.decisions = {}
        self.turns = iter(turns)
        self.turns_read = []
        self.pending = iter(())
        self.out = io.StringIO()
        self.repl = Repl(
            self.read, self.out, backend=self.backend, prompts=PROMPTS,
            session=self.session, authority=self.authority,
        )
        # Like the turn-pipeline recorder, inject the composition seams without
        # requiring new API on the reverted tree. Its actual turn must go red.
        self.repl._agent_cleanup = self.cleanup
        self.repl._keep_credentials = keep

    def read(self, prompt):
        if prompt == "nl> ":
            line, *reviews = next(self.turns, (None,))
            self.turns_read.append(line)
            self.pending = iter(reviews)
            if line is None:
                raise EOFError
            return line
        # The REPL is allowed to catch failures from input. Record the actual
        # prompt even when it is wrong, and check the trace outside the REPL.
        expected, reply = next(self.pending, (None, None))
        if prompt != expected:
            self.trace.append(("unexpected review", prompt, expected))
            raise EOFError
        self.trace.append(("review", prompt, reply))
        if isinstance(reply, BaseException):
            raise reply
        return reply() if callable(reply) else reply

    def authority(self, source, *, origin, session, snapshot):
        self.trace.append(("gate", session, snapshot, origin, source))
        return self.decisions[source]

    def allow(self, source=SOURCE, cls="read-only", *, terminal=None, rejected=False):
        operand = "literal" if cls in ("privileged", "destructive") else confirm.Operand.UNKNOWN
        verdict = gate.Result(cls, (), rejected)
        self.decisions[source] = SimpleNamespace(
            assessment=confirm.Assessment(verdict, operand), terminal=terminal
        )

    def run(self, status=0):
        assert self.repl.run() == status
        return self.out.getvalue()

    def gated(self, snapshot, source=SOURCE, origin="proposal"):
        return ("gate", self.session, snapshot, origin, source)

    def submitted(self, source=SOURCE, terminal=None):
        return ("submit", self.session, source, terminal)

    @property
    def cleaned(self):
        return ("cleanup", self.session)


def test_five_fresh_staged_steps_then_new_goal_has_no_previous_status():
    ordinary = "printf ordinary"
    steps = [
        ("printf one", "read-only", STAGE, "y", None),
        ("printf two", "mutating", SIMPLE, "y", None),
        ("printf three", "session-altering", SIMPLE, "y", None),
        ("printf four", "destructive", EXPLICIT, "literal", None),
        ("printf five", "privileged", EXPLICIT, "literal", TERMINAL),
    ]
    turns = [
        ("@" + ordinary, (STAGE, "y")),
        ("@@one goal", *((prompt, reply) for _, _, prompt, reply, _ in steps)),
        ("@@new goal", (STAGE, "y")),
    ]
    h = Harness(
        [command(ordinary), *(command(source) for source, *_ in steps), command(), STOP],
        turns,
    )
    h.allow(ordinary)
    h.allow()
    for source, cls, _, _, terminal in steps:
        h.allow(source, cls, terminal=terminal)

    snapshots = [h.session.snapshot]
    h.session.after_run = lambda: snapshots.append(h.session.snapshot)
    assert h.run().splitlines()[-1] == "Agent loop stopped."
    assert "Agent loop reached the 5-step limit." in h.out.getvalue()
    assert len({id(snapshot) for snapshot in snapshots}) == 8

    expected = [("model", 1), h.gated(snapshots[0], ordinary), ("review", STAGE, "y"),
                h.submitted(ordinary)]
    for index, (source, _, prompt, reply, terminal) in enumerate(steps, 1):
        expected.extend((
            ("model", index + 1), h.gated(snapshots[index], source),
            ("review", prompt, reply), h.submitted(source, terminal),
        ))
    expected.extend((
        h.cleaned, ("model", 7), h.gated(snapshots[6]), ("review", STAGE, "y"),
        h.submitted(), ("model", 8), h.cleaned,
    ))
    assert h.trace == expected
    # Snapshots can compare equal by value. Pin the fresh identities as well.
    assert [id(event[2]) for event in h.trace if event[0] == "gate"] == [
        id(snapshot) for snapshot in snapshots[:-1]
    ]

    status = json.dumps([{"label": "trusted", "text": "Last command exit status: 0"}])
    assert [messages[-1].content for messages in h.backend.inputs] == [
        "State=\nRequest=" + ordinary, "State=\nRequest=one goal",
        *([f"State={status}\nRequest=one goal"] * 4),
        "State=\nRequest=new goal", f"State={status}\nRequest=new goal",
    ]
    assert "untrusted-output-canary" not in repr(h.backend.inputs)
    assert h.backend.schemas[0] is None
    schemas = h.backend.schemas[1:]
    assert all(schema is not None and schema.name == "agent_loop_v1" for schema in schemas)
    assert all(schema.schema == {
        **proposal.SCHEMA,
        "properties": {
            **proposal.SCHEMA["properties"],
            "kind": {"enum": ["command", "clarify", "refuse", "stop"]},
        },
    } for schema in schemas)
    assert "stop" not in proposal.SCHEMA["properties"]["kind"]["enum"]
    assert STOP in h.backend.inputs[1][0].content
    assert h.backend.inputs[0][0].content == "fixture"


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (STOP, "Agent loop stopped."),
        ('{ "k\\u0069nd" : "stop" }', "Agent loop stopped."),
        ('{"kind":"stop","command":"printf bad","risk":"read-only"}', INVALID),
        ('{"kind":"stop","command":null}', INVALID),
        ('{"kind":"stop","risk":"read-only"}', INVALID),
        ('{"kind":"stop","reason":"missing-information"}', INVALID),
        ('{"kind":"stop","kind":"stop"}', INVALID),
        ('{"kind":"command","kind":"stop"}', INVALID),
        ('[["kind", "stop"]]', INVALID),
        ('"stop"', INVALID),
        ('{"kind":"stop"} trailing', INVALID),
        ('{"kind":"command","command":"printf bad"}', INVALID),
        ('{"kind":"clarify","reason":"missing-information"}',
         "The model needs more from you before it can propose a command: some information is missing."),
        ('{"kind":"refuse","reason":"unsafe-request"}',
         "The model will not propose a command for this: the request looks unsafe."),
    ],
)
def test_non_candidate_ends_without_gate_or_review(response, message):
    h = Harness([response, command()], [("@@goal", (STAGE, "y"))])
    h.allow()
    assert h.run().splitlines() == [message]
    assert h.trace == [("model", 1), h.cleaned]


@pytest.mark.parametrize(
    ("fault", "expected"),
    [
        ("decline", DECLINED), ("default_no", DECLINED), ("wrong_yes", DECLINED),
        ("reject", "Command rejected."), ("missing_decision", CLOSED),
        ("degraded_during_model", CLOSED), ("stale_during_model", CLOSED),
        ("changed_snapshot", CLOSED), ("lost_authority", CLOSED), ("changed_session", CLOSED),
        ("stale_after_run", CLOSED), ("no_run", "No command ran."),
        ("nonzero", "Command exited with status 37."),
        ("refused", "Command submission did not complete."),
        ("session_error", "Command submission did not complete."),
        ("unexpected_error", "Agent loop did not complete."),
        ("run_interrupt", "Command submission did not complete."),
        ("approval_interrupt", DECLINED), ("approval_eof", DECLINED),
        ("backend_error", "The model server could not be used: offline."),
    ],
)
def test_fault_stops_next_step_and_cleans_original_session(fault, expected):
    def approve():
        if fault == "changed_snapshot":
            h.session.snapshot = replace(h.session.snapshot)
        elif fault == "lost_authority":
            h.repl._authority = None
        elif fault == "changed_session":
            h.repl._session = ProtectedSession(h.trace)
            h.repl._agent_cleanup = Cleanup(h.repl._session)
        return "y"

    reply = {
        "decline": "n", "default_no": "", "wrong_yes": "yes",
        "approval_interrupt": KeyboardInterrupt(), "approval_eof": EOFError(),
    }.get(fault, approve)
    h = Harness([command(), command()], [("@@goal", (STAGE, reply))])
    snapshot = h.session.snapshot
    h.allow(rejected=fault == "reject")
    if fault == "missing_decision":
        h.decisions[SOURCE] = None
    if fault == "degraded_during_model":
        h.backend.after_request = lambda: setattr(h.session, "degraded", True)
    elif fault == "stale_during_model":
        h.backend.after_request = lambda: setattr(h.session, "snapshot", replace(snapshot))
    elif fault == "stale_after_run":
        h.session.after_run = lambda: setattr(h.session, "snapshot", replace(snapshot))
    elif fault == "backend_error":
        h.backend.failure = BackendError("offline")
    outcomes = {
        "no_run": (False, 0), "nonzero": (True, 37),
        "refused": CommandRefused("no"), "session_error": SessionError("no"),
        "unexpected_error": RuntimeError("no"), "run_interrupt": KeyboardInterrupt(),
    }
    h.session.outcome = outcomes.get(fault, (True, 0))

    assert h.run().splitlines()[-1] == expected
    trace = [("model", 1)]
    if fault not in {"degraded_during_model", "stale_during_model", "backend_error"}:
        trace.append(h.gated(snapshot))
        if fault not in {"reject", "missing_decision"}:
            trace.append(("review", STAGE, reply))
            if fault in outcomes or fault == "stale_after_run":
                trace.append(h.submitted())
    assert h.trace == [*trace, h.cleaned]
    assert len(h.backend.inputs) == 1


@pytest.mark.parametrize("edited_class", ["read-only", "privileged"])
def test_edit_discards_consent_and_uses_exact_edited_source(edited_class):
    edited = "printf '%s' 'a  different  command'"
    edited_terminal = TERMINAL if edited_class == "privileged" else None
    h = Harness(
        [command(risk="mutating"), STOP],
        [("@@goal", (SIMPLE, "edit"), (EDIT, edited), (EXPLICIT, "literal"))],
    )
    h.allow(cls="mutating")
    h.allow(edited, edited_class, terminal=edited_terminal)
    snapshot = h.session.snapshot

    out = h.run()
    assert "Confirmation: " + edited_class in out
    trace = [
        ("model", 1), h.gated(snapshot), ("review", SIMPLE, "edit"),
        ("review", EDIT, edited), h.gated(snapshot, edited, "typed"),
    ]
    if edited_class == "privileged":
        trace.extend((("review", EXPLICIT, "literal"), h.submitted(edited, TERMINAL), ("model", 2)))
        assert out.splitlines()[-1] == "Agent loop stopped."
    else:
        assert out.splitlines()[-1] == DECLINED
    assert h.trace == [*trace, h.cleaned]


def test_previous_approval_does_not_cover_next_candidate():
    second = "printf second"
    h = Harness(
        [command(), command(second, "mutating"), command()],
        [("@@goal", (STAGE, "y"), (SIMPLE, ""))],
    )
    h.allow()
    h.allow(second)  # The model's higher risk label must raise the review level.
    initial = h.session.snapshot
    assert h.run().splitlines()[-1] == DECLINED
    assert h.trace == [
        ("model", 1), h.gated(initial), ("review", STAGE, "y"), h.submitted(),
        ("model", 2), h.gated(h.session.snapshot, second), ("review", SIMPLE, ""), h.cleaned,
    ]
    assert h.trace[5][2] is h.session.snapshot and h.trace[5][2] is not initial


@pytest.mark.parametrize("keep", [False, True])
@pytest.mark.parametrize(
    "missing", ["session", "snapshot", "pid", "healthy", "authority", "backend", "prompts",
                "cleanup", "cleanup_binding"],
)
def test_failed_preflight_avoids_completion_and_cleanup_even_with_opt_out(keep, missing):
    h = Harness([command()], [("@@goal", (STAGE, "y"))], keep=keep)
    target, name, value = {
        "session": (h.repl, "_session", None),
        "snapshot": (h.session, "snapshot", None),
        "pid": (h.session, "pid", None),
        "healthy": (h.session, "degraded", True),
        "authority": (h.repl, "_authority", None),
        "backend": (h.repl, "_backend", None),
        "prompts": (h.repl, "_prompts", None),
        "cleanup": (h.repl, "_agent_cleanup", None),
        "cleanup_binding": (h.cleanup, "session", ProtectedSession(h.trace)),
    }[missing]
    setattr(target, name, value)
    assert h.run().splitlines() == [UNAVAILABLE]
    assert h.backend.inputs == []
    assert h.trace == []


def test_trusted_opt_out_skips_cleanup_after_admission():
    h = Harness([command(), STOP], [("@@goal", (STAGE, "y"))], keep=True)
    h.allow()
    snapshot = h.session.snapshot
    assert h.run().splitlines()[-1] == "Agent loop stopped."
    assert h.trace == [
        ("model", 1), h.gated(snapshot), ("review", STAGE, "y"), h.submitted(), ("model", 2),
    ]


@pytest.mark.parametrize("keep", [None, True])
def test_constructor_wires_cleanup_and_trusted_override(keep):
    h = Harness([STOP], [("@@goal",)])
    assert h.run().splitlines() == ["Agent loop stopped."]
    assert h.trace == [("model", 1), h.cleaned]
    h.backend.respond(STOP)
    h.turns = iter((("@@new goal",),))
    out = io.StringIO()
    options = {} if keep is None else {"keep_credentials": keep}
    repl = Repl(
        h.read, out, backend=h.backend, prompts=PROMPTS, session=h.session,
        authority=h.authority, agent_cleanup=h.cleanup, **options,
    )
    assert repl.run() == 0
    assert out.getvalue().splitlines() == ["Agent loop stopped."]
    assert h.trace[2:] == ([("model", 2)] if keep else [("model", 2), h.cleaned])


@pytest.mark.parametrize("exit_kind", ["stop", "decline", "model-error", "cap"])
def test_cleanup_failure_keeps_final_result_and_ends_session(exit_kind):
    reply = "n" if exit_kind == "decline" else "y"
    responses = [STOP] if exit_kind == "stop" else [command()] * 6
    h = Harness(responses, [("@@goal", *((STAGE, reply),) * 5), ("\\printf after",)])
    h.allow()
    h.allow("printf after")
    h.cleanup.failure = OSError("no cleanup")
    if exit_kind == "model-error":
        h.backend.failure = RuntimeError("no model")
    message = {
        "stop": "Agent loop stopped.", "decline": DECLINED,
        "model-error": "Agent loop did not complete.", "cap": "Agent loop reached the 5-step limit.",
    }[exit_kind]

    assert h.run(status=1).splitlines()[-2:] == [
        message, "Agent credential cleanup failed. Ending this session.",
    ]
    assert h.turns_read == ["@@goal"]
    expected = {
        "stop": ["model"], "decline": ["model", "gate", "review"],
        "model-error": ["model"], "cap": ["model", "gate", "review", "submit"] * 5,
    }[exit_kind]
    assert [event[0] for event in h.trace] == [*expected, "cleanup"]
    assert h.trace[-1] == h.cleaned


def test_shipped_cli_reports_unavailable_without_starting_or_completing(monkeypatch, tmp_path):
    release = tmp_path / "os-release"
    release.write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    trace = []
    stub = RecordingStub([command()])
    out = io.StringIO()

    def start(**_kwargs):
        trace.append("start")
        return SimpleNamespace(close=lambda: trace.append("close"))

    def interactive(cls, status_lines=(), **kwargs):
        lines = iter(("@@goal", "@@", ":quit"))
        return cls(lambda _prompt: next(lines), out, status_lines, **kwargs)

    monkeypatch.setattr(Session, "start", start)
    monkeypatch.setattr(cli.teacher_client, "TeacherClient", lambda *args, **kwargs: stub)
    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    assert cli.main([], targets_root=targets.TARGETS_ROOT, os_release_paths=[release]) == 0
    assert out.getvalue().splitlines() == [UNAVAILABLE, USAGE]
    assert trace == []
    assert stub.inputs == []
