"""Issue #20. Check disclosure in backend requests and real :context replay."""

import io
import json
from types import SimpleNamespace

import pytest

from nl_shell import confirm, gate, prompts, render
from nl_shell.backend import RecordingStub
from nl_shell.reader import StateItem
from nl_shell.repl import Repl

NO_PROPOSAL = '{"kind": "clarify", "reason": "missing-information"}'
PATH = "/home/fixture-user/work/report.txt"
CONTROL = StateItem("local-reference", f"could not open {PATH}")


def key_fence(direction, kind):
    """Build a real fence for synthetic text, never an actual key."""
    return f"-----{direction} {kind}-----"


PGP_BEGIN = key_fence("BEGIN", "PGP PRIVATE KEY BLOCK")
PGP_END = key_fence("END", "PGP PRIVATE KEY BLOCK")
PEM_BEGIN = key_fence("BEGIN", "PRIVATE KEY")
PEM_END = key_fence("END", "PRIVATE KEY")
OPENSSH_BEGIN = key_fence("BEGIN", "OPENSSH PRIVATE KEY")
OPENSSH_END = key_fence("END", "OPENSSH PRIVATE KEY")
RSA_BEGIN = key_fence("BEGIN", "RSA PRIVATE KEY")
EC_END = key_fence("END", "EC PRIVATE KEY")


def run_turn(monkeypatch, items, *, responses=(NO_PROPOSAL,), **collaborators):
    stub = RecordingStub(responses)
    out = io.StringIO()
    turns = iter(("@explain this diagnostic", ":context", ":exit"))
    replay_at = None

    def read(prompt):
        nonlocal replay_at
        assert prompt == "nl> "
        line = next(turns)
        if line == ":context":
            replay_at = out.tell()
        return line

    loaded = prompts.Prompts("fixture", (), "State={state}\nRequest={request}", ())
    repl = Repl(read, out, backend=stub, prompts=loaded, **collaborators)
    monkeypatch.setattr(repl, "_state_items", lambda: items)
    assert repl.run() == 0
    assert replay_at is not None
    return stub.inputs, out.getvalue()[replay_at:]


def assert_state(messages, *items):
    state, request = messages[-1].content.removeprefix("State=").split("\nRequest=", 1)
    assert json.loads(state) == [{"label": i.label, "text": i.text} for i in items]
    assert request == "explain this diagnostic"


def assert_absent(canaries, **sinks):
    leaks = {
        sink: [canary for canary in canaries if any(canary in text for text in texts)]
        for sink, texts in sinks.items()
    }
    assert not any(leaks.values()), leaks


def assert_replay(replay, messages):
    assert replay == render.escape(prompts.render_input(messages)) + "\n"


@pytest.mark.parametrize(
    ("source", "expected", "canaries"),
    [
        ("PaSsWoRd=canary_exact", "PaSsWoRd=<redacted>", ("canary_exact",)),
        ("DB_PASSWORD: canary_prefix", "DB_PASSWORD: <redacted>", ("canary_prefix",)),
        ("CI_TOKEN=canary_ci", "CI_TOKEN=<redacted>", ("canary_ci",)),
        ("TEAM_SECRET=canary_team", "TEAM_SECRET=<redacted>", ("canary_team",)),
        ("EDGE_API_KEY=canary_edge", "EDGE_API_KEY=<redacted>", ("canary_edge",)),
        (
            "AWS_SECRET_ACCESS_KEY = canary_aws",
            "AWS_SECRET_ACCESS_KEY = <redacted>",
            ("canary_aws",),
        ),
        (
            '"Api_Key": "canary_quoted_left canary_quoted_right"\nkept-after',
            '"Api_Key": <redacted>\nkept-after',
            ("canary_quoted_left", "canary_quoted_right"),
        ),
        (
            "CLIENT_SECRET=/home/fixture-value/private.txt\t  ",
            "CLIENT_SECRET=<redacted>\t  ",
            ("/home/fixture-value/private.txt",),
        ),
        (
            "AuthoriZation: Basic canary_basic==",
            "AuthoriZation: <redacted>",
            ("canary_basic",),
        ),
        (
            "Authorization: Bearer canary_header",
            "Authorization: <redacted>",
            ("canary_header",),
        ),
        (
            "Proxy-Authorization: Basic canary_proxy_basic=",
            "Proxy-Authorization: <redacted>",
            ("canary_proxy_basic",),
        ),
        (
            "Proxy-Authorization:\tBearer canary_proxy_bearer==",
            "Proxy-Authorization:\t<redacted>",
            ("canary_proxy_bearer",),
        ),
        ("Bearer canary_standalone=", "<redacted>", ("canary_standalone",)),
        ("X-API-Key: canary_x", "X-API-Key: <redacted>", ("canary_x",)),
        ("PASS\x1b[31mWD\x1b[m=canary_sgr", "PASSWD=<redacted>", ("canary_sgr",)),
        (
            f"{OPENSSH_BEGIN}\ncanary_pem\n"
            f"{OPENSSH_END}\nkept-after",
            "<redacted>\nkept-after",
            ("canary_pem", "BEGIN OPENSSH", "END OPENSSH"),
        ),
        (
            f"{PGP_BEGIN}\ncanary_pgp_meta\ncanary_pgp_body\n"
            f"{PGP_END}\nkept-after",
            "<redacted>\nkept-after",
            ("canary_pgp_meta", "canary_pgp_body", "BEGIN PGP", "END PGP"),
        ),
    ],
)
def test_retains_only_safe_text(monkeypatch, source, expected, canaries):
    items = (CONTROL, StateItem("untrusted", "kept-before\n" + source))
    (messages,), replay = run_turn(monkeypatch, items)
    assert_absent(canaries, backend=[m.content for m in messages], replay=[replay])
    assert_state(messages, CONTROL, StateItem("untrusted", "kept-before\n" + expected))
    assert_replay(replay, messages)


@pytest.mark.parametrize(
    ("source", "canaries"),
    [
        ('"TOKEN=canary_assignment"', ("canary_assignment",)),
        ('"TOKEN=canary_wrapped_assignment"', ("canary_wrapped_assignment",)),
        ("Bearer, canary_bearer_punct", ("canary_bearer_punct",)),
        ("Bearer<canary_bearer_bracket>", ("canary_bearer_bracket",)),
        ("argv=['--api-key=canary_argv']", ("canary_argv",)),
        ("outer[{---client-secret:canary_nested}]", ("canary_nested",)),
        ("--ACCESS_TOKEN canary_space", ("canary_space",)),
        ("---api-key:canary_colon", ("canary_colon",)),
        ("--password=canary_equals", ("canary_equals",)),
        ("Authorization: Digest canary_digest", ("canary_digest",)),
        ("Proxy-Authorization: Custom canary_custom", ("canary_custom",)),
        (
            "Authorization: Basic canary_auth_left canary_auth_right",
            ("canary_auth_left", "canary_auth_right"),
        ),
        (
            "Bearer canary_bearer_left canary_bearer_right",
            ("canary_bearer_left", "canary_bearer_right"),
        ),
        (f"{PEM_BEGIN}\ncanary_short_pem", ("canary_short_pem",)),
        (f"{PGP_BEGIN}\ncanary_short_pgp", ("canary_short_pgp",)),
        (
            "\u00a0".join((PGP_BEGIN[:5], PGP_BEGIN[5:])) + "\ncanary_spaced_fence",
            ("canary_spaced_fence",),
        ),
        (f"canary_orphan_pem\n{PEM_END}", ("canary_orphan_pem",)),
        (f"canary_orphan_pgp\n{PGP_END}", ("canary_orphan_pgp",)),
        (
            f"{RSA_BEGIN}\ncanary_pem_wrong_end\n"
            f"{EC_END}",
            ("canary_pem_wrong_end",),
        ),
        (
            f"{PGP_BEGIN}\ncanary_outer\n"
            f"{PGP_BEGIN}\ncanary_inner\n"
            f"{PGP_END}\n{PGP_END}",
            ("canary_outer", "canary_inner"),
        ),
        (
            "TOKEN=canary_word_first canary_word_second",
            ("canary_word_first", "canary_word_second"),
        ),
        ("TOKEN==canary_double", ("canary_double",)),
        ("'PASSWORD' [:]= canary_separator", ("canary_separator",)),
        ("[info] !API_TOKEN=canary_attached,", ("canary_attached",)),
        ("PASSWORD=canary_punctuated;", ("canary_punctuated",)),
        ("TOKEN\u00a0=\u00a0canary_nbsp", ("canary_nbsp",)),
        ("Bearer\u2003canary_em_space", ("canary_em_space",)),
        ("TOKEN=canary_first API_KEY=canary_second", ("canary_first", "canary_second")),
        (
            'TOKEN="canary_overlap API_KEY=canary_embedded"',
            ("canary_overlap", "canary_embedded"),
        ),
        ("TOKEN: |\n  canary_scalar", ("canary_scalar",)),
        (
            'TOKEN="canary_quoted_cont"\n  canary_continuation',
            ("canary_quoted_cont", "canary_continuation"),
        ),
        ("PASSWORD=canary_nonfinal\nundelimited-tail", ("canary_nonfinal",)),
        ("TOKEN=canary_control\x07", ("canary_control",)),
    ],
)
def test_omits_recognized_ambiguous_item(monkeypatch, source, canaries):
    canary = "otherwise-benign-on-omitted-item"
    items = (CONTROL, StateItem("untrusted", canary + "\n" + source))
    (messages,), replay = run_turn(monkeypatch, items)
    assert_absent((*canaries, canary), backend=[m.content for m in messages], replay=[replay])
    assert_state(messages, CONTROL)
    assert_replay(replay, messages)


def test_label_and_code_point_admission(monkeypatch):
    at_limit = StateItem("trusted", "é" * (64 * 1024))
    omitted = (
        StateItem("untrusted", at_limit.text + "oversized-canary"),
        StateItem("secret", "screen-only-canary"),
        StateItem("SECRET", "noncanonical-secret-canary"),
        StateItem("unknown", "unknown-label-canary"),
        StateItem("", "unlabelled-canary"),
    )
    (messages,), replay = run_turn(monkeypatch, (CONTROL, *omitted, at_limit))
    assert_state(messages, CONTROL, at_limit)
    assert_replay(replay, messages)


def test_clean_room_uses_disclosed_items_and_replays_latest_request(monkeypatch):
    snapshot = object()
    session = SimpleNamespace(snapshot=snapshot, degraded=False)
    assessments = []

    def authorize(source, *, origin, session, snapshot):
        assert snapshot is session.snapshot
        assessments.append((source, origin))
        return SimpleNamespace(
            assessment=confirm.Assessment(gate.Result("privileged", (), False)),
            terminal=None,
        )

    candidate = json.dumps(
        {"kind": "command", "command": "sudo echo fixture", "risk": "privileged"}
    )
    trusted = StateItem("trusted", "trusted-diagnostic\nAPI_KEY=<redacted>")
    untrusted = StateItem("untrusted", "untrusted-retry-control")
    inputs, replay = run_turn(
        monkeypatch,
        (
            CONTROL,
            StateItem("trusted", "trusted-diagnostic\nAPI_KEY=canary_retry_secret"),
            untrusted,
            StateItem("secret", "retry-screen-only"),
        ),
        responses=(candidate, NO_PROPOSAL),
        session=session,
        authority=authorize,
    )
    first, retry = inputs
    assert assessments == [("sudo echo fixture", "proposal")]
    assert_absent(
        ("canary_retry_secret", "retry-screen-only"),
        first=[m.content for m in first],
        retry=[m.content for m in retry],
        replay=[replay],
    )
    assert_absent(("untrusted-retry-control",), retry=[m.content for m in retry], replay=[replay])
    assert_state(first, CONTROL, trusted, untrusted)
    assert_state(retry, CONTROL, trusted)
    assert_replay(replay, retry)
