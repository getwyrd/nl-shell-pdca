"""Disclosure policy conformance and the real model/context boundary."""

import importlib.util
import io
import json

import pytest

from nl_shell import prompts
from nl_shell.backend import RecordingStub
from nl_shell.reader import StateItem
from nl_shell.repl import Repl


@pytest.mark.parametrize(
    "ambiguous",
    [
        'PASSWORD="TOKEN" = synthetic-overlap',
        'password => "synthetic-overlap"',
        "password: |\n synthetic-overlap",
    ],
)
def test_foreground_state_is_filtered_before_both_sinks(monkeypatch, ambiguous):
    request = "Explain TOKEN=synthetic-user-text"
    lines = iter([f"@ {request}", ":context", ":exit"])
    backend = RecordingStub(["{}"])
    out = io.StringIO()
    loaded = prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ())
    repl = Repl(lambda _prompt: next(lines), out, backend=backend, prompts=loaded)
    state = (
        StateItem("untrusted", "worker diagnostic; TOKEN=synthetic-captured-value"),
        StateItem("secret", "synthetic-screen-only"),
        StateItem("untrusted", f"omit-this-item; {ambiguous}"),
        StateItem("unknown", "synthetic-unknown-source"),
    )
    monkeypatch.setattr(repl, "_state_items", lambda: state)
    assert repl.run() == 0

    (sent,) = backend.inputs
    payload = sent[-1].content
    replay = out.getvalue()
    withheld = (
        "synthetic-captured-value",
        "synthetic-screen-only",
        "synthetic-overlap",
        "synthetic-unknown-source",
        "omit-this-item",
    )
    leaks = [
        (sink, value)
        for sink, text in (("backend", payload), (":context", replay))
        for value in withheld
        if value in text
    ]
    assert not leaks
    assert payload.endswith(f"\nRequest={request}")
    state_json = payload.removeprefix("State=").split("\nRequest=", 1)[0]
    assert json.loads(state_json) == [
        {"label": "untrusted", "text": "worker diagnostic; TOKEN=<redacted>"}
    ]
    assert prompts.render_input(sent) in replay


def _policy():
    # The C4 red leg reverts the production module. Only the pre-existing REPL
    # path above is the regression oracle, not absence of the new API.
    if importlib.util.find_spec("nl_shell.secret_filter") is None:
        pytest.skip("proposed policy API not present on the pre-fix tree")
    from nl_shell import secret_filter

    return secret_filter


def test_environment_admission_is_synthetic_and_deny_by_default():
    policy = _policy()
    assert policy.admit_environment(
        {
            "LANG": "en_US.UTF-8",
            "TERM": "xterm-256color",
            "HOME": "/home/sample",
            "USER": "sample",
            "SHELL": "/bin/bash",
            "PWD": "/home/sample/project",
            "EXTRA": "ordinary",
            "API_KEY": "synthetic-env-value",
        }
    ) == {"LANG": "en_US.UTF-8", "TERM": "xterm-256color"}
    assert policy.admit_environment({"LANG": "C.UTF-8", "TERM": "dumb"}) == {
        "LANG": "C.UTF-8",
        "TERM": "dumb",
    }
    assert policy.admit_environment({"lang": "C", "term": "dumb"}) == {}


@pytest.mark.parametrize(
    "value", ["", "x\r\ny", "x\n", " with-space", "/tmp/file", "é", "x" * 65]
)
def test_environment_rejects_malformed_identifiers(value):
    assert _policy().admit_environment({"LANG": value, "TERM": value}) == {}


def _private_key_marker(edge, kind=""):
    """Build markers around a synthetic body, never load a key file."""
    key_type = f"{kind} " if kind else ""
    return f"-----{edge} {key_type}PRIVATE KEY-----"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("worker diagnostic", "worker diagnostic"),
        ("Last command exit status: 1", "Last command exit status: 1"),
        (
            "X_TOKEN=value api-token=value db.password=value",
            "X_TOKEN=value api-token=value db.password=value",
        ),
        ("passWord: synthetic; PASSWD=synthetic", "passWord: <redacted>; PASSWD=<redacted>"),
        ("TOKEN=synthetic ACCESS_TOKEN=synthetic", "TOKEN=<redacted> ACCESS_TOKEN=<redacted>"),
        ("API_TOKEN=a.b API_KEY=abc/def+ghi=", "API_TOKEN=<redacted> API_KEY=<redacted>"),
        ("SECRET=synthetic CLIENT_SECRET=synthetic", "SECRET=<redacted> CLIENT_SECRET=<redacted>"),
        ('{"API_KEY": "sample with spaces", "ok": true}', '{"API_KEY": "<redacted>", "ok": true}'),
        (r"note: secret='sample\'s text'; done", "note: secret='<redacted>'; done"),
        ('PASSWORD="TOKEN = sample"; diagnostic', 'PASSWORD="<redacted>"; diagnostic'),
        ("aUtHoRiZaTiOn: bEaReR sample.a-b=; ok", "aUtHoRiZaTiOn: bEaReR <redacted>; ok"),
        (
            f"before\n{_private_key_marker('BEGIN', 'OPENSSH')}\nsample\n"
            f"{_private_key_marker('END', 'OPENSSH')}\nafter",
            "before\n<redacted>\nafter",
        ),
        (
            f"{_private_key_marker('BEGIN', 'RSA')}\r\nsample\r\n"
            f"  {_private_key_marker('END', 'RSA')}\r\nafter",
            "<redacted>\r\nafter",
        ),
        ("password => \"synthetic\"", None),
        ("password: |\n synthetic", None),
        ("password: >-\n synthetic", None),
        ("token = = synthetic", None),
        ("password :: synthetic", None),
        ('PASSWORD="TOKEN" = synthetic', None),
        ("PASSWORD='API_KEY': synthetic", None),
        ("TOKEN=API_KEY= synthetic", None),
        ("TOKEN=synthetic*fragment", None),
        ("TOKEN=", None),
        ("TOKEN=\nsynthetic", None),
        ("TOKEN='synthetic\ncontinued'", None),
        ("Authorization: Bearer", None),
        ("Authorization: Bearer > synthetic", None),
        (f"{_private_key_marker('BEGIN')}\nsynthetic", None),
        (
            f"{_private_key_marker('BEGIN')}\nsynthetic\n{_private_key_marker('END', 'RSA')}",
            None,
        ),
        (f"synthetic\n{_private_key_marker('END')}", None),
        ("x" * 65_537, None),
    ],
)
def test_output_conformance(text, expected):
    assert _policy().scrub_output(text) == expected


@pytest.mark.parametrize("label", ["secret", "Secret", "", "unexpected"])
def test_source_exclusion_is_independent_of_content(label):
    assert _policy().scrub_state(label, "ordinary screen text") is None


@pytest.mark.parametrize("label", ["trusted", "local-reference", "untrusted"])
def test_eligible_provenance_does_not_exempt_text(label):
    assert _policy().scrub_state(label, "TOKEN=synthetic") == "TOKEN=<redacted>"
