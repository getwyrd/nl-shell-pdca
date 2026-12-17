"""Immediate Bash text, exercised only as input to the public policy gate."""

import shlex
from pathlib import Path

import pytest

from nl_shell import gate

CLEAN = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"
DESCRIPTOR = "descriptor other than 0, 1 or 2"


def launch(text):
    return f"{CLEAN} -c {shlex.quote(text)}"


def script(text, form):
    if form == "heredoc":
        return f"{CLEAN} <<'SCRIPT'\n{text}\nSCRIPT"
    return f"{CLEAN} <<< {shlex.quote(text)}"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def classify(command, origin):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def ordinary(result):
    assert (result.cls, result.rejected) == ("mutating", False), result
    assert "not allowlisted" in result.reasons
    assert OPAQUE not in result.reasons


def opaque(result):
    assert result.cls in {"destructive", "privileged"}, result
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "command",
    ["true", CLEAN + " -c 'true'", launch(launch("true")), script("true", "heredoc"),
     script("true", "herestring")],
)
def test_literal_bash(command, origin):
    ordinary(classify(command, origin))


def test_immediate_eval(origin):
    result = classify(launch("eval true"), origin)
    assert (result.cls, result.rejected) == ("session-altering", False)
    assert {"session builtin", "not allowlisted"} <= set(result.reasons)
    assert OPAQUE not in result.reasons


def test_parse_verdict_survives(origin):
    direct = classify("true &&", origin)
    wrapped = classify(launch("true &&"), origin)
    prefix = "unparseable proposal:" if origin == "proposal" else "unparseable:"
    assert any(r.startswith(prefix) for r in direct.reasons)
    assert wrapped.cls == direct.cls
    assert set(wrapped.reasons) == set(direct.reasons)
    assert wrapped.rejected == (origin == "proposal")


def test_outer_descriptor_rejection(origin):
    result = classify(launch("true") + " 3>example", origin)
    assert result.rejected and any(DESCRIPTOR in r for r in result.reasons)
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    "command, reason",
    [
        (launch("sudo -S true"), "forbidden stdin option"),
        (launch("sudo true") + " <<< data", "forbidden stdin feed"),
        (launch("true; sudo true") + " <<< data", "forbidden stdin feed"),
        (launch("eval 'sudo -S true'"), "forbidden stdin option"),
        ("sudo " + launch("true --unreviewed"), "undeclared elevated option"),
        ("sudo -S " + launch("sudo -A true"), "forbidden askpass option"),
    ],
)
def test_elevation(command, reason, origin):
    result = classify(command, origin)
    assert result.cls == "privileged" and "requests elevation" in result.reasons
    assert result.rejected == (reason != "undeclared elevated option" or origin == "proposal")
    if result.rejected:
        assert reason in result.reasons
    assert OPAQUE not in result.reasons


def test_inherited_script(origin):
    payload = "echo ok 3>example"
    result = classify(launch(CLEAN) + " <<< " + shlex.quote(payload), origin)
    direct = classify(payload, origin)
    assert any(DESCRIPTOR in r for r in direct.reasons)
    assert result.rejected and set(direct.reasons) <= set(result.reasons)


def test_local_input_supersedes_literal(origin):
    ordinary(classify(launch(CLEAN + " <<< true") + " <<< 'echo ok 3>example'", origin))


@pytest.mark.parametrize(
    "child", [CLEAN + " < file", "cat; " + CLEAN, "for i in a b; do " + CLEAN + "; done"]
)
def test_unproven_input_never_replays_whole_stream(child, origin):
    result = classify(launch(child) + " <<< 'echo ok 3>example'", origin)
    opaque(result)
    assert not any(DESCRIPTOR in r for r in result.reasons)


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
@pytest.mark.parametrize("body", ["read -r word\ntrue", "cat\ntrue", "exec < file\ntrue", CLEAN])
def test_stdin_script_can_consume_or_replace_input(body, form, origin):
    opaque(classify(script(body, form), origin))


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
@pytest.mark.parametrize(
    "body",
    [
        ": > /dev/stdin\ntrue",
        ": >> /proc/self/fd/0\ntrue",
        ": 2>| maybe-a-link\ntrue",
        "> /dev/stdin\ntrue",
        "echo text >& /dev/stdin\ntrue",
        "echo text >&0\ntrue",
        "echo text 1<&0\ntrue",
        launch(": >/dev/stdin"),
        "eval ': >/dev/stdin'",
    ],
)
def test_stdin_script_output_may_modify_input(body, form, origin):
    opaque(classify(script(body, form), origin))


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
@pytest.mark.parametrize(
    "body",
    [
        "true\nfalse", "echo ok >/dev/null\n:", ": 2>&1; true",
        "read -r <<< local\ntrue", launch("true"), CLEAN + " <<< true",
    ],
)
def test_stdin_script_preserves_parser_input(body, form, origin):
    ordinary(classify(script(body, form), origin))


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
def test_redirect_order_on_launcher(form, origin):
    before = ">/dev/stdin " + CLEAN
    after = CLEAN + " {feed} >/dev/stdin"
    if form == "heredoc":
        safe = before + " <<'S'\ntrue\nS"
        changed = after.format(feed="<<'S'") + "\ntrue\nS"
    else:
        safe = before + " <<< true"
        changed = after.format(feed="<<< true")
    ordinary(classify(safe, origin))
    opaque(classify(changed, origin))


@pytest.mark.parametrize("form", ["heredoc", "herestring"])
def test_exact_inherited_bytes(form, origin, monkeypatch):
    from nl_shell.gate import parse

    sources = []
    real_walk = parse.walk

    def observe(source, *args, **kwargs):
        sources.append(source)
        return real_walk(source, *args, **kwargs)

    monkeypatch.setattr(parse, "walk", observe)
    body = "\n  true\n"
    child = launch(CLEAN)
    command = script(body, form).replace(CLEAN, child, 1)
    ordinary(classify(command, origin))
    assert sources == [command, CLEAN, body + "\n"]


def test_nested_policy_comes_from_selected_target(tmp_path, monkeypatch):
    from nl_shell import targets

    target = tmp_path / "alternate"
    target.mkdir()
    original = Path(__file__).parents[1] / "targets" / "ubuntu-26.04"
    manifest = (original / "target.toml").read_text()
    (target / "target.toml").write_text(manifest.replace('id = "ubuntu-26.04"', 'id = "alternate"'))
    policy = (original / "commands.toml").read_text()
    (target / "commands.toml").write_text(policy + """
[[command]]
names = ["site-operation"]
mode = "operands"
floor = "destructive"
reason = "selected target operation"
""")
    monkeypatch.setattr(targets, "TARGETS_ROOT", tmp_path)
    result = gate.classify(launch("site-operation"), target_id="alternate", origin="proposal")
    assert result.cls == "destructive" and not result.rejected
    assert "selected target operation" in result.reasons and OPAQUE not in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        "bash -c true", "BASH_ENV=f bash -c true", "bash -l -c true",
        "bash --login -c true", "bash -i -c true", "sh -c true", "dash -c true", "su -c true",
        *(f"{CLEAN} {opt} -c true" for opt in (
            "--login", "-i", "-O extglob", "-o posix", "--posix", "-n", "-r",
            "--rcfile startup", "--unknown",
        )),
        CLEAN.replace("/usr/bin/bash", "/usr/bin/rbash") + " -c true",
        CLEAN.replace("LC_MESSAGES=C", "LC_MESSAGES=C BASH_ENV=f") + " -c true",
        CLEAN.replace("/usr/bin/env", "/elsewhere/env") + " -c true",
        CLEAN.replace("/usr/bin/bash", "/elsewhere/bash") + " -c true",
        CLEAN + ' -c "$code"', CLEAN + " -c -l", CLEAN + " < script", CLEAN + " -c true extra",
        "eval true", launch("eval true false"), launch('eval "$code"'),
        launch("true; eval true"), launch("for i in a b; do eval true; done"),
    ],
)
def test_unproven_code_is_opaque(command, origin):
    result = classify(command, origin)
    opaque(result)
    if command.startswith("BASH_ENV=") and origin == "proposal":
        assert result.rejected and any(r.startswith("unparseable proposal:") for r in result.reasons)


def exhausted(result, detail):
    assert (result.cls, result.rejected) == ("privileged", True)
    assert result.reasons == ("could not class", detail)


def test_shared_walker_budget(origin, monkeypatch):
    from bashwalker import DEFAULT_LIMITS

    from nl_shell.gate import parse

    calls = []
    real_walk = parse.walk

    def observe(source, limits=DEFAULT_LIMITS):
        calls.append(limits.max_work)
        return real_walk(source, limits=limits)

    monkeypatch.setattr(parse, "walk", observe)
    one = launch(";".join([":"] * 679))
    ordinary(classify(one, origin))
    calls.clear()
    exhausted(classify(f"{one}; {one}", origin), "work budget exceeded")
    assert calls == [4096, 4075, 2037]
    fitting = launch(";".join([":"] * 678))
    ordinary(classify(f"{fitting}; {fitting}", origin))


def test_shared_command_budget(origin):
    one = launch("env -i " * 128 + "true")
    ordinary(classify(one, origin))
    exhausted(classify(f"{one}; {one}", origin), "command work budget exhausted")
    fitting = launch("env -i " * 125 + "true")
    ordinary(classify(f"{fitting}; {fitting}", origin))
