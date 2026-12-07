"""Pin the reviewed Ubuntu data, without introducing a runtime policy consumer."""

from pathlib import Path
import tomllib


ALLOWLIST = Path(__file__).resolve().parents[1] / "targets/ubuntu-26.04/allowlist.toml"

# Literal fixture for policy-gate/v1 §6.2 and the reviewed subset of §6.4.
# An omitted field is intentional. In particular, "options" is not "flags".
EXPECTED = {
    "ls": {"flags": ["-a", "-A", "-d", "-1", "-n"]},
    "tree": {"flags": ["-a", "-d"], "options": ["-L"]},
    "stat": {"flags": ["-L", "-f"], "options": ["-c", "--format"]},
    "file": {"flags": ["-b", "-h", "--mime-type"], "max_operands": 1},
    "realpath": {"flags": ["-e", "-m", "-s"]},
    "readlink": {"flags": ["-f", "-e", "-m"]},
    "basename": {"flags": ["-a", "-z"], "max_operands": 2},
    "dirname": {"flags": ["-z"]},
    "pwd": {"flags": ["-L", "-P"], "max_operands": 0},
    "dirs": {"flags": ["-l", "-p", "-v"], "max_operands": 0},
    "cat": {"flags": ["-n", "-b", "-s", "-A"], "stdin": True},
    "head": {"options": ["-n", "--lines", "-c", "--bytes"], "stdin": True},
    "tail": {
        "flags": ["-f", "-q"],
        "options": ["-n", "--lines", "-c", "--bytes"],
        "stdin": True,
    },
    "wc": {"flags": ["-l", "-w", "-c", "-m"], "stdin": True},
    "nl": {"options": ["-w", "-s"], "stdin": True},
    "od": {"flags": ["-v"], "options": ["-A", "-N", "-j", "-t"], "stdin": True},
    "md5sum": {"flags": ["-b", "-t"], "stdin": True},
    "sha256sum": {"flags": ["-b", "-t"], "stdin": True},
    "cmp": {"flags": ["-s", "-l"], "max_operands": 2, "stdin": True},
    "diff": {"flags": ["-q", "-u", "-i", "-w"], "max_operands": 2},
    "grep": {
        "flags": ["-E", "-F", "-i", "-n", "-v", "-c", "-l", "-q", "-x"],
        "options": ["-e", "--regexp", "-m", "--max-count"],
        "stdin": True,
    },
    "uniq": {"flags": ["-c", "-d", "-u", "-i"], "max_operands": 1, "stdin": True},
    "cut": {"options": ["-b", "-c", "-f", "-d"], "max_operands": 1, "stdin": True},
    "tr": {"flags": ["-c", "-d", "-s"], "max_operands": 2, "stdin": True},
    "column": {"flags": ["-t", "-x"], "options": ["-s"], "max_operands": 1, "stdin": True},
    "base64": {"flags": ["-d", "-i"], "options": ["-w"], "max_operands": 1, "stdin": True},
    "xxd": {"flags": ["-p"], "options": ["-l", "-c"], "max_operands": 1, "stdin": True},
    "echo": {"flags": ["-n", "-e", "-E"]},
    "du": {"flags": ["-h", "-s", "-x"], "options": ["-d", "--max-depth"]},
    "df": {"flags": ["-h", "-i", "-P"]},
    "free": {"flags": ["-h", "-m", "-t"], "max_operands": 0},
    "uptime": {"flags": ["-p", "-s"], "max_operands": 0},
    "uname": {"flags": ["-a", "-s", "-r", "-m"], "max_operands": 0},
    "lsblk": {"flags": ["-a", "-b", "-d", "-l"]},
    "lscpu": {"flags": ["-J"], "max_operands": 0},
    "lsusb": {"flags": ["-t"], "max_operands": 0},
    "lspci": {"flags": ["-n", "-nn"], "max_operands": 0},
    "ps": {"flags": ["-A", "-e"], "max_operands": 0},
    "nproc": {"flags": ["--all"], "max_operands": 0},
    "hostname": {"max_operands": 0},
    "date": {"flags": ["-u", "--universal"], "max_operands": 0},
    "env": {"max_operands": 0},
    "printenv": {"max_operands": 0},
    "type": {"flags": ["-a", "-t", "-p", "-P", "-f"]},
    "history": {"max_operands": 1},
}

OMITTED = {
    "apt", "apt-cache", "awk", "cd", "command", "dpkg", "dpkg-query", "egrep",
    "fgrep", "find", "git", "groups", "id", "ip", "journalctl", "jq", "less",
    "man", "more", "nvidia-smi", "popd", "printf", "pushd", "rocminfo", "sed",
    "sort", "ss", "strings", "systemctl", "timeout", "vulkaninfo", "watch", "which",
    "whoami", "xargs",
}

# For an omitted command every shape is denied. Keep the specific regressions
# visible even if a future policy review admits a narrower form of that word.
FORBIDDEN_OPTIONS = {
    "apt": {"-c", "--config-file", "-o", "--option"},
    "apt-cache": {"-c", "--config-file", "-o", "--option", "--with-source"},
    "date": {"-s", "--set"},
    "diff": {"--to-file", "-l", "--paginate"},
    "egrep": {"--pre"},
    "fgrep": {"--pre"},
    "file": {"-C", "--compile", "-z", "--uncompress", "-p", "--preserve-date"},
    "grep": {"--pre"},
    "history": {"-a", "-w", "-c", "-d", "-n", "-r", "-p", "-s"},
    "hostname": {"-F", "--file", "-b", "--boot"},
    "journalctl": {"--vacuum-time", "--vacuum-size", "--vacuum-files", "--rotate", "--flush"},
    "jq": {"--rawfile", "--slurpfile"},
    "less": {"-P", "-H", "--pager", "--html", "-k"},
    "man": {"-P", "-H", "--pager", "--html", "-k"},
    "more": {"-P", "-H", "--pager", "--html", "-k"},
    "nvidia-smi": {"-f", "--filename", "--gpu-reset", "--summary"},
    "sort": {"-o", "--output", "--compress-program", "-T", "--temporary-directory"},
    "ss": {"-K", "--kill", "-D", "--diag"},
    "tree": {"-o", "-R"},
    "xxd": {"-r", "-revert", "--revert"},
}


def test_ubuntu_allowlist_matches_reviewed_v1_data():
    assert ALLOWLIST.is_file(), f"missing Ubuntu policy data: {ALLOWLIST}"
    with ALLOWLIST.open("rb") as stream:
        entries = tomllib.load(stream)

    assert entries.keys().isdisjoint(OMITTED), entries.keys() & OMITTED
    for word, forbidden in FORBIDDEN_OPTIONS.items():
        entry = entries.get(word, {})
        tokens = set(entry.get("flags", ())) | set(entry.get("options", ()))
        assert tokens.isdisjoint(forbidden), (word, tokens & forbidden)

    for word in ("date", "env", "hostname", "printenv"):
        assert entries[word]["max_operands"] == 0, word
    for word in ("base64", "column", "cut", "uniq", "xxd"):
        assert entries[word]["max_operands"] == 1, word

    for word, entry in entries.items():
        assert entry.keys() <= {"flags", "options", "subcommands", "max_operands", "stdin"}, word
        if "max_operands" in entry:
            assert type(entry["max_operands"]) is int and entry["max_operands"] >= 0, word
        if "stdin" in entry:
            assert entry["stdin"] is True, word

    assert entries == EXPECTED
