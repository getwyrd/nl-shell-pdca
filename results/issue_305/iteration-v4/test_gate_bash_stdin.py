"""Public classifier decisions for the reviewed Ubuntu Bash stdin launcher."""

import shlex

import pytest

from nl_shell import gate

LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"
OPAQUE = "runs code the gate cannot read"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def classify(command, origin):
    return gate.classify(command, target_id="ubuntu-26.04", origin=origin)


def here(script):
    return f"{LAUNCHER} <<< {shlex.quote(script)}"


@pytest.mark.parametrize("feed", ["<<< 'true'", "<<'EOF'\ntrue\nEOF", '<<"EOF"\ntrue\nEOF'])
def test_literal_true(feed, origin):
    direct = classify("true", origin)
    assert (direct.cls, direct.rejected, direct.reasons) == (
        "mutating", False, ("not allowlisted",)
    )
    assert classify(f"{LAUNCHER} {feed}", origin) == direct


@pytest.mark.parametrize(
    ("feed", "effective"),
    [
        ("<<< 'true' <<< 'export SUDO_PROMPT=x'", "export SUDO_PROMPT=x"),
        ("<<< 'export SUDO_PROMPT=x' <<< 'true'", "true"),
        ("<<'EOF'\ntrue\nexport SUDO_ASKPASS=x\nEOF", "true\nexport SUDO_ASKPASS=x"),
        ("<<< 'export PATH=/tmp; false; :'", "export PATH=/tmp; false; :"),
    ],
)
def test_effective_script(feed, effective, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    direct = classify(effective, origin)
    assert (result.cls, result.rejected) == (direct.cls, direct.rejected)
    assert set(result.reasons) == {*direct.reasons, "not allowlisted"}
    if "SUDO_" in effective:
        assert result.rejected
        assert any("assignment to SUDO_" in reason for reason in result.reasons)


@pytest.mark.parametrize(
    "feed",
    [
        '<<< "$x"',
        "<<EOF\n$x\nEOF",
        "<<EOF\ntrue\nEOF",
        "<<< 'true' <file",
        "<<< 'true' 1>&0",
        "<<< 'true' 0<&-",
        "-s arg <<< 'true'",
        "-c 'true' <<< 'true'",
    ],
)
def test_unproven_feed_or_launcher(feed, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        f"echo true | {LAUNCHER}",
        "bash --noprofile --norc <<< 'true'",
        f"PATH=. {LAUNCHER} <<< 'true'",
        f"f() {{ :; }}; {LAUNCHER} <<< 'true'",
    ],
)
def test_unproven_context(command, origin):
    result = classify(command, origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "script",
    [
        "read x; true",
        "trap ':' EXIT; true",
        "env -i cat",
        "env true",
        "export -f x",
        "export PATH=/tmp; env -i true",
        "true; env -i true",
        "env -i true # x",
        "env -i true",
        "env -i /usr/bin/true",
        "/usr/bin/env -i true",
        "/usr/bin/env -i env -i /usr/bin/true",
        "/bin/env -i /usr/bin/true",
        "/usr/bin/env --ignore-environment /usr/bin/true",
        "/usr/bin/env -i /usr/bin/true # x",
        "true; /usr/bin/env -i /usr/bin/true",
        "/usr/bin/env -i /usr/bin/true\ntrue",
        "case x in x) /usr/bin/env -i /usr/bin/true;; esac",
        "export LC_ALL=C; true",
        "export LC_CTYPE=en_US.UTF-8\ntrue",
        "export LANG=C; true",
        "LC_ALL=C true",
        "true <file",
        "true 1>&0",
        "true | true",
        "true &",
        "true; # true",
        "for x in a; do true; done",
        "f() { true; }; f",
        "true $(read x)",
        "export SUDO_PROMPT=$x",
        "export PATH=x LANG=C; true",
    ],
)
def test_unproven_stream_is_opaque(script, origin):
    result = classify(here(script), origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    ("feed", "features"),
    [
        (r"<<\EOF" + "\ntrue\nEOF", ["here-doc delimiter is not a plain or fully quoted word"]),
        (
            "<<E'O'F\ntrue\nEOF",
            [
                "syntax error",
                "here-doc delimiter is not a plain or fully quoted word",
                "here-doc the parser did not place",
            ],
        ),
        ("<<-'EOF'\n\ttrue\nEOF", ["here-doc with <<-"]),
    ],
)
def test_untrusted_delimiter_preserves_parse_verdict(feed, features, origin):
    result = classify(f"{LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("destructive", origin == "proposal")
    prefix = "unparseable proposal" if origin == "proposal" else "unparseable"
    assert OPAQUE in result.reasons
    for feature in features:
        assert f"{prefix}: {feature}" in result.reasons


def test_descriptor_rejection_survives(origin):
    result = classify(f"{LAUNCHER} <<< 'true' 0<&3", origin)
    assert (result.cls, result.rejected) == ("destructive", True)
    assert OPAQUE in result.reasons
    assert any("duplicates a descriptor other than 0, 1 or 2" in r for r in result.reasons)


@pytest.mark.parametrize("feed", ["<<< 'true'", '<<< "$x"'])
def test_elevated_feed_is_rejected(feed, origin):
    result = classify(f"sudo {LAUNCHER} {feed}", origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "forbidden stdin feed" in result.reasons
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    ("script", "reason"),
    [("sudo -S true", "forbidden stdin option"), ("true >/dev/fd/3", "redirection rejected")],
)
def test_independent_rejection_in_uncertain_script(script, reason, origin):
    result = classify(here(script), origin)
    assert result.rejected
    assert OPAQUE in result.reasons
    assert any(reason in r for r in result.reasons)


def test_outer_label_retains_nested_rejection():
    result = gate.classify(
        here("export SUDO_PROMPT=x"), target_id="ubuntu-26.04", origin="proposal", label="privileged"
    )
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "model labelled it privileged" in result.reasons
    assert "assignment to SUDO_PROMPT is rejected" in result.reasons
    assert OPAQUE not in result.reasons


@pytest.mark.parametrize(
    ("script", "reason"),
    [
        pytest.param("; ".join([":"] * 679), "work budget exceeded", id="walker"),
        pytest.param(
            "/usr/bin/env -i " * 128 + "/usr/bin/true",
            "command work budget exhausted",
            id="command",
        ),
    ],
)
def test_mixed_scripts_share_allowance(script, reason, origin):
    string = f"{LAUNCHER} -c {shlex.quote(script)}"
    stdin = here(script)
    direct = classify("true", origin)
    assert classify(string, origin) == classify(stdin, origin) == direct
    for pair in (f"{string}; {stdin}", f"{stdin}; {string}"):
        result = classify(pair, origin)
        assert (result.cls, result.rejected) == ("privileged", True)
        assert result.reasons == ("could not class", reason)


def test_default_path_does_not_certify_an_env_chain(origin):
    script = "env -i " * 128 + "true"
    string = f"{LAUNCHER} -c {shlex.quote(script)}"
    assert classify(string, origin) == classify("true", origin)
    result = classify(here(script), origin)
    assert (result.cls, result.rejected) == ("destructive", False)
    assert OPAQUE in result.reasons
    pair = classify(f"{string}; {here(script)}", origin)
    assert (pair.cls, pair.rejected) == ("privileged", True)
    assert pair.reasons == ("could not class", "command work budget exhausted")


# --- The feed that holds a script is the stdin of its commands (§4.1, inherited feeds) ---

FEED = "forbidden stdin feed"
ELEVATES = "requests elevation"


def string(command):
    return f"{LAUNCHER} -c {shlex.quote(command)}"


def assert_refused(command, origin, *reasons):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {FEED, *reasons} <= set(result.reasons)
    return result


def assert_no_refusal(command, origin, cls, rejected):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == (cls, rejected)
    assert FEED not in result.reasons
    return result


@pytest.mark.parametrize(
    "script",
    [
        "sudo ls",
        "doas ls",
        "pkexec ls",
        "true; sudo ls",
        "sudo ls | cat",
        "(sudo ls)",
        "if true; then sudo ls; fi",
        "echo $(sudo ls)",
        "sudo ls <&0",
        "exec sudo ls",
        # The walker does not know their stdin, and bash passes the feed on.
        "exec 2>/dev/null; sudo ls",
        "$x ls",
        "eval sudo ls",
        "source f; sudo ls",
        "f() { sudo ls; }; f",
        "sudo ls | cat &",
        "{ sudo ls; } <&0",
        "sudo ls 0<&0-",
        "echo $((x)); sudo ls",
        # The feed by name.
        "sudo ls </dev/stdin",
        "sudo ls </dev//stdin",
        "sudo ls </dev/./stdin",
        "sudo ls <//dev/stdin",
        "sudo ls <stdin",  # with the cwd at /dev
        "sudo ls </dev/null </dev/stdin",
        "sudo ls </dev/fd/0",
        "sudo ls </tmp/../dev/stdin",
        "sudo ls 2>/dev/null",
        # Wrappers that pass it on.
        "env sudo ls",
        "nohup sudo ls",
        "setsid sudo ls",
        "flock f sudo ls",
        "xargs -a f sudo ls",
        "xargs -a - -a f sudo ls",
        r"find . -exec sudo ls \;",
        "systemd-run --pipe sudo ls",
        "systemd-run --pty sudo ls",
        "systemd-run --scope sudo ls",
        "systemd-run -t sudo ls",
        "systemd-run --shell sudo ls",  # short for --pty and more
        "run0 sudo ls",
        "busybox xargs sudo ls",  # its own applet, which passes stdin on
        # A name that may be data proves nothing.
        "flock bash sudo ls",
        "flock /bin/sh sudo ls",
        "flock xargs sudo ls",
        r"flock find . -ok sudo ls \;",
        "ionice systemd-run xargs sudo ls",
        "strace -o sh sudo ls",
        # Nor does a wrapper whose words are not all known.
        "xargs $o sudo ls",
        r"xargs -I \  -a f sudo ls",  # the walk hides the argument " "
        r"exec -a \  sudo which sudo",
        r"find . -name \  -exec strace -o -ok sudo ls \;",
        "xargs <<<$ -a f sudo ls",  # the walk takes `-a` into the redirect
        "xargs --arg-f=f env $x ls",
        r"find $x -ok sudo ls \;",
        r"find $x -ok env $y ls \;",
        r"find . -name $x -ok sudo ls \;",  # x='a -exec strace -o'
        r"find . -newermt x -ok sudo ls \;",  # the row does not declare it
        r"find . -ok echo $x sudo ls \;",
        r"find . -ok echo $x \; -ok sudo ls \;",
        r"find . -exec echo $x sudo ls \;",
        r"setsid find . -ok true \; -exec sudo ls \;",
        "systemd-run --pip sudo ls",
        "systemd-run $o sudo ls",
        "nice -n $x which sudo",
        # Text read inside the script.
        string("sudo ls"),
        string(string("sudo ls")),
        here("sudo ls"),
        "env -S 'sudo ls'",
        "sh -c '$0 ls' sudo",
        # Accepted false positives.
        "sudo ls &",
        "{ sudo ls; } </dev/null",
        "{ sudo ls <&0; } </dev/null",
        "exec </dev/null; sudo ls",
        "sudo ls <&2",
        "sh -c '$0 ls </dev/null' sudo",
        "setsid -w xargs sudo ls",
        "ionice xargs sudo ls",
    ],
)
def test_script_feed_reaches_elevation(script, origin):
    result = assert_refused(here(script), origin, ELEVATES, OPAQUE)
    # It only adds: what the script shows without the feed stays.
    assert set(classify(script, origin).reasons) <= set(result.reasons)


@pytest.mark.parametrize(
    "command",
    [
        f"{LAUNCHER} <<'EOF'\nsudo ls\nEOF",
        string(here("sudo ls")),
        string("export LD_PRELOAD=/x; " + here("which sudo")),  # `env` may run other code
        # Partly readable command text, whatever the feed.
        "echo y | bash -c 'sudo ls $x'",
        "bash -c 'sudo ls $x' <<< y",
        "bash -c 'sudo ls $x' <<< \"$y\"",
        "bash -c 'sudo ls $x' <<EOF\n$y\nEOF",
        "echo y | bash -c 'which sudo vim $x'",  # that shell can inherit a function
        "PATH=/tmp bash -c 'xargs sudo ls $x' <<< y",
        "bash -c 'env -u PATH xargs sudo ls $x' <<< y",
        "/tmp/bash -c 'xargs sudo ls $x' <<< y",
    ],
)
def test_feed_of_another_shell_reaches_elevation(command, origin):
    assert_refused(command, origin, ELEVATES)


@pytest.mark.parametrize(
    "text",
    [
        "sudo rm -- -f $x",
        "sudo -- -S $x",
        "flock -- -f sudo ls $x",
        "flock bash sudo ls $x",
        "su root $x",
    ],
)
def test_feed_refusal_ignores_the_limits_of_partial_evidence(text, origin):
    command = f"bash -c '{text}'"
    without = assert_no_refusal(command, origin, "destructive", False)
    result = assert_refused(f"{command} <<< y", origin, OPAQUE)
    assert set(result.reasons) == {*without.reasons, FEED}


@pytest.mark.parametrize(
    "script",
    [
        # A name that is data only to a reviewed command.
        "setsid which sudo",
        "man -P sudo ls",
        r"setsid find . -exec which sudo \;",
        "man <<<$ -P sudo <&2",
        "man $x sudo",
        "cat sudo",
        "echo sudo; sudo ls",
        "machinectl shell h which sudo",
        # The script may change what the name finds or loads.
        "echo() { sudo ls; }; echo sudo",
        "which() { :; }; which sudo",
        "xargs() { :; }; xargs sudo ls",
        "PATH=/tmp; echo sudo",
        "PATH=/tmp; xargs sudo ls",
        "A=1 which sudo",
        "env A=1 which sudo",
        "env -i which sudo",
        "env PATH=/tmp which sudo",
        "env LD_PRELOAD=/x which sudo",
        "env LD_PRELOAD=/x xargs sudo ls",
        "env -f vars xargs sudo ls",
        "systemd-run --pipe -E LD_PRELOAD=/x which sudo",
        "hash -p /tmp/x which; which sudo",
        "hash -p /tmp/x xargs; xargs sudo ls",
        "source f; which sudo",
        "export LD_PRELOAD=/x; which sudo",
        "export LD_PRELOAD=/x; xargs sudo ls",
        "/tmp/which sudo",
        "/tmp/xargs sudo ls",
    ],
)
def test_unproven_name_is_refused(script, origin):
    result = assert_refused(here(script), origin, ELEVATES)
    assert set(classify(script, origin).reasons) <= set(result.reasons)


@pytest.mark.parametrize(
    "script",
    [
        "sudo ls </dev/null",
        "sudo ls </tmp/f",
        "sudo ls <&-",
        "sudo ls <& -",
        "sudo ls <&0 </dev/null",
        "sudo ls </dev/null <&0",
        "exec 2>/dev/null; sudo ls </dev/null",
        "sudo ls </dev/null &",
        string("sudo ls </dev/null"),
        r"find . -ok sudo ls \;",
        "systemd-run sudo ls",
        # Not recipients: they matter only for the stdin of their command.
        "systemd-run ls",
        "systemd-run --pipe ls",
        "run0 ls",
    ],
)
def test_replaced_stdin_may_be_confirmed(script, origin):
    result = assert_no_refusal(here(script), origin, "privileged", False)
    assert {ELEVATES, OPAQUE} <= set(result.reasons)


@pytest.mark.parametrize(
    "script",
    [
        "$x ls </dev/null",
        "eval sudo ls </dev/null",
        "xargs sudo ls",
        "xargs -a - sudo ls",
        "xargs -I {} sudo mv {} /x",
        r"find . -exec echo {} \; -ok sudo mv {} /x \;",
        "env A=1 xargs sudo ls",
        "env -S 'xargs sudo ls'",
        "env -S xargs sudo ls",
        "if xargs sudo ls; then true; fi",
        "setsid xargs sudo ls",
        r"setsid find . -ok sudo ls \;",
        "which sudo",
        "/usr/bin/which sudo",
        "man sudo",
        "man 8 sudo",
        "apt install sudo",
        "apt-get install -y sudo",
        "dpkg -l sudo",
        "echo sudo",
        "echo $(date) sudo",
        "printf %s sudo",
        "type sudo",
        "grep -r sudo /etc",
        "ls -l /usr/bin/sudo",
        "[ -x /usr/bin/sudo ] && true",
        "if which sudo; then true; fi",
        "env which sudo",
        "timeout 5 which sudo",
        "x=1; env which sudo",
        "systemd-run --pipe which sudo",
        r"find . -exec which sudo \;",
        "exec 2>/dev/null; which sudo",
        "cd /tmp; which sudo",
        string("which sudo"),
    ],
)
def test_name_or_wrapper_keeps_its_verdict(script, origin):
    # A proposal is refused for the possible elevation, as before.
    result = assert_no_refusal(here(script), origin, "privileged", origin == "proposal")
    assert {ELEVATES, OPAQUE} <= set(result.reasons)


@pytest.mark.parametrize(
    ("command", "cls", "refuses_proposal"),
    [
        ("sudo ls", "privileged", False),
        ("sudo ls &", "privileged", False),
        ("exec 2>/dev/null; sudo ls", "privileged", False),
        (string("sudo ls"), "privileged", False),
        ("bash -c 'sudo ls $x'", "privileged", True),
        ("bash -c 'sudo ls $x' </tmp/f", "privileged", True),
        ("bash -c 'xargs sudo ls $x' <<< y", "privileged", True),
        # In expanding text only a completed option counts.
        ('bash -c "sudo ls $x" <<< y', "destructive", False),
        (here("exec 2>/dev/null; true"), "destructive", False),
    ],
)
def test_no_feed_or_no_elevation(command, cls, refuses_proposal, origin):
    assert_no_refusal(command, origin, cls, refuses_proposal and origin == "proposal")


@pytest.mark.parametrize(
    "command",
    [
        here("echo x | sudo ls"),
        here("sudo ls <<< y"),
        "sudo ls <<< y",
        "which sudo <<< y",
        "flock bash sudo ls <<< y",
        "setsid xargs sudo ls <<< y",
        "$x ls <<< y",
    ],
)
def test_own_feed_stays_refused(command, origin):
    assert_refused(command, origin, ELEVATES)


@pytest.mark.parametrize("script", ["su", "sudo su", "sudo bash"])
def test_fed_shell_still_opens_a_shell(script, origin):
    assert_refused(here(script), origin, "opens a shell", ELEVATES, OPAQUE)


@pytest.mark.parametrize(
    "command",
    [
        string("sudo ls") + " <<< x",
        "echo x | " + string("sudo ls"),
        here(string("sudo ls") + " </dev/null"),
        here("exec 2>/dev/null; " + string("sudo ls")),
        here(string("true")),
    ],
)
def test_inner_launcher_is_read_only_with_plain_stdin(command, origin):
    result = assert_no_refusal(command, origin, "destructive", False)
    assert OPAQUE in result.reasons
    assert ELEVATES not in result.reasons


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('starts_next_word = ["setsid"]', ""),
        ('starts_next_word = ["setsid"]', 'starts_next_word = ["env"]'),
        ('data_without_options = ["man"]', "data_without_options = true"),
        ('passes_stdin = ["--pipe"', 'passes_stdin = ["--undeclared"'),
        ('null_stdin_actions = ["-ok"', 'null_stdin_actions = ["-print"'),
        ("applets = true", "applets = false"),
    ],
)
def test_invalid_feed_facts_fail_closed(old, new, tmp_path, monkeypatch):
    from nl_shell import targets

    source = targets.TARGETS_ROOT / "ubuntu-26.04"
    folder = tmp_path / "ubuntu-26.04"
    folder.mkdir()
    (folder / "target.toml").write_bytes((source / "target.toml").read_bytes())
    policy = (source / "commands.toml").read_text()
    assert policy.count(old) == 1
    (folder / "commands.toml").write_text(policy.replace(old, new))
    monkeypatch.setattr(targets, "TARGETS_ROOT", tmp_path)
    result = classify("true", "typed")
    assert (result.cls, result.rejected) == ("privileged", True)
    assert "could not class" in result.reasons
