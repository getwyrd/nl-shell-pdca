"""Conformance for disclosure policy and regression at the real REPL boundary."""

import io

import pytest

from nl_shell import prompts
from nl_shell.backend import RecordingStub
from nl_shell.reader import StateItem
from nl_shell.repl import Repl


def pem_marker(kind, *key_type):
    return " ".join((f"-----{kind}", *key_type, "PRIVATE", "KEY-----"))


@pytest.mark.parametrize("sink", ["backend", "context"])
def test_foreground_state_disclosure(monkeypatch, sink):
    credential = "synthetic-foreground-value"
    screen_only = "screen-only fixture text"
    incomplete_key = "synthetic-unclosed-pem-body"
    state = (
        StateItem("untrusted", f"worker timed out\nACCESS_TOKEN={credential}"),
        StateItem("secret", screen_only),
        StateItem("local-reference", f"{pem_marker('BEGIN')}\n{incomplete_key}"),
    )
    turns = iter(("explain the timeout", ":context", ":exit"))
    stub = RecordingStub(["not a proposal"])
    out = io.StringIO()
    loaded = prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ())
    repl = Repl(lambda _prompt: next(turns), out, backend=stub, prompts=loaded)
    monkeypatch.setattr(repl, "_state_items", lambda: state)
    assert repl.run() == 0
    assert len(stub.inputs) == 1

    visible = (
        "\n".join(message.content for message in stub.inputs[0])
        if sink == "backend"
        else out.getvalue()
    )
    assert "worker timed out" in visible
    assert '"label": "untrusted"' in visible
    assert screen_only not in visible
    assert credential not in visible
    assert incomplete_key not in visible
    assert "ACCESS_TOKEN=<redacted>" in visible


def test_environment_admission():
    policy = pytest.importorskip("nl_shell.secret_filter")

    captured = {
        "LANG": "sr_RS.UTF-8@latin",
        "TERM": "xterm-256color",
        "HOME": "/synthetic/home",
        "USER": "synthetic-user",
        "SHELL": "/synthetic/shell",
        "PWD": "/synthetic/cwd",
        "EXTRA": "ordinary-value",
        "lang": "C",
    }
    assert policy.admit_environment(captured) == {
        "LANG": "sr_RS.UTF-8@latin",
        "TERM": "xterm-256color",
    }
    largest = {"LANG": "C", "TERM": "x" * 64}
    assert policy.admit_environment(largest) == largest


@pytest.mark.parametrize("value", ["", "one\ntwo", "one\r", "two words", "térm", "x" * 65, "X=bad"])
def test_environment_rejects_non_identifiers(value):
    policy = pytest.importorskip("nl_shell.secret_filter")

    assert policy.admit_environment({"LANG": value, "TERM": value}) == {}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("workers ready\nempty queue", "workers ready\nempty queue"),
        (
            "MY_TOKEN=ordinary token_count=4 passwords=normal",
            "MY_TOKEN=ordinary token_count=4 passwords=normal",
        ),
        ("Password=demo-a; PASSWD: demo-b", "Password=<redacted>; PASSWD: <redacted>"),
        ("TOKEN='demo value' API_TOKEN=demo", "TOKEN='<redacted>' API_TOKEN=<redacted>"),
        (
            '{"API_KEY": "demo \\"suffix", "summary": "ok"}',
            '{"API_KEY": "<redacted>", "summary": "ok"}',
        ),
        ("sEcReT=demo CLIENT_SECRET: demo", "sEcReT=<redacted> CLIENT_SECRET: <redacted>"),
        (
            "Authorization: bEaReR demo.a-b==\nstatus=403",
            "Authorization: bEaReR <redacted>\nstatus=403",
        ),
        (
            '{"authorization": "Bearer demo", "status": 403}',
            '{"authorization": "<redacted>", "status": 403}',
        ),
        (
            "\r\n".join(
                (
                    "status ok",
                    pem_marker("BEGIN", "OPENSSH"),
                    "fixture",
                    pem_marker("END", "OPENSSH"),
                    "retry",
                )
            ),
            "status ok\r\n<redacted>\r\nretry",
        ),
        ("TOKEN=<redacted>", "TOKEN=<redacted>"),
        (f"{pem_marker('BEGIN')}\nfixture", None),
        (f"{pem_marker('BEGIN', 'RSA')}\nfixture\n{pem_marker('END', 'EC')}", None),
        (f"fixture\n{pem_marker('END')}", None),
        (f"prefix {pem_marker('BEGIN')}", None),
        ("PASSWORD='fixture\nnext line", None),
        ("TOKEN=fixture\\\nnext line", None),
        ("TOKEN='one'two", None),
        ("TOKEN=Authorization: Bearer fixture", None),
        ("TOKEN={value}", None),
        ("TOKEN=\nfixture", None),
        ("diagnostic\x1bTOKEN=fixture", None),
        ("x" * 65_537, None),
    ],
)
def test_foreground_output_policy(text, expected):
    policy = pytest.importorskip("nl_shell.secret_filter")

    assert policy.scrub_output(text) == expected
