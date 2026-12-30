"""Programs that open a shell, or queue shell text, when they get no command of their own (#339).

The shell reads its script from stdin, so the policy gate judges that text as code (policy-gate/v1
§4.1, *Opened shells*). Every sample is inert text for the classifier.
"""

import tomllib
from pathlib import Path

import pytest

TARGET = "ubuntu-26.04"
FOLDER = Path(__file__).resolve().parents[1] / "targets" / TARGET
OPAQUE = "runs code the gate cannot read"
UNKNOWN = "not allowlisted"
ELEVATES = "requests elevation"
FEED = "forbidden stdin feed"
SHELL = "opens a shell"
REMOVAL = "recursive removal"
UNDECLARED = "undeclared elevated option"
LAUNCHER = "/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc"


@pytest.fixture(params=["typed", "proposal"])
def origin(request):
    return request.param


def classify(command, origin):
    from nl_shell import gate

    result = gate.classify(command, origin=origin, target_id=TARGET)
    assert gate.COULD_NOT_CLASS not in result.reasons
    return result


def shown(command, origin):
    result = classify(command, origin)
    return result.cls, result.rejected, set(result.reasons)


# --- must be raised ---------------------------------------------------------------

ELEVATING = [
    "unshare <<<'sudo -i'",
    "unshare -r <<<'sudo -S true'",
    "chroot / <<<'sudo -i'",
    "chroot --userspec=x / <<<'sudo -i'",
    "at now <<<'sudo rm -rf /'",
    "batch <<<'sudo -i'",
    "setarch x86_64 <<<'sudo -i'",
    "linux64 <<<'sudo -i'",
    "nsenter -t 1 -m <<<'sudo -i'",
    "script <<<'sudo -i'",
    "script logfile <<<'sudo ls'",
    "script -q /dev/null <<<'sudo ls'",
]


@pytest.mark.parametrize("command", ELEVATING)
def test_the_text_gives_the_class(command, origin):
    result = classify(command, origin)
    assert result.cls == "privileged"
    assert {OPAQUE, ELEVATES} <= set(result.reasons)


@pytest.mark.parametrize("command", ELEVATING)
def test_the_feed_gives_the_rejection(command, origin):
    result = classify(command, origin)
    assert result.rejected
    assert FEED in result.reasons


def test_the_queued_text_shows_more_than_elevation(origin):
    assert REMOVAL in classify("at now <<<'sudo rm -rf /'", origin).reasons


@pytest.mark.parametrize(
    "command",
    [
        # A value of an option, an option after the operand, and a short group.
        "unshare -R /srv <<<'sudo -i'",
        "unshare -mrw /srv <<<'sudo -i'",
        "chroot / --userspec=0:0 <<<'sudo -i'",
        "chroot / -- <<<'sudo -i'",
        "setarch -R <<<'sudo -i'",
        "setarch x86_64 -R <<<'sudo -i'",
        "at now -q b <<<'sudo -i'",
        "script log -q <<<'sudo -i'",
        # An option that the target does not know, or that is short for one, proves no command.
        "unshare --roo ls <<<'sudo -i'",
        # Nor does a word that can be an option or nothing.
        "unshare $x ls <<<'sudo -i'",
        'chroot "$x" ls <<<\'sudo -i\'',
        "unshare {-r,-R} ls <<<'sudo -i'",
        # The last mode of `at` counts.
        "at -l -b now <<<'sudo -i'",
        "at -lb now <<<'sudo -i'",
        # The job file is, or may be, stdin itself. The last `-f` counts.
        "at -f /dev/stdin now <<<'sudo -i'",
        "at -f job -f /dev/fd/0 now <<<'sudo -i'",
        "at -f stdin now <<<'sudo -i'",
        "at -f job $x now <<<'sudo -i'",
        'at -f "$job" now <<<\'sudo -i\'',
        # Through a wrapper, a path or another opener.
        "/usr/bin/unshare <<<'sudo -i'",
        "env -u X unshare <<<'sudo -i'",
        "env -S 'unshare -r' <<<'sudo -i'",
        "unshare -r chroot / <<<'sudo -i'",
        "setarch -R x86_64 <<<'sudo -i'",
        r"find . -exec unshare \; <<<'sudo -i'",
        # Other spellings of the feed.
        "unshare <<'E'\nsudo -i\nE",
        "unshare <<E\nsudo -i\nE",
        "at now <<<'sudo -i' >/dev/null 2>&1",
        "unshare <<<'sudo -i' </dev/stdin",
        "unshare <<<'unshare <<<\"sudo -i\"'",
        # What the calling shell defines does not switch the reading off.
        "f() { :; }; unshare <<<'sudo -i'",
        # The review list.
        "runuser <<<'sudo -i'",
        "runuser - root <<<'sudo -i'",
        "runuser root $x <<<'sudo -i'",
        "runuser -u root $x <<<'sudo -i'",
        "runuser -u root unshare <<<'sudo -i'",
        "fakeroot -u <<<'sudo -i'",
        "fakeroot-sysv <<<'sudo -i'",
        "fakeroot-tcp <<<'sudo -i'",
        "gnuchroot / <<<'sudo -i'",
        "capsh -- <<<'sudo -i'",
        "capsh --print -+ <<<'sudo -i'",
    ],
)
def test_other_ways_to_the_same_shell(command, origin):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", True)
    assert {OPAQUE, ELEVATES, FEED} <= set(result.reasons)


@pytest.mark.parametrize(
    ("command", "more"),
    [
        ("unshare <<<'rm -rf ~'", {REMOVAL}),
        ("unshare <<<'ls'", set()),
        ("at now <<<'make > log'", {"output redirection: > log"}),
        ("runuser <<<'ls'", set()),
        ("fakeroot-tcp <<<'rm -rf ~'", {REMOVAL}),
    ],
)
def test_text_that_does_not_elevate(command, more, origin):
    assert shown(command, origin) == ("destructive", False, {UNKNOWN, OPAQUE} | more)


@pytest.mark.parametrize(
    "command",
    [
        "echo 'rm -rf ~' | unshare",
        "echo 'rm -rf ~' | unshare -r",
        "echo 'sudo rm -rf /' | at now",
        "unshare </etc/hostname",
        'unshare <<<"$x"',
        "at -f job now",
        "at now -f job",
        "unshare at -f job now",
        'at -f "$job" now',
        # The file is the job, so the text on stdin goes nowhere.
        "at -f /dev/null now <<<'sudo ls'",
        "at -f job now <<<'sudo ls'",
        "at now -fjob <<<'make > log'",
        "at -f /dev/stdin -f job now <<<'sudo ls'",
        "unshare at -f job now <<<'sudo ls'",
        # Text or arguments for the shell, which can open another one.
        "runuser -c bash",
        "runuser -c bash <<<'sudo -i'",
        "runuser --command=bash bob <<<'sudo -i'",
        "runuser --session-command bash <<<'sudo -i'",
        "runuser bob x.sh",
        "runuser - bob x.sh <<<'sudo -i'",
        "unshare -r runuser -c bash <<<'sudo -i'",
        "unshare -r runuser -c 'rm -rf ~'",
        "unshare -r script -c 'rm -rf ~'",
        "runuser -u bob -- bash <<<'sudo -i'",
        "echo 'sudo -i' | unshare </dev/stdin",
        "unshare <<<'sudo -i' </etc/hostname",
        # The program that `xargs` starts does not get the feed.
        "xargs unshare <<<'sudo -i'",
        # The verdict of the shell that is the command.
        "unshare --fork bash <<<'ls'",
        "unshare --fork bash <<<'sudo -i'",
        "capsh -- -c ls",
    ],
)
def test_script_that_the_gate_cannot_read(command, origin):
    assert shown(command, origin) == ("destructive", False, {UNKNOWN, OPAQUE})


CODE = "'rm -rf ~'"


@pytest.mark.parametrize("word", ["literal", '"$v"', "$v", '"$(f)"'])
@pytest.mark.parametrize(
    ("command", "literal"),
    [
        # Text, a job file or arguments for the shell.
        (f"runuser @ -c {CODE}", "bob"),
        (f"runuser -l @ -c {CODE}", "bob"),
        (f"runuser -g @ bob --session-command {CODE}", "wheel"),
        ("runuser @ x.sh", "bob"),
        (f"unshare -r runuser @ -c {CODE}", "bob"),
        ("at -q @ -f job now", "b"),
        ("at @ -f job", "now"),
        ("batch -q @ -fjob", "b"),
        # A shell as the command.
        (f"chroot @ bash -c {CODE}", "/mnt"),
        (f"chroot @ --userspec 0 /mnt bash -c {CODE}", "--skip-chdir"),
        (f"chroot --userspec @ /mnt bash -c {CODE}", "0"),
        (f"nsenter -t @ -m bash -c {CODE}", "1"),
        ("nsenter -t @ -m env -u X sh x.sh", "1"),
        (f"unshare -w @ bash -c {CODE}", "/srv"),
        (f"unshare -w @ chroot @ sh -c {CODE}", "/srv"),
        (f"setarch @ -R bash -c {CODE}", "x86_64"),
        (f"fakeroot -l @ bash -c {CODE}", "lib"),
        (f"capsh --user=@ -- -c {CODE}", "bob"),
        (f"runuser -u @ -- bash -c {CODE}", "bob"),
        # The command word itself, and one behind a wrapper.
        (f"unshare @ -c {CODE}", "bash"),
        (f"chroot /mnt @ -c {CODE}", "bash"),
        (f"runuser -u bob -- @ -c {CODE}", "bash"),
        (f"unshare env @ -c {CODE}", "bash"),
        (f"unshare timeout @ bash -c {CODE}", "5"),
    ],
)
def test_a_word_the_gate_cannot_read_hides_no_code(command, literal, word, origin):
    """At the terminal. The literal spelling has the floor, so any other needs it too."""
    result = classify(command.replace("@", literal if word == "literal" else word), origin)
    assert result.cls in {"destructive", "privileged"}
    assert OPAQUE in result.reasons


@pytest.mark.parametrize(
    "command",
    [
        # A word that is not literal can be an option that takes the next word, or no word.
        f'unshare "$o" /srv bash -c {CODE}',
        f'chroot "$o" /mnt bash -c {CODE}',
        f"nsenter -t $p /srv bash -c {CODE}",
        f"unshare $x bash -c {CODE}",
        "runuser bob $x",
        # A word that is literal in part, or a path below `~`.
        f'chroot "/srv/$d" bash -c {CODE}',
        f"unshare -w ~/x bash -c {CODE}",
        f"unshare ~/bin/bash -c {CODE}",
        # An option that the target does not list can be a listed one cut short.
        f"unshare --roo /srv bash -c {CODE}",
        f"unshare --for --moun bash -c {CODE}",
        f"unshare --roo /srv --for bash -c {CODE}",
        f"chroot --users 0 /mnt bash -c {CODE}",
        f'chroot "$o" --users 0 /mnt bash -c {CODE}',
        f"runuser bob --comm={CODE}",
        f"runuser -u bob --gro wheel -- bash -c {CODE}",
        # An option whose end is not literal.
        'runuser bob --command="rm -rf $d"',
        'at now -f"$job"',
        f'nsenter --target="$p" bash -c {CODE}',
        f"nsenter -t$p bash -c {CODE}",
        # Bash makes the words of a brace list first.
        "runuser bob {-c,'rm -rf ~'}",
        "at {-f,job} now",
        "chroot {/,bash,-c,ls}",
        # A split string that hides the shell.
        "unshare env -S 'bash -c ls'",
        "f() { :; }; unshare env -S 'bash -c ls'",
    ],
)
def test_words_that_can_move_show_the_code(command, origin):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("destructive", False)
    assert OPAQUE in result.reasons


def test_the_opened_shell_may_find_other_programs(origin):
    """Only the clean launcher clears functions and `PATH`, so only there is a name data."""
    assert not classify("L <<<'which sudo'".replace("L", LAUNCHER), "typed").rejected
    assert FEED in classify("unshare <<<'which sudo'", origin).reasons
    # A redirect of the command proves another stdin in every shell.
    assert not classify("unshare <<<'sudo ls </dev/null'", "typed").rejected


@pytest.mark.parametrize(
    ("command", "rejected"),
    [
        ("unshare -r <<<'echo x > f'", False),
        ("setarch x86_64 <<<'echo x > f'", False),
        ("unshare -w /dev <<<'echo x > sda'", True),
        ("chroot / <<<'echo x > dev/sda'", True),
        ("chroot / unshare <<<'echo x > dev/sda'", True),
    ],
)
def test_relative_targets_in_a_moved_shell(command, rejected, origin):
    assert classify(command, origin).rejected is rejected


@pytest.mark.parametrize(
    "command", ["sudo unshare", "sudo unshare -r", "sudo chroot /mnt", "sudo runuser - bob"]
)
def test_root_shell_at_the_terminal(command, origin):
    result = classify(command, origin)
    assert (result.cls, result.rejected) == ("privileged", origin == "proposal")
    assert SHELL in result.reasons


# --- must not change --------------------------------------------------------------


@pytest.mark.parametrize(
    "command",
    [
        "unshare ls",
        "unshare -r ls",
        "unshare -r true <<<'x'",
        "unshare python3 x.py <<<'x'",
        "chroot /mnt ls",
        "chroot /mnt ls <<<'x'",
        "setarch x86_64 ls <<<'x'",
        "at -l <<<'x'",
        "at -b -l <<<'sudo ls'",
        "at -bl <<<'sudo ls'",
        "at -b -d 1 <<<'sudo ls'",
        'at -c "$id" <<<\'sudo ls\'',
        "at -f job -l <<<'sudo ls'",
        "at -V -b <<<'sudo ls'",
        "runuser -u bob -- ls <<<'sudo ls'",
        "runuser -u bob <<<'sudo ls'",
        "fakeroot-sysv ls <<<'x'",
        "at -c 1",
        "at -d 1",
        "at -V",
        "chroot --help <<<'x'",
        "capsh --print <<<'x'",
        "unshare",
        "unshare -r",
        "chroot /",
        "at now",
        "batch",
        "script",
        "echo at now",
        "ionice at now",
        # Words that are not literal, but no code after them.
        'nsenter -t "$pid" -n ip addr',
        "nsenter -t $(pidof x) -n ss -tlnp",
        'nsenter --target="$pid" -n ip addr',
        'nsenter -t "$pid" -m useradd -s /bin/bash bob',
        'chroot "$d" ls',
        'chroot "$d" useradd -m -s /bin/bash bob',
        'chroot "$d" useradd --shell /bin/bash bob',
        'chroot "$d" apt-get install -y bash curl',
        "chroot --users 0 /mnt useradd -s /bin/bash bob",
        'setarch "$(uname -m)" -R ./a.out',
        "runuser -u \"$u\" -- psql -c 'select 1'",
        "runuser --user=\"$u\" -- psql -c 'select 1'",
        'runuser - "$u"',
        'at "$when"',
        'at -q "$q" now',
        'at -q "$q" -l -f job',
        'capsh --user="$u" --print',
        "unshare env -S 'ls -l'",
    ],
)
def test_unclassified_command_stays(command, origin):
    assert shown(command, origin) == ("mutating", False, {UNKNOWN})


@pytest.mark.parametrize(
    ("command", "cls", "refused", "reasons", "only_proposal"),
    [
        ("unshare -r rm -rf x", "destructive", False, {UNKNOWN, REMOVAL}, set()),
        ("unshare -r sudo ls", "privileged", True, {UNKNOWN, ELEVATES}, set()),
        ("chroot /mnt sudo -i", "privileged", True, {UNKNOWN, ELEVATES, SHELL}, set()),
        ("sudo echo look at this", "privileged", False, {UNKNOWN, ELEVATES}, set()),
        ("sudo at now", "privileged", False, {UNKNOWN, ELEVATES}, set()),
        ("sudo chroot /mnt ls", "privileged", False, {UNKNOWN, ELEVATES}, set()),
        ("sudo unshare ls", "privileged", False, {UNKNOWN, ELEVATES}, set()),
        *(
            (command, "privileged", True, {UNKNOWN, ELEVATES}, {UNDECLARED})
            for command in (
                "sudo unshare -r ls",
                "sudo nsenter -t 1 -m ls",
                "sudo chroot --userspec=x /mnt ls",
                "sudo setarch -R x86_64 ls",
            )
        ),
        ("script logfile", "destructive", False, {UNKNOWN, OPAQUE}, set()),
        ("script -c ls <<<'sudo ls'", "destructive", False, {UNKNOWN, OPAQUE}, set()),
        ("script -c ls logfile <<<'sudo ls'", "destructive", False, {UNKNOWN, OPAQUE}, set()),
        ("sg users", "privileged", True, {ELEVATES, OPAQUE}, set()),
        ("sg users ls", "privileged", True, {ELEVATES, OPAQUE}, set()),
        ("newgrp", "privileged", True, {ELEVATES, OPAQUE}, set()),
        ("newgrp <<<'x'", "privileged", True, {ELEVATES, OPAQUE}, set()),
        ("bash <<<'sudo -i'", "destructive", False, {UNKNOWN, OPAQUE}, set()),
        ("sh < script", "destructive", False, {UNKNOWN, OPAQUE}, set()),
    ],
)
def test_other_verdicts_stay(command, cls, refused, reasons, only_proposal, origin):
    """``refused``: the gate refuses the command as a proposal. It refuses none that is typed."""
    proposal = origin == "proposal"
    expected = reasons | only_proposal if proposal else reasons
    assert shown(command, origin) == (cls, refused and proposal, expected)


# --- the target's data ------------------------------------------------------------


@pytest.mark.parametrize(
    "entry",
    [
        "",
        "names = []",
        'names = ["unshare"]',  # twice
        'names = ["x"]\nmode = "argv"',
        'names = ["x"]\nskip = -1',
        'names = ["x"]\ncommand = "no"',
        'names = ["x"]\neffects = { "-h" = "query" }',
        'names = ["x"]\nflags = ["-h"]\neffects = { "-h" = "shell" }',
        'names = ["x"]\nlogin = 1',
        'names = ["x"]\nlogin = true',
        'names = ["x"]\nunion = ["-h"]',
        'names = ["x"]\npermute = true',
        'names = ["x"]\nflags = ["-h"]\nshell_after = ["--"]',
    ],
)
def test_bad_entry_fails_closed(entry, monkeypatch, tmp_path):
    from nl_shell import gate, targets

    folder = tmp_path / TARGET
    folder.mkdir()
    (folder / "target.toml").write_bytes((FOLDER / "target.toml").read_bytes())
    policy = (FOLDER / "commands.toml").read_text()
    monkeypatch.setattr(targets, "TARGETS_ROOT", tmp_path)
    (folder / "commands.toml").write_text(policy)
    assert gate.COULD_NOT_CLASS not in gate.classify("ls", target_id=TARGET).reasons
    (folder / "commands.toml").write_text(f"{policy}\n[[opens_shell]]\n{entry}\n")
    result = gate.classify("ls", target_id=TARGET)
    assert result.rejected and gate.COULD_NOT_CLASS in result.reasons


# What the audit's parser cannot see in `--help`: a short option whose value differs from that of
# its long form (the `getopt` string of the program), and values that are not in `<…>`.
NOT_IN_HELP = {
    "unshare": dict.fromkeys(["-C", "-T", "-U", "-i", "-m", "-n", "-p", "-u"], "flags")
    | dict.fromkeys(["--map-group", "--map-user", "--propagation", "--setgroups"], "required"),
    "nsenter": {"-G": "required", "-S": "required"},
}


@pytest.mark.reference_host
@pytest.mark.parametrize(
    "name",
    ["unshare", "nsenter", "chroot", "setarch", "linux32", "linux64", "i386", "x86_64", "script",
     "runuser"],
)
def test_entry_lists_the_options_of_the_program(name):
    import shutil

    import gate_usage as audit

    doc = tomllib.loads((FOLDER / "commands.toml").read_text())
    entry = next(e for e in doc["opens_shell"] if name in e["names"])
    path = shutil.which(name, path="/usr/bin:/usr/sbin")
    assert path
    usage = audit.listing(audit.probe(path, ["--help"])) | NOT_IN_HELP.get(name, {})
    usage.pop("-", None)  # `runuser -` is an operand to the scan
    assert audit.normalized(entry) == usage
