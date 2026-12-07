"""Issue #76. Exercise real loop, dispatch and review with no shell or model server."""

import io
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from nl_shell import cli, confirm, gate, prompts, targets
from nl_shell.backend import BackendError, RecordingStub
from nl_shell.repl import Repl
from nl_shell.session import CommandRefused, CommandResult, Session, SessionError, Snapshot

STAGE = "Run this proposal with y [No]: "
SIMPLE = "Approve with y [No]: "
EXPLICIT = "Approve [No]: "
EDIT = "Edit command: "
UNAVAILABLE = "Agent execution unavailable."
STOP = '{"kind":"stop"}'
SOURCE = "echo step"
GOAL = "@@finish the goal"
SNAPSHOT = Snapshot(0, (), "", "", "", "", "/usr/bin", 0, "hook", "")
LOADED = prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ())


def command(source=SOURCE, risk="read-only"):
    return json.dumps({"kind": "command", "command": source, "risk": risk})


class Recorder:
    """Replace only the integration seams. All decisions about ordering are in Repl."""

    pid = 123
    degraded = False
    background_waiting = False

    def __init__(self):
        self.snapshot = replace(SNAPSHOT)
        self.trace = []
        self.outcome = (True, 0)
        self.decisions = {}
        self.cleanup_error = None

    def run(self, source, *, terminal=None):
        self.trace.append(("submit", source, terminal))
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        ran, status = self.outcome
        before = self.snapshot
        self.snapshot = replace(before)
        return CommandResult(
            1, ran, status, (status,), b"untrusted PTY bytes", False, self.snapshot,
            False, before,
        )

    def assess(self, source, *, origin, session, snapshot):
        assert session is self and snapshot is self.snapshot
        self.trace.append(("gate", source, origin, id(snapshot), "current snapshot"))
        decision = self.decisions.get(source, self.authorization())
        return decision() if callable(decision) else decision

    @staticmethod
    def authorization(kind="read-only", *, reject=False, terminal=None, operand="operand"):
        return SimpleNamespace(
            assessment=confirm.Assessment(gate.Result(kind, (), reject), operand),
            terminal=terminal,
        )

    def invalidate(self):
        self.trace.append(("cleanup", self))
        if self.cleanup_error is not None:
            raise self.cleanup_error

    def scripted(self, *turns):
        lines = iter(turns)
        pending = iter(())

        def read(prompt):
            nonlocal pending
            if prompt == "nl> ":
                line, *replies = next(lines, (EOFError(),))
                pending = iter(replies)
                if isinstance(line, BaseException):
                    raise line
                return line
            reply = next(pending, None)
            assert reply is not None, f"Unexpected review prompt {prompt!r}"
            expected, value = reply
            self.trace.append(("review", prompt))
            assert prompt == expected
            if isinstance(value, BaseException):
                raise value
            return value() if callable(value) else value

        return read


def configure(monkeypatch, rec, replies, *turns, keep=False):
    stub = RecordingStub(replies)
    complete = stub.complete

    def record(*args, **kwargs):
        rec.trace.append(("model",))
        return complete(*args, **kwargs)

    monkeypatch.setattr(stub, "complete", record)
    out = io.StringIO()
    repl = Repl(
        rec.scripted(*turns), out, backend=stub, prompts=LOADED, session=rec, authority=rec.assess,
    )
    # Keep the existing constructor usable for C4's production-reverted leg.
    monkeypatch.setattr(
        repl, "_agent_cleanup",
        SimpleNamespace(session=rec, invalidate=rec.invalidate), raising=False,
    )
    monkeypatch.setattr(repl, "_keep_credentials", keep, raising=False)
    return repl, stub, out


def events(rec):
    return [entry[0] for entry in rec.trace]


def test_five_fresh_approvals_status_only_and_new_goal_resets(monkeypatch):
    rec = Recorder()
    ordinary = "echo ordinary"
    # Retain old and new snapshots so their identities cannot be reused.
    snapshots = []
    actual_run = rec.run

    def run(source, *, terminal=None):
        rec.outcome = (True, 37 if source == ordinary else 0)
        snapshots.append(rec.snapshot)
        return actual_run(source, terminal=terminal)

    monkeypatch.setattr(rec, "run", run)
    # Identical candidate text still needs a fresh review and authority on every step.
    approvals = ((STAGE, "y"),) * 5
    repl, stub, out = configure(
        monkeypatch, rec, [command()] * 10 + [STOP],
        ("\\" + ordinary,), (GOAL, *approvals), (GOAL, *approvals), (GOAL,),
    )

    assert repl.run() == 0
    assert out.getvalue().count("Agent loop stopped at the 5-step limit.") == 2
    assert events(rec) == ["gate", "submit"] + (
        ["model", "gate", "review", "submit"] * 5 + ["cleanup"]
    ) * 2 + ["model", "cleanup"]
    assert [entry[1] for entry in rec.trace if entry[0] == "submit"] == [ordinary] + [SOURCE] * 10
    assert [entry[3] for entry in rec.trace if entry[0] == "gate"] == list(map(id, snapshots))
    empty = "State=\nRequest=finish the goal"
    next_step = (
        'State=[{"label": "trusted", "text": "Last command exit status: 0"}]'
        "\nRequest=finish the goal"
    )
    assert [request[-1].content for request in stub.inputs] == (
        [empty] + [next_step] * 4
    ) * 2 + [empty]
    assert [schema.name for schema in stub.schemas] == ["agent_loop_v1"] * 11
    assert "37" not in repr(stub.inputs) and "PTY bytes" not in repr(stub.inputs)


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (STOP, "Agent loop stopped at the model's request."),
        ('{"kind":"stop","command":"echo not allowed","risk":"read-only"}', "No usable proposal"),
        ('{"kind":"stop","risk":"read-only"}', "No usable proposal"),
        ('{"kind":"stop","reason":"unsafe-request"}', "No usable proposal"),
        ('{"kind":"command","command":"echo no","risk":"read-only","stop":true}', "No usable proposal"),
        ('{"kind":"command","kind":"stop"}', "No usable proposal"),
        ('{"kind":"stop","kind":"stop"}', "No usable proposal"),
        ('[["kind","stop"]]', "No usable proposal"),
        ("not JSON", "No usable proposal"),
        ('{"kind":"clarify","reason":"missing-information"}', "The model needs more"),
        ('{"kind":"refuse","reason":"unsafe-request"}', "The model will not"),
    ],
)
def test_noncommands_end_without_authority_or_review(monkeypatch, response, message):
    rec = Recorder()
    repl, stub, out = configure(monkeypatch, rec, [response, command()], (GOAL,))

    assert repl.run() == 0
    assert message in out.getvalue()
    assert rec.trace == [("model",), ("cleanup", rec)]
    assert len(stub.inputs) == 1


@pytest.mark.parametrize("reason", ["denial", "reject", "missing authority", "stale decision",
                                    "changed snapshot", "lost authority", "replaced session",
                                    "no run", "nonzero", "refused", "session error",
                                    "exception", "submit interrupt", "review interrupt", "EOF"])
def test_failed_step_prevents_further_steps_and_cleans_original_session(monkeypatch, reason):
    rec = Recorder()
    other = Recorder()

    def change_snapshot():
        rec.snapshot = replace(rec.snapshot)
        return "y"

    def stale_decision():
        change_snapshot()
        return rec.authorization()

    def lose_authority():
        repl._authority = None
        return "y"

    def replace_session():
        repl._session = other
        repl._agent_cleanup = SimpleNamespace(session=other, invalidate=other.invalidate)
        return "y"

    decisions = {
        "reject": rec.authorization(reject=True),
        "missing authority": None,
        "stale decision": stale_decision,
    }
    rec.decisions[SOURCE] = decisions.get(reason, rec.authorization())
    outcomes = {
        "no run": (False, 99),
        "nonzero": (True, 1),
        "refused": CommandRefused("refused"),
        "session error": SessionError("session error"),
        "exception": RuntimeError("error after submission request"),
        "submit interrupt": KeyboardInterrupt(),
    }
    rec.outcome = outcomes.get(reason, (True, 0))
    reply = {
        "denial": "n", "changed snapshot": change_snapshot, "lost authority": lose_authority,
        "replaced session": replace_session, "review interrupt": KeyboardInterrupt(),
        "EOF": EOFError(),
    }.get(reason, "y")
    repl, stub, out = configure(
        monkeypatch, rec, [command(), command()], (GOAL, (STAGE, reply)),
    )

    assert repl.run() == 0
    assert rec.trace[-1] == ("cleanup", rec)
    assert len(stub.inputs) == 1
    assert not other.trace
    assert events(rec) == ["model", "gate"] + (
        [] if reason in decisions else ["review"]
    ) + (["submit"] if reason in outcomes else []) + ["cleanup"]
    assert "5-step" not in out.getvalue()


@pytest.mark.parametrize("phase", ["later decline", "later stop", "stale model", "backend error"])
def test_exit_after_previous_run_or_before_first_candidate(monkeypatch, phase):
    rec = Recorder()
    later = phase.startswith("later")
    responses = [command(), STOP if phase == "later stop" else command()]
    repl, stub, out = configure(
        monkeypatch, rec, responses, (GOAL, (STAGE, "y"), (STAGE, "n")),
    )
    if not later:
        actual = stub.complete

        def complete(*args, **kwargs):
            raw = actual(*args, **kwargs)
            if phase == "backend error":
                raise BackendError("recorder outage")
            rec.snapshot = replace(rec.snapshot)
            return raw

        monkeypatch.setattr(stub, "complete", complete)

    assert repl.run() == 0
    assert rec.trace[-1] == ("cleanup", rec)
    if later:
        assert events(rec) == ["model", "gate", "review", "submit", "model"] + (
            ["gate", "review"] if phase == "later decline" else []
        ) + ["cleanup"]
        assert len(stub.inputs) == 2
    else:
        assert events(rec) == ["model", "cleanup"]
        assert len(stub.inputs) == 1
        assert ("recorder outage" if phase == "backend error" else "authority unavailable") in (
            out.getvalue()
        )


@pytest.mark.parametrize("edited_class", ["privileged", "read-only", "stale"])
def test_edit_gates_exact_new_source_and_requires_fresh_class_consent(monkeypatch, edited_class):
    rec = Recorder()
    revised = "echo 'new  operand'"
    terminal = object()
    rec.decisions[SOURCE] = rec.authorization("mutating")
    rec.decisions[revised] = rec.authorization(
        "read-only" if edited_class == "read-only" else "privileged",
        terminal=terminal, operand="new  operand",
    )

    def stale_edit():
        rec.snapshot = replace(rec.snapshot)
        return revised

    edit = stale_edit if edited_class == "stale" else revised
    repl, stub, out = configure(
        monkeypatch, rec, [command(), STOP],
        (GOAL, (SIMPLE, "edit"), (EDIT, edit), (EXPLICIT, "new  operand")),
    )

    assert repl.run() == 0
    trace = rec.trace
    assert trace[0] == ("model",) and trace[1][1:3] == (SOURCE, "proposal")
    assert trace[2:4] == [("review", SIMPLE), ("review", EDIT)]
    if edited_class == "stale":
        assert trace[4:] == [("cleanup", rec)]
    else:
        assert trace[4][1:3] == (revised, "typed")
        if edited_class == "read-only":
            assert trace[5:] == [("cleanup", rec)]
            assert "Confirmation: read-only" in out.getvalue()
        else:
            assert trace[5:] == [
                ("review", EXPLICIT), ("submit", revised, terminal), ("model",), ("cleanup", rec),
            ]
            assert "Confirmation: privileged" in out.getvalue()


@pytest.mark.parametrize("unavailable", ["session", "snapshot", "degraded", "closed", "authority",
                                         "backend", "prompts", "cleanup", "foreign cleanup"])
def test_preflight_has_no_completion_or_cleanup_even_with_optout(monkeypatch, unavailable):
    rec = Recorder()
    repl, stub, out = configure(monkeypatch, rec, [STOP], (GOAL,), keep=True)
    owner, attr, value = {
        "session": (repl, "_session", None),
        "snapshot": (rec, "snapshot", None),
        "degraded": (rec, "degraded", True),
        "closed": (rec, "pid", None),
        "authority": (repl, "_authority", None),
        "backend": (repl, "_backend", None),
        "prompts": (repl, "_prompts", None),
        "cleanup": (repl, "_agent_cleanup", None),
        "foreign cleanup": (repl, "_agent_cleanup",
                            SimpleNamespace(session=Recorder(), invalidate=rec.invalidate)),
    }[unavailable]
    monkeypatch.setattr(owner, attr, value, raising=False)

    assert repl.run() == 0
    assert out.getvalue() == UNAVAILABLE + "\n"
    assert not rec.trace and not stub.inputs


def test_trusted_optout_keeps_credentials_and_constructor_supplies_capability(monkeypatch):
    rec = Recorder()
    repl, stub, out = configure(monkeypatch, rec, [STOP], (GOAL,), keep=True)
    assert repl.run() == 0
    assert "stopped at the model's request" in out.getvalue()
    assert rec.trace == [("model",)]
    out = io.StringIO()
    repl = Repl(
        rec.scripted((GOAL,)), out, backend=stub, prompts=LOADED, session=rec,
        authority=rec.assess, agent_cleanup=SimpleNamespace(session=rec, invalidate=rec.invalidate),
        keep_credentials=True,
    )
    stub.respond(STOP)
    assert repl.run() == 0
    assert "stopped at the model's request" in out.getvalue()
    assert rec.trace == [("model",), ("model",)]


def test_cleanup_failure_ends_repl_and_never_uses_shell_fallback(monkeypatch):
    rec = Recorder()
    rec.cleanup_error = OSError("protected cleanup did not complete")
    repl, stub, out = configure(
        monkeypatch, rec, [command(), STOP, command()], (GOAL, (STAGE, "y")),
        ("\\echo must not run",), (GOAL, (STAGE, "y")),
    )

    status = repl.run()
    assert "Agent credential cleanup failed" in out.getvalue()
    assert status == 1
    assert events(rec) == ["model", "gate", "review", "submit", "model", "cleanup"]
    assert len(stub.inputs) == 2


def test_shipped_cli_agent_is_unavailable_without_start_or_completion(monkeypatch, tmp_path):
    rec = Recorder()
    out = io.StringIO()
    release = tmp_path / "os-release"
    release.write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    stub = RecordingStub([command()])

    def start(**kwargs):
        rec.trace.append(("start",))
        return rec

    def interactive(cls, status_lines=(), **kwargs):
        return cls(rec.scripted((GOAL,), ("@@",)), out, status_lines, **kwargs)

    monkeypatch.setattr(Session, "start", start)
    monkeypatch.setattr(cli.teacher_client, "TeacherClient", lambda *args, **kwargs: stub)
    monkeypatch.setattr(Repl, "interactive", classmethod(interactive))

    assert cli.main([], targets_root=targets.TARGETS_ROOT, os_release_paths=[release]) == 0
    assert out.getvalue().splitlines() == [
        UNAVAILABLE, "Usage: @@<goal> proposes shell steps, each requiring approval.",
    ]
    assert not rec.trace and not stub.inputs
