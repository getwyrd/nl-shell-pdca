"""Issue #20: disclosure at the real prompt boundary and ADR-0030 conformance."""

import io
import json
from importlib import import_module

import pytest

from nl_shell import prompts
from nl_shell.backend import RecordingStub
from nl_shell.reader import StateItem
from nl_shell.repl import Repl


def pem_marker(direction, kind="PRIVATE KEY"):
    return f"-----{direction} {kind}-----"


@pytest.mark.parametrize("sink", ["backend", "context"])
def test_foreground_state_disclosure(monkeypatch, sink):
    credential = "fixture-only-credential"
    secret_text = "screen-only fixture"
    truncated_body = "partial-private-material"
    diagnostic = "build exited with status 7"
    request = "@explain the build result"
    turns = iter((request, ":context"))

    def read(_prompt):
        turn = next(turns, None)
        if turn is None:
            raise EOFError
        return turn

    backend = RecordingStub(('{"kind":"clarify","reason":"missing-information"}',))
    out = io.StringIO()
    template = prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ())
    repl = Repl(read, out, backend=backend, prompts=template)
    monkeypatch.setattr(
        repl,
        "_state_items",
        lambda: (
            StateItem("untrusted", f"{diagnostic}\nTOKEN={credential}"),
            StateItem("secret", secret_text),
            StateItem("trusted", f"{pem_marker('BEGIN')}\n{truncated_body}"),
        ),
    )
    assert repl.run() == 0
    (sent,) = backend.inputs
    payload, expected_provenance = (
        ("\n".join(message.content for message in sent), '"label": "untrusted"')
        if sink == "backend"
        else (out.getvalue(), prompts.render_input(sent))
    )
    assert credential not in payload
    assert secret_text not in payload
    assert truncated_body not in payload
    assert diagnostic in payload
    assert "TOKEN=<redacted>" in payload
    assert expected_provenance in payload
    if sink == "backend":
        state = sent[-1].content.split("\nRequest=", 1)[0].removeprefix("State=")
        assert json.loads(state) == [{"label": "untrusted", "text": f"{diagnostic}\nTOKEN=<redacted>"}]


@pytest.fixture
def policy():
    # Keep collection and the real-boundary oracle working on the unpatched tree.
    try:
        return import_module("nl_shell.secret_filter")
    except ModuleNotFoundError as exc:
        if exc.name != "nl_shell.secret_filter":
            raise
        pytest.skip("Policy conformance applies only with the production module present")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ok\nexit status: 7", "ok\nexit status: 7"),
        ("notPASSWORD=x db.password=y api-token=z", "notPASSWORD=x db.password=y api-token=z"),
        ("hint: app --mode=debug", "hint: app --mode=debug"),
        ("Password : demo; retry later", "Password : <redacted>; retry later"),
        ("PASSWD='$test words' status=ok", "PASSWD='<redacted>' status=ok"),
        ("TOKEN=demo ACCESS_TOKEN=demo", "TOKEN=<redacted> ACCESS_TOKEN=<redacted>"),
        ('"API_TOKEN": "fixture" }', '"API_TOKEN": "<redacted>" }'),
        ('x"PASSWORD"=fixture', 'x"PASSWORD"=<redacted>'),
        ('API_KEY="a \\"quoted\\" value"', 'API_KEY="<redacted>"'),
        ("secret=demo client_secret=demo", "secret=<redacted> client_secret=<redacted>"),
        ("Authorization: bEaReR demo.0==", "Authorization: bEaReR <redacted>"),
        ('"authorization": "Bearer demo.0=="', '"authorization": "Bearer <redacted>"'),
        ("mysql --password=fixture", "mysql --password=<redacted>"),
        ("app --token=fixture -API_KEY=fixture", "app --token=<redacted> -API_KEY=<redacted>"),
        ('PASSWORD="TOKEN=fixture"', 'PASSWORD="<redacted>"'),
        ("TOKEN=abc,;)]} retry later", "TOKEN=<redacted>,;)]} retry later"),
        ('PASSWORD="TOKEN" = fixture', None),
        ('"PASSWORD=fixture"', None),
        ('["TOKEN=fixture"]', None),
        ('password => "fixture"', None),
        ("password: |\n fixture", None),
        ("password: >-\n fixture", None),
        ("token = = fixture", None),
        ("password :: fixture", None),
        ("password: - fixture", None),
        ('PASSWORD="unterminated', None),
        ('TOKEN=""suffix', None),
        ("TOKEN=\nfixture", None),
        ("PASSWORD=prefix\u2003suffix", None),
        ("Authorization: Bearer prefix\u00a0suffix", None),
        ("Authorization: Bearer", None),
        ("PASSWORD=p@ss)fixture", None),
        ("PASSWORD=ab,fixture", None),
        ("TOKEN=a,OTHER=b", None),
        ("TOKEN=abc,\u2003outside", None),
    ],
)
def test_output_conformance(policy, text, expected):
    assert policy.scrub_output(text) == expected


def test_private_key_conformance(policy):
    start = pem_marker("BEGIN", "RSA PRIVATE KEY")
    end = pem_marker("END", "RSA PRIVATE KEY")
    body = "synthetic key body"
    assert policy.scrub_output(f"diagnostic\r\n{start}\r\n{body}\r\n{end}\r\nok") == (
        "diagnostic\r\n<redacted>\r\nok"
    )
    for text in (
        f"{start}\n{body}",
        f"{start[:-5]}\n{body}\n{end}",
        f"{start}\n{body}\n{pem_marker('END')}",
        f"{start}\n{start}\n{end}",
        f"{start}\n{body} {end}\nstill in block",
        f"{body}\n{end}",
        f'PASSWORD="{start}"\n{body}',
    ):
        assert policy.scrub_output(text) is None


def test_state_admission_and_bound(policy):
    benign = StateItem("local-reference", "usage information")
    state = (
        StateItem("secret", "not recognizable by content"),
        StateItem("Secret", "noncanonical label"),
        StateItem("unknown", "unknown label"),
        StateItem("trusted", "a" * (64 * 1024 + 1)),
        benign,
    )
    assert tuple(policy.scrub_state_items(state)) == (benign,)
    assert policy.scrub_output("a" * (64 * 1024)) == "a" * (64 * 1024)


def test_environment_admission(policy):
    environment = {
        "LANG": "de_DE.UTF-8@euro",
        "TERM": "xterm-256color",
        "HOME": "/example",
        "USER": "fixture",
        "SHELL": "/bin/bash",
        "PWD": "/example/work",
        "TOKEN": "fixture",
        "LC_ALL": "C",
        "lang": "C",
    }
    assert policy.admit_environment(environment) == {
        "LANG": "de_DE.UTF-8@euro",
        "TERM": "xterm-256color",
    }
    for value in ("", "value\n", "a b", "a=b", "C\x00", "dé", "x" * 65, " C", "/tmp"):
        assert policy.admit_environment({"LANG": value, "TERM": value}) == {}
    assert policy.admit_environment({"LANG": "C", "TERM": "x" * 64}) == {
        "LANG": "C",
        "TERM": "x" * 64,
    }
