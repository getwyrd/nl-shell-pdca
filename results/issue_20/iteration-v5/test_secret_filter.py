"""Issue #20: disclosure at the real REPL request and context replay boundary."""

import io
import json
from time import process_time
from types import SimpleNamespace

import pytest

from nl_shell import confirm, gate, prompts, render
from nl_shell.backend import RecordingStub
from nl_shell.reader import StateItem
from nl_shell.repl import Repl

ANSWER = '{"kind":"clarify","reason":"missing-information"}'
PATH = "/home/fixture-user/project/tool.log"
BENIGN = StateItem("local-reference", f"Could not open {PATH}")


def fence(verb, label="PRIVATE KEY", *, lead="-----", tail="-----"):
    """Build synthetic fixture delimiters separately from the canary body."""
    return f"{lead}{verb} {label}{tail}"


def exchange(monkeypatch, items, *, retry=False):
    responses = [ANSWER]
    collaborators = {}
    if retry:
        command = "sudo echo fixture"
        responses.insert(
            0, json.dumps({"kind": "command", "command": command, "risk": "privileged"})
        )
        # No Session.run method, PTY, server or command execution.
        session = SimpleNamespace(snapshot=object(), degraded=False)
        calls = []

        def authority(source, *, origin, session, snapshot):
            calls.append((source, origin, snapshot))
            return SimpleNamespace(
                assessment=confirm.Assessment(gate.Result("privileged", (), False)),
                terminal=None,
            )

        collaborators = {"session": session, "authority": authority}
    stub = RecordingStub(responses)
    out = io.StringIO()
    loaded = prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ())
    turns = iter(("@inspect foreground", ":context"))
    replay_start = None

    def read(prompt):
        nonlocal replay_start
        assert prompt == "nl> "
        turn = next(turns, None)
        if turn is None:
            raise EOFError
        if turn == ":context":
            replay_start = out.tell()
        return turn

    repl = Repl(read, out, backend=stub, prompts=loaded, **collaborators)
    monkeypatch.setattr(repl, "_state_items", lambda: items)
    assert repl.run() == 0
    if retry:
        assert calls == [(command, "proposal", session.snapshot)]
    assert len(stub.inputs) == (2 if retry else 1)
    replay = out.getvalue()[replay_start:]
    assert replay == render.escape(prompts.render_input(stub.inputs[-1])) + "\n"
    return stub.inputs, replay


def state(messages):
    text = messages[-1].content
    assert text.endswith("\nRequest=inspect foreground")
    return json.loads(text.removeprefix("State=").split("\nRequest=", 1)[0])


def assert_state(messages, *items):
    assert state(messages) == [
        {"label": item.label, "text": item.text} for item in items
    ]


def assert_absent(messages, replay, *canaries):
    for canary in canaries:
        assert all(canary not in entry.content for entry in messages)
        assert canary not in replay


@pytest.mark.parametrize(
    ("pattern", "expected"),
    [
        ("PASSWORD={a}", "PASSWORD=<redacted>"),
        ("PASSWD={a}", "PASSWD=<redacted>"),
        ("TOKEN={a}", "TOKEN=<redacted>"),
        ("ACCESS_TOKEN={a}", "ACCESS_TOKEN=<redacted>"),
        ("API_TOKEN={a}", "API_TOKEN=<redacted>"),
        ("API_KEY={a}", "API_KEY=<redacted>"),
        ("SECRET={a}", "SECRET=<redacted>"),
        ("CLIENT_SECRET={a}", "CLIENT_SECRET=<redacted>"),
        ("AWS_SECRET_ACCESS_KEY={a}", "AWS_SECRET_ACCESS_KEY=<redacted>"),
        ("service_TOKEN={a}", "service_TOKEN=<redacted>"),
        ("service_PASSWORD: {a}", "service_PASSWORD: <redacted>"),
        ("a1_SECRET={a}", "a1_SECRET=<redacted>"),
        ("vendor_API_KEY={a}", "vendor_API_KEY=<redacted>"),
        (
            '"Api_Key" = "{a} {b}"\nfollowing benign',
            '"Api_Key" = <redacted>\nfollowing benign',
        ),
        ("'token': '{a} {b}'", "'token': <redacted>"),
        ("X-API-Key: {a}", "X-API-Key: <redacted>"),
        ("Authorization: Basic {a}==", "Authorization: <redacted>"),
        ("Authorization: Bearer {a}", "Authorization: <redacted>"),
        ("Proxy-Authorization: Basic {a}=", "Proxy-Authorization: <redacted>"),
        (
            'Proxy-Authorization: "Bearer {a}="\nfollowing benign',
            "Proxy-Authorization: <redacted>\nfollowing benign",
        ),
        ("Bearer {a}==", "<redacted>"),
        ("to\x1b[31mken\x1b[0m={a}", "token=<redacted>"),
        ("TOKEN=/home/private-{a}/{b}", "TOKEN=<redacted>"),
        (
            "\n".join(
                (
                    fence("BEGIN", "OPENSSH PRIVATE KEY"),
                    "{a}",
                    "{b}",
                    fence("END", "OPENSSH PRIVATE KEY"),
                    "following benign",
                )
            ),
            "<redacted>\nfollowing benign",
        ),
        (
            "\n".join(
                (
                    fence("BEGIN", "PGP PRIVATE KEY BLOCK"),
                    "",
                    "{a}",
                    "={b}",
                    fence("END", "PGP PRIVATE KEY BLOCK"),
                    "following benign",
                )
            ),
            "<redacted>\nfollowing benign",
        ),
    ],
)
def test_redacts_whole_value_and_retains_provenance(
    monkeypatch, pattern, expected, request
):
    number = request.node.callspec.indices["pattern"]
    a, b = f"redact-{number}-alpha", f"redact-{number}-omega"
    item = StateItem("untrusted", "preceding benign\n" + pattern.format(a=a, b=b))
    (sent,), replay = exchange(monkeypatch, (item, BENIGN))
    assert_absent(sent, replay, a, b)
    assert_state(sent, StateItem("untrusted", "preceding benign\n" + expected), BENIGN)
    assert "<redacted>" in replay
    assert PATH in replay


@pytest.mark.parametrize(
    "pattern",
    [
        '"TOKEN={a} {b}"',
        "'PASSWORD:{a}'",
        "[--api-key={a}]",
        "nested=[tool, (--client-secret:{a})]",
        '[tool "--api-token" "{a} {b}"]',
        "---service-token={a}",
        "-password {a}",
        "--password: {a}",
        "options=('--client-secret={a}',)",
        "tool TOKEN={a}",
        "TOKEN={a} {b}",
        "TOKEN=\n{a}",
        "TOKEN\n={a}",
        "TOKEN=={a}",
        "TOKEN:= {a}",
        "TOKEN =>{a}",
        "TOKEN | = {a}",
        "TOKEN: |\n  {a}\n  {b}",
        "TOKEN={a}\n  {b}",
        "!'PASSWORD'=[{a}]",
        "TOKEN={a},",
        "TOKEN={a}; extra",
        "TOKEN\u00a0=\u00a0{a}",
        "TOKEN={a}\u00a0{b}",
        'TOKEN="{a}\\{b}"',
        "TOKEN='{a}' {b}",
        "PASSWORD={a} API_TOKEN={b}",
        "PASSWORD={a}Bearer {b}",
        "TOKEN={a} --password {b}",
        "Authorization: Custom {a} {b}",
        "Proxy-Authorization: Digest {a} {b}",
        "X-API-Key: {a} {b}",
        "Authorization: Basic {a} {b}",
        "Proxy-Authorization: Bearer {a}\n  {b}",
        "Bearer {a} {b}",
        "Bearer\n{a}",
        "token type: Bearer\n\n{a}",
        "Bearer\u00a0{a}",
        "Bearer-{a}",
        fence("BEGIN", "RSA PRIVATE KEY") + "\n{a}\n{b}",
        fence("BEGIN", "PGP PRIVATE KEY BLOCK") + "\n\n{a}\n{b}",
        fence("END", "PGP PRIVATE KEY BLOCK") + "\n{a}",
        fence("END") + "\n{a}",
        "\n".join(
            (
                fence("BEGIN", "RSA PRIVATE KEY"),
                "{a}",
                fence("END", "EC PRIVATE KEY"),
                "{b}",
            )
        ),
        "\n".join(
            (fence("BEGIN"), fence("BEGIN"), "{a}", fence("END"), "{b}", fence("END"))
        ),
        fence("BEGIN", "RSA PRIVATE KEY", lead="") + "\n{a}",
        fence("BEGIN", "OPENSSH PRIVATE KEY", lead="-") + "\n{a}",
        fence("BEGIN", "PGP PRIVATE KEY BLOCK", lead="", tail="") + "\n{a}",
        fence("BEGIN", "RSA PRIVATE", tail="") + "\n{a}",
        "\n".join(
            (
                fence("BEGIN", "RSA PRIVATE\nKEY"),
                "{a}",
                fence("END", "RSA PRIVATE\nKEY"),
                "{b}",
            )
        ),
        "\x1b[0KTOKEN={a}",
        "\x1b[KPASSWORD={a}",
        "\x1b[1GPASSWORD={a}",
        "\x1b[?25lPASSWORD={a}",
        "PASSWORD\x1b[K={a}",
        "PASSWORD\x1b[2C={a}",
        "Bearer\x1b[K{a}",
        "PASS\x1b[2CWORD={a}",
        "TOKEN={a}\x00{b}",
    ],
)
def test_omits_recognized_ambiguous_item(monkeypatch, pattern, request):
    number = request.node.callspec.indices["pattern"]
    a, b, whole = (f"omit-{number}-{part}" for part in ("alpha", "omega", "whole-item"))
    item = StateItem("untrusted", whole + "\n" + pattern.format(a=a, b=b))
    (sent,), replay = exchange(monkeypatch, (item, BENIGN))
    assert_absent(sent, replay, a, b, whole)
    assert_state(sent, BENIGN)


def test_label_and_code_point_admission(monkeypatch):
    cap = 64 * 1024
    at_limit = StateItem("trusted", "é" * cap)
    oversized = "oversized-output" + "é" * (cap + 1 - len("oversized-output"))
    items = (
        BENIGN,
        at_limit,
        StateItem("secret", "screen-only-output"),
        StateItem("SECRET", "noncanonical-secret-output"),
        StateItem("unknown", "unknown-provenance-output"),
        StateItem("", "unlabelled-output"),
        StateItem("untrusted", oversized),
    )
    (sent,), replay = exchange(monkeypatch, items)
    assert_state(sent, BENIGN, at_limit)
    assert_absent(
        sent, replay, *(item.text for item in items[2:-1]), "oversized-output"
    )


@pytest.mark.parametrize("tail", ["-", "é"])
def test_hyphen_run_at_limit_remains_benign_and_bounded(monkeypatch, tail):
    item = StateItem("untrusted", "-" * (64 * 1024 - 1) + tail)
    start = process_time()
    (sent,), replay = exchange(monkeypatch, (item,))
    assert process_time() - start < 2.0
    assert_state(sent, item)


def test_clean_room_retry_subsets_disclosed_state_without_restoring_credentials(
    monkeypatch,
):
    trusted = StateItem(
        "trusted", "retry-trusted-diagnostic\nPASSWORD=retry-trusted-secret"
    )
    scrubbed = StateItem("trusted", "retry-trusted-diagnostic\nPASSWORD=<redacted>")
    ambiguous = StateItem(
        "trusted", "retry-omitted-item\nTOKEN=retry-first retry-second"
    )
    untrusted = StateItem("untrusted", "retry-untrusted-diagnostic")
    screen_only = StateItem("secret", "retry-screen-only")
    (initial, retry), replay = exchange(
        monkeypatch, (trusted, ambiguous, untrusted, BENIGN, screen_only), retry=True
    )
    for sent in (initial, retry):
        assert_absent(
            sent,
            replay,
            "retry-trusted-secret",
            "retry-first",
            "retry-second",
            "retry-omitted-item",
            "retry-screen-only",
        )
    assert_state(initial, scrubbed, untrusted, BENIGN)
    assert_state(retry, scrubbed, BENIGN)
    assert_absent(retry, replay, untrusted.text)
