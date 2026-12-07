"""Disclosure at the REPL boundary and the separate environment producer policy."""

import json

import pytest

from nl_shell import prompts
from nl_shell.reader import StateItem
from test_turn_pipeline import Recorder, answer, assessment, command, session


def decoded_state(messages):
    state, _, _ = messages[-1].content.partition("\n")
    return json.loads(state.removeprefix("State="))


def assert_replay(out, messages):
    assert out.count("--- user ---") == 1
    assert prompts.render_input(messages) in out


def test_repl_admits_diagnostics_in_order_without_changing_provenance(monkeypatch):
    git = "fatal: not a git repository"
    traceback = (
        'Traceback (most recent call last):\n  File "/tmp/check.py", line 3, in <module>\n'
        "    run()\nValueError: bad input"
    )
    retained = [
        StateItem("trusted", "Last command exit status: 37"),
        StateItem("untrusted", "café: harmless diagnostic"),
        StateItem("local-reference", "/tmp/build/main.c:12:3: error: expected expression"),
        StateItem("untrusted", traceback),
        StateItem("trusted", git),
        StateItem("untrusted", git),
        StateItem("untrusted", "clang: warning: header not found"),
        StateItem("untrusted", "build.c:7: note: result ignored"),
        StateItem("local-reference", "See /tmp/build/output for details"),
        StateItem("untrusted", "Diagnostic\tfrom cafe\u0301"),
        StateItem("untrusted", "é" * 65_536),
    ]
    assert len(retained[-1].text) == 65_536
    state = retained.copy()
    state[5] = StateItem("untrusted", "\x1b[31mfatal\x1b[0m: not a git repository")
    state[6] = StateItem("untrusted", "\x1b[38:2::255:0:0mclang: warning:\x1b[m header not found")
    stub, out = session(
        monkeypatch, Recorder(), ["@explain the last run", ":context"],
        decisions={}, responses=[answer("refuse")], state=state,
    )
    assert len(stub.inputs) == 1
    assert decoded_state(stub.inputs[0]) == [
        {"label": item.label, "text": item.text} for item in retained
    ]
    assert "harmless diagnostic" in out and "expected expression" in out
    assert "ValueError: bad input" in out and "fatal: not a git repository" in out
    assert "\\u001b" not in out
    assert_replay(out, stub.inputs[0])


def armor_fence(edge, kind):
    fence = "-" * 5
    return f"{fence}{edge} {kind} KEY{fence}"


NEGATIVE_TEXT = [
    ("Compiler note: FOO=CANARY-ASSIGN", "CANARY-ASSIGN"),
    ('error: saw "x":"CANARY-QUOTE"', "CANARY-QUOTE"),
    ("/tmp/KEY=CANARY-SLASH", "CANARY-SLASH"),
    ("--token=CANARY-OPTION", "CANARY-OPTION"),
    ("metadata[0]=CANARY-INDEX", "CANARY-INDEX"),
    ("Diagnostic follows\nX-Trace: CANARY-HEADER", "CANARY-HEADER"),
    ("Authorization: Basic CANARY-AUTH", "CANARY-AUTH"),
    ("Bearer CANARY-BEARER", "CANARY-BEARER"),
    (
        f"{armor_fence('BEGIN', 'PRIVATE')}\nCANARY-ARMOUR\n{armor_fence('END', 'PRIVATE')}",
        "CANARY-ARMOUR",
    ),
    (f"{armor_fence('BEGIN', 'PRIVATE')}\nCANARY-TRUNC", "CANARY-TRUNC"),
    (f"{armor_fence('BEGIN', 'FIXTURE')}\nCANARY-UNKNOWN-ARMOUR", "CANARY-UNKNOWN-ARMOUR"),
    ("TOK\x1b[31mEN\x1b[0m=CANARY-SGR-SPLIT", "CANARY-SGR-SPLIT"),
    ("Diagnostic \u202eCANARY-BIDI", "CANARY-BIDI"),
    ("Diagnostic \x1b(BCANARY-ESC", "CANARY-ESC"),
    ("Diagnostic CANARY-INCOMPLETE-SGR \x1b[31", "CANARY-INCOMPLETE-SGR"),
    ("warning: changed [shade = CANARY-RENAMED-FIELD]", "CANARY-RENAMED-FIELD"),
    ("warning: changed [Build-Color: CANARY-RENAMED-HEADER]", "CANARY-RENAMED-HEADER"),
    ("Diagnostic \x1b[31?mCANARY-MALFORMED-SGR", "CANARY-MALFORMED-SGR"),
    ("Diagnostic \x1b[31:mCANARY-MALFORMED-SUBPARAM", "CANARY-MALFORMED-SUBPARAM"),
    ("Diagnostic \x9b31mCANARY-C1", "CANARY-C1"),
    ("Diagnostic field＝CANARY-COMPATIBILITY", "CANARY-COMPATIBILITY"),
    ("Bea\u034frer CANARY-INVISIBLE", "CANARY-INVISIBLE"),
]


@pytest.mark.parametrize(
    ("rejected", "canary"),
    [
        *(
            pytest.param(StateItem("untrusted", text), canary, id=canary)
            for text, canary in NEGATIVE_TEXT
        ),
        pytest.param(
            StateItem("untrusted", "CANARY-OVER-LIMIT".ljust(65_537, "é")),
            "CANARY-OVER-LIMIT", id="over-limit",
        ),
        pytest.param(
            StateItem("untrusted", "\x1b[0m" + "CANARY-BEFORE-STRIP".ljust(65_536, "é")),
            "CANARY-BEFORE-STRIP", id="over-limit-before-sgr-strip",
        ),
        pytest.param(StateItem("secret", "CANARY-SECRET"), "CANARY-SECRET", id="secret"),
        pytest.param(StateItem("unknown", "CANARY-UNKNOWN"), "CANARY-UNKNOWN", id="unknown"),
        pytest.param(StateItem("", "CANARY-UNLABELLED"), "CANARY-UNLABELLED", id="unlabelled"),
    ],
)
def test_repl_omits_whole_rejected_item_from_request_and_replay(monkeypatch, rejected, canary):
    sibling = "Sibling diagnostic stayed"
    stub, out = session(
        monkeypatch, Recorder(), ["@explain the last run", ":context"],
        decisions={}, responses=[answer("refuse")],
        state=(rejected, StateItem("local-reference", sibling)),
    )
    assert len(stub.inputs) == 1
    observed = decoded_state(stub.inputs[0]), canary in out
    assert observed == ([{"label": "local-reference", "text": sibling}], False)
    assert sibling in out
    assert_replay(out, stub.inputs[0])


def test_repl_privileged_retry_uses_only_admitted_clean_text_and_replays_retry(monkeypatch):
    original = "sudo echo original-only"
    stub, out = session(
        monkeypatch, Recorder(), ["@try the original", ":context"],
        decisions={original: assessment("privileged", "original-only")},
        responses=[command(original), answer("refuse")],
        state=(
            StateItem("trusted", "trusted-stays"),
            StateItem("trusted", "TOKEN=CANARY-RETRY"),
            StateItem("untrusted", "untrusted-first-only"),
        ),
    )
    clean = {"label": "trusted", "text": "trusted-stays"}
    assert len(stub.inputs) == 2
    assert (decoded_state(stub.inputs[0]), decoded_state(stub.inputs[1]), "CANARY-RETRY" in out) == (
        [clean, {"label": "untrusted", "text": "untrusted-first-only"}], [clean], False,
    )
    assert "trusted-stays" in out and "untrusted-first-only" not in out
    assert_replay(out, stub.inputs[1])


@pytest.mark.parametrize(
    ("name", "value", "admitted"),
    [
        ("LANG", "en_US.UTF-8@euro", True),
        ("TERM", "xterm-256color", True),
        ("TERM", "xterm@alt", False),
        *((name, "x", False) for name in ("lang", "HOME", "USER", "SHELL", "PWD", "OTHER")),
        *((name, value, True) for name in ("LANG", "TERM") for value in ("x", "x" * 64)),
        *(
            (name, value, False)
            for name in ("LANG", "TERM")
            for value in ("", "x" * 65, "-x", "x/alt", " x", "x ", "café", "x\n")
        ),
    ],
)
def test_environment_policy_is_exact_and_labels_admitted_entries_untrusted(name, value, admitted):
    from nl_shell.secret_filter import admit_environment

    item = admit_environment(name, value)
    if admitted:
        assert item is not None
        assert (item.name, item.value, item.label) == (name, value, "untrusted")
    else:
        assert item is None
