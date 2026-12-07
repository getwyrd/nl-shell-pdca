"""Recorder proof for issue #76. No shell, sudo, VM or model endpoint."""

import io
from dataclasses import replace
from types import SimpleNamespace

import pytest

from nl_shell import cli, confirm, prompts, targets
from nl_shell.backend import BackendError, RecordingStub
from nl_shell.repl import Repl
from nl_shell.session import CommandRefused, Session
from test_turn_pipeline import (
    BACKGROUND,
    EDIT,
    EXPLICIT,
    FOREGROUND,
    SIMPLE,
    SNAPSHOT,
    STAGE,
    TERMINAL,
    Recorder,
    answer,
    assessed,
    assessment,
    command,
    reviewed,
    submitted,
)

GOAL = "@@finish the fixture"
UNAVAILABLE = "Agent execution unavailable."
CLEANUP_FAILED = "Agent credential cleanup failed."
STOP = '{"kind":"stop"}'
FIRST = "echo first"
SECOND = "echo second"
STOPPED = "Agent loop stopped."
STATUS = '[{"label": "trusted", "text": "Last command exit status: 0"}]'
MODEL = ("model",)
CLEANUP = ("cleanup", SNAPSHOT)


class SessionRecorder(Recorder):
    pid = 123

    def run(self, source, *, terminal=None):
        outcome = self.outcomes.get(source)
        if isinstance(outcome, BaseException) and not isinstance(outcome, Exception):
            self.trace.append(submitted(source, terminal))
            self.submissions.append(source)
            raise outcome
        return super().run(source, terminal=terminal)


class BackendRecorder(RecordingStub):
    def __init__(self, trace, responses):
        super().__init__(responses)
        self.trace = trace

    def complete(self, messages, *, schema=None):
        self.trace.append(MODEL)
        response = super().complete(messages, schema=schema)
        if isinstance(response, BaseException):
            raise response
        return response


class Fixture:
    def __init__(self, responses=(), decisions=None, *, run_outcomes=None, fail_cleanup=()):
        self.recorder = SessionRecorder()
        self.trace = self.recorder.trace
        self.backend = BackendRecorder(self.trace, responses)
        self.recorder.outcomes = {} if run_outcomes is None else run_outcomes
        self.decisions = {} if decisions is None else decisions
        self.fail_cleanup = fail_cleanup
        self.cleanup_count = 0
        self.cleanup = SimpleNamespace(session=self.recorder, invalidate=self.invalidate)
        self.mismatches = []
        self.out = io.StringIO()

    def invalidate(self):
        # Record against the bound session, not a mutable REPL session pointer.
        self.trace.append(("cleanup", self.cleanup.session.snapshot))
        self.cleanup_count += 1
        if self.cleanup_count in self.fail_cleanup:
            raise OSError("protected housekeeping failed")

    def decide(self, source, *, origin, session, snapshot):
        self.trace.append(assessed(source, origin, snapshot))
        if session is not self.recorder or snapshot is not self.recorder.snapshot:
            self.mismatches.append(("authority binding", session, snapshot))
            return None
        return self.decisions[source]

    def read(self, turns):
        turns = iter(turns)
        pending = iter(())

        def read(prompt):
            nonlocal pending
            if prompt == "nl> ":
                turn = next(turns, None)
                if turn is None:
                    raise EOFError
                source, *replies = (turn,) if isinstance(turn, str) else turn
                pending = iter(replies)
                return source
            expected, reply = next(pending, (None, None))
            self.trace.append(reviewed(prompt, reply))
            if prompt != expected:
                # The production loop catches exceptions. Assert the mismatch outside it.
                self.mismatches.append((prompt, expected))
                return "n"
            if callable(reply):
                return reply()
            if isinstance(reply, BaseException):
                raise reply
            return reply

        return read

    def prepare(self, monkeypatch, *turns, keep=False, constructor=False):
        kwargs = dict(
            backend=self.backend,
            prompts=prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ()),
            session=self.recorder,
            authority=self.decide,
        )
        if constructor:
            kwargs.update(agent_cleanup=self.cleanup, keep_credentials=keep)
        repl = Repl(self.read(turns), self.out, **kwargs)
        if not constructor:
            # Exercise the existing entry point with or without the production patch.
            monkeypatch.setattr(repl, "_agent_cleanup", self.cleanup, raising=False)
            monkeypatch.setattr(repl, "_keep_credentials", keep, raising=False)
        return repl

    def verify(self, repl, status=0):
        assert repl.run() == status
        assert self.mismatches == []
        return self.out.getvalue()


def test_five_fresh_staged_steps_observe_only_this_loops_last_status(monkeypatch):
    commands = [f"echo step-{index}" for index in range(6)]
    ordinary = "echo ordinary"
    f = Fixture(
        [*(command(source) for source in commands), STOP],
        dict.fromkeys([ordinary, *commands], assessment("read-only")),
        run_outcomes={ordinary: (True, 37), **dict.fromkeys(commands, (True, 0))},
    )
    repl = f.prepare(
        monkeypatch, "\\" + ordinary, (GOAL, *((STAGE, "y"),) * 5), (GOAL, (STAGE, "y"))
    )
    out = f.verify(repl)
    assert f.recorder.submissions == [ordinary, *commands]
    assert out.count("Agent step limit reached.") == 1
    assert STOPPED in out
    assert f.trace == [
        assessed(ordinary), submitted(ordinary),
        *(
            event
            for source in commands[:5]
            for event in (MODEL, assessed(source, "proposal"), reviewed(STAGE, "y"), submitted(source))
        ),
        CLEANUP, MODEL, assessed(commands[5], "proposal"), reviewed(STAGE, "y"),
        submitted(commands[5]), MODEL, CLEANUP,
    ]
    blocks = [messages[-1].content for messages in f.backend.inputs]
    request = GOAL[2:]
    assert blocks == [
        f"State=\nRequest={request}",
        *[f"State={STATUS}\nRequest={request}"] * 4,
        f"State=\nRequest={request}",
        f"State={STATUS}\nRequest={request}",
    ]
    assert all(FOREGROUND.decode() not in block and BACKGROUND.decode() not in block for block in blocks)
    assert {schema.name for schema in f.backend.schemas} == {"agent_step_v1"}
    schema = f.backend.schemas[0].schema
    assert set(schema) == {"type", "additionalProperties", "required", "properties"}
    assert schema["properties"]["kind"]["enum"] == ["command", "clarify", "refuse", "stop"]


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (STOP, STOPPED),
        ('{"kind":"stop","command":"echo not-approved","risk":"read-only"}', "No usable proposal"),
        ('{"kind":"stop","risk":"read-only"}', "No usable proposal"),
        ('{"kind":"stop","reason":"missing-information"}', "No usable proposal"),
        ('{"kind":"stop","kind":"stop"}', "No usable proposal"),
        ('[["kind","stop"]]', "No usable proposal"),
        ("not JSON", "No usable proposal"),
        (answer("clarify"), "The model needs more"),
        (answer("refuse"), "The model will not propose"),
        (BackendError("fixture"), "The model server could not be used"),
        (EOFError(), "Agent loop did not complete."),
        (KeyboardInterrupt(), "Agent loop did not complete."),
    ],
)
def test_non_candidate_ends_loop_without_assessing_or_submitting(monkeypatch, response, message):
    f = Fixture([response, command(SECOND)])
    assert message in f.verify(f.prepare(monkeypatch, GOAL))
    assert f.trace == [MODEL, CLEANUP]


@pytest.mark.parametrize(
    ("verdict", "reply", "outcome", "message", "submit"),
    [
        ("read-only", "n", None, "approval not recorded", False),
        ("read-only", EOFError(), None, "approval not recorded", False),
        ("read-only", KeyboardInterrupt(), None, "approval not recorded", False),
        ("mutating", "n", None, "approval not recorded", False),
        ("mutating", EOFError(), None, "approval not recorded", False),
        ("mutating", KeyboardInterrupt(), None, "approval not recorded", False),
        ("read-only", "y", (False, 0), "No command ran.", True),
        ("read-only", "y", (True, 7), "status 7", True),
        ("read-only", "y", CommandRefused("refused"), "submission did not complete", True),
        ("mutating", "y", KeyboardInterrupt(), "submission did not complete", True),
        ("mutating", "y", RuntimeError("session failed"), "Agent loop did not complete.", True),
    ],
)
def test_failed_step_prevents_further_steps_and_cleans_original_session(
    monkeypatch, verdict, reply, outcome, message, submit
):
    prompt = STAGE if verdict == "read-only" else SIMPLE
    f = Fixture(
        [command(FIRST), command(SECOND)], {FIRST: assessment(verdict)},
        run_outcomes={FIRST: outcome},
    )
    out = f.verify(f.prepare(monkeypatch, (GOAL, (prompt, reply))))
    assert message in out
    expected = [MODEL, assessed(FIRST, "proposal"), reviewed(prompt, reply)]
    if submit:
        expected.append(submitted(FIRST))
    assert f.trace == [*expected, CLEANUP]


def test_gate_rejection_does_not_review_or_submit(monkeypatch):
    f = Fixture([command(FIRST), command(SECOND)], {FIRST: assessment("mutating", rejected=True)})
    assert "Command rejected." in f.verify(f.prepare(monkeypatch, GOAL))
    assert f.trace == [MODEL, assessed(FIRST, "proposal"), CLEANUP]


@pytest.mark.parametrize("change", ["snapshot", "session", "authority", "pid", "degraded"])
def test_approval_is_discarded_when_authority_is_no_longer_current(monkeypatch, change):
    f = Fixture([command(FIRST), command(SECOND)], {FIRST: assessment("read-only")})
    next_snapshot = replace(SNAPSHOT, seq=1)

    def approve():
        if change == "snapshot":
            f.recorder.snapshot = next_snapshot
        elif change == "session":
            repl._session = SessionRecorder()
        elif change == "authority":
            repl._authority = None
        elif change == "pid":
            f.recorder.pid = None
        else:
            f.recorder.degraded = True
        return "y"

    repl = f.prepare(monkeypatch, (GOAL, (STAGE, approve)))
    assert "execution authority unavailable" in f.verify(repl)
    assert f.trace == [
        MODEL, assessed(FIRST, "proposal"), reviewed(STAGE, approve),
        ("cleanup", next_snapshot) if change == "snapshot" else CLEANUP,
    ]


@pytest.mark.parametrize("edited_class", ["read-only", "destructive"])
def test_edit_requires_new_exact_source_decision_and_its_own_approval(monkeypatch, edited_class):
    f = Fixture(
        [command(FIRST), STOP],
        {FIRST: assessment("mutating"), SECOND: assessment(edited_class, "second")},
        run_outcomes={SECOND: (True, 0)},
    )
    out = f.verify(f.prepare(monkeypatch, (GOAL, (SIMPLE, "edit"), (EDIT, SECOND), (EXPLICIT, "second"))))
    expected = [
        MODEL, assessed(FIRST, "proposal"), reviewed(SIMPLE, "edit"), reviewed(EDIT, SECOND),
        assessed(SECOND),
    ]
    if edited_class == "destructive":
        assert STOPPED in out
        expected.extend([reviewed(EXPLICIT, "second"), submitted(SECOND), MODEL])
    else:
        assert "approval not recorded" in out
    assert f.trace == [*expected, CLEANUP]


@pytest.mark.parametrize("keep", [False, True])
def test_privileged_then_mutating_clears_or_warns_before_later_approval(monkeypatch, keep):
    f = Fixture(
        [command(FIRST), command(SECOND), STOP],
        {FIRST: assessment("privileged", "first", terminal=TERMINAL), SECOND: assessment("mutating")},
        run_outcomes={FIRST: (True, 0), SECOND: (True, 0)},
    )

    def approve_second():
        f.trace.append(("warned before approval", confirm.SUDO_WARNING in f.out.getvalue()))
        return "y"

    turn = (GOAL, (EXPLICIT, "first"), (SIMPLE, approve_second))
    assert STOPPED in f.verify(f.prepare(monkeypatch, turn, keep=keep))
    expected = [
        MODEL, assessed(FIRST, "proposal"), reviewed(EXPLICIT, "first"), submitted(FIRST, TERMINAL),
        *([] if keep else [CLEANUP]),
        MODEL, assessed(SECOND, "proposal"), reviewed(SIMPLE, approve_second),
        ("warned before approval", keep), submitted(SECOND), MODEL,
        *([] if keep else [CLEANUP]),
    ]
    assert f.trace == expected

    # Check the composition interface after the existing entry point proved the behavior.
    direct = Fixture([STOP])
    assert STOPPED in direct.verify(direct.prepare(monkeypatch, GOAL, keep=keep, constructor=True))
    assert direct.trace == [MODEL, *([] if keep else [CLEANUP])]


@pytest.mark.parametrize("witnessed", [False, True])
def test_privileged_step_that_cannot_advance_still_cleans_after_witnessed_run(monkeypatch, witnessed):
    f = Fixture(
        [command(FIRST), command(SECOND)],
        {FIRST: assessment("privileged", "first", terminal=TERMINAL)},
        run_outcomes={FIRST: (witnessed, 7)},
    )
    assert ("status 7" if witnessed else "No command ran.") in f.verify(
        f.prepare(monkeypatch, (GOAL, (EXPLICIT, "first")))
    )
    assert f.trace == [
        MODEL, assessed(FIRST, "proposal"), reviewed(EXPLICIT, "first"),
        submitted(FIRST, TERMINAL), *([CLEANUP] if witnessed else []), CLEANUP,
    ]


@pytest.mark.parametrize("failure", ["step", "exit"])
def test_cleanup_failure_keeps_final_reply_and_prevents_further_submissions(monkeypatch, failure):
    step = failure == "step"
    f = Fixture(
        [command(FIRST), STOP] if step else [STOP],
        {FIRST: assessment("privileged", "first", terminal=TERMINAL)},
        run_outcomes={FIRST: (True, 0)}, fail_cleanup=(1,),
    )
    first_turn = (GOAL, (EXPLICIT, "first")) if step else GOAL
    repl = f.prepare(monkeypatch, first_turn, "\\" + FIRST, GOAL)
    out = f.verify(repl, status=1)
    final_reply = "Command exited with status 0." if step else STOPPED
    assert out.endswith(f"{final_reply}\n{CLEANUP_FAILED}\n")
    expected = [MODEL]
    if step:
        expected += [assessed(FIRST, "proposal"), reviewed(EXPLICIT, "first"), submitted(FIRST, TERMINAL), CLEANUP]
    assert f.trace == [*expected, CLEANUP]


@pytest.mark.parametrize("missing", ["cleanup", "binding", "pid", "snapshot", "authority", "backend", "degraded"])
def test_incomplete_preflight_does_not_start_even_with_opt_out(monkeypatch, missing):
    f = Fixture([command(FIRST)])
    repl = f.prepare(monkeypatch, "@@", GOAL, keep=True)
    if missing == "cleanup":
        repl._agent_cleanup = None
        repl._session = Recorder()  # No pid, as in the older turn-pipeline fixture.
    elif missing == "binding":
        f.cleanup.session = SessionRecorder()
    elif missing == "pid":
        f.recorder.pid = None
    elif missing == "snapshot":
        f.recorder.snapshot = None
    elif missing == "authority":
        repl._authority = None
    elif missing == "backend":
        repl._backend = None
    else:
        f.recorder.degraded = True
    assert f.verify(repl).splitlines() == [
        "Usage: @@<goal> hands a goal to the agent loop.", UNAVAILABLE,
    ]
    assert f.trace == []


def test_shipped_cli_agent_goal_neither_starts_a_session_nor_calls_backend(monkeypatch, tmp_path):
    release = tmp_path / "os-release"
    release.write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    f = Fixture([command(FIRST)])
    starts = []

    def start(**kwargs):
        starts.append(kwargs)
        return f.recorder

    def interactive(cls, status_lines=(), **kwargs):
        return cls(f.read([GOAL]), f.out, status_lines, **kwargs)

    monkeypatch.setattr(Session, "start", start)
    monkeypatch.setattr(cli.teacher_client, "TeacherClient", lambda *args, **kwargs: f.backend)
    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))
    assert cli.main([], targets_root=targets.TARGETS_ROOT, os_release_paths=[release]) == 0
    assert f.out.getvalue() == UNAVAILABLE + "\n"
    assert starts == f.trace == f.backend.inputs == []
