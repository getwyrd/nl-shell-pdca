"""Pin the Ubuntu policy data, without using it to authorize any command."""

import tomllib
from pathlib import Path

ALLOWLIST = Path(__file__).resolve().parents[1] / "targets/ubuntu-26.04/allowlist.toml"

# Independent review fixture for policy-gate/v1 §6.2. An absent key is intentional.
EXPECTED = {
    "base64": {
        "flags": ["-d", "--decode", "-i", "--ignore-garbage"],
        "options": ["-w", "--wrap"],
        "max_operands": 1,
        "stdin": True,
    },
    "basename": {"max_operands": 2},
    "cat": {
        "flags": [
            "-A", "--show-all", "-b", "--number-nonblank", "-n", "--number",
            "-s", "--squeeze-blank",
        ],
        "stdin": True,
    },
    "column": {
        "flags": ["-t", "--table", "-x", "--fillrows"],
        "options": ["-s", "--separator", "-o", "--output-separator"],
        "max_operands": 1,
        "stdin": True,
    },
    "cut": {
        "flags": ["-s", "--only-delimited", "--complement"],
        "options": [
            "-b", "--bytes", "-c", "--characters", "-d", "--delimiter", "-f", "--fields",
        ],
        "max_operands": 1,
        "stdin": True,
    },
    "date": {
        "flags": ["-u", "--universal", "-R", "--rfc-email"],
        "max_operands": 0,
    },
    "dirname": {"max_operands": 1},
    "dirs": {"flags": ["-l", "-p", "-v"], "max_operands": 0},
    "echo": {"flags": ["-n", "-e", "-E"]},
    "env": {"max_operands": 0},
    "free": {"flags": ["-h", "--human", "-w", "--wide"], "max_operands": 0},
    "head": {
        "flags": ["-q", "--quiet", "-v", "--verbose"],
        "options": ["-c", "--bytes", "-n", "--lines"],
        "stdin": True,
    },
    "history": {"max_operands": 1},
    "hostname": {"flags": ["-s", "--short"], "max_operands": 0},
    "lscpu": {"flags": ["-B", "--bytes", "-J", "--json"], "max_operands": 0},
    "md5sum": {"flags": ["-t", "--text", "--tag"], "stdin": True},
    "nl": {
        "flags": ["-p", "--no-renumber"],
        "options": ["-b", "--body-numbering", "-n", "--number-format", "-w", "--number-width"],
        "stdin": True,
    },
    "nproc": {"flags": ["--all"], "max_operands": 0},
    "printenv": {"max_operands": 0},
    "pwd": {"flags": ["-L", "-P"], "max_operands": 0},
    "readlink": {
        "flags": ["-f", "--canonicalize", "-e", "--canonicalize-existing", "-m", "--canonicalize-missing"],
    },
    "realpath": {
        "flags": ["-e", "--canonicalize-existing", "-m", "--canonicalize-missing", "-s", "--strip"],
    },
    "sha256sum": {"flags": ["-t", "--text", "--tag"], "stdin": True},
    "tail": {
        "flags": ["-q", "--quiet", "-v", "--verbose"],
        "options": ["-c", "--bytes", "-n", "--lines"],
        "stdin": True,
    },
    "type": {"flags": ["-a", "-f", "-P", "-p", "-t"]},
    "uname": {
        "flags": ["-a", "--all", "-m", "--machine", "-r", "--kernel-release", "-s", "--kernel-name"],
        "max_operands": 0,
    },
    "uniq": {
        "flags": ["-c", "--count", "-d", "--repeated", "-i", "--ignore-case", "-u", "--unique"],
        "max_operands": 1,
        "stdin": True,
    },
    "wc": {
        "flags": ["-c", "--bytes", "-l", "--lines", "-m", "--chars", "-w", "--words"],
        "stdin": True,
    },
}

# Deny entire families independently of the positive fixture. For an omitted
# command every shape is ineligible, irrespective of how its arguments parse.
OMITTED = {
    "apt", "apt-cache", "awk", "cd", "cmp", "command", "df", "diff", "dpkg",
    "dpkg-query", "du", "egrep", "fgrep", "file", "find", "git", "grep", "groups",
    "id", "ip", "journalctl", "jq", "less", "ls", "lsblk", "lspci", "lsusb", "man",
    "more", "nvidia-smi", "od", "popd", "printf", "ps", "pushd", "rocminfo",
    "sed", "sort", "ss", "stat", "strings", "systemctl", "timeout", "tr", "tree",
    "uptime", "vulkaninfo", "watch", "which", "whoami", "xargs", "xxd",
}

FORBIDDEN_OPTIONS = {
    "date": {"-s", "--set", "-f", "--file", "-I", "--iso-8601"},
    "dirs": {"-c"},
    "env": {"-S", "--split-string", "-C", "--chdir", "-f", "--file"},
    "file": {"-C", "--compile", "-m", "--magic-file", "-z", "-S"},
    "grep": {"--pre", "--color", "--color=auto", "--colour", "--colour=auto"},
    "history": {"-a", "-w", "-c", "-d", "-r", "-n", "-s", "-p"},
    "hostname": {"-F", "--file", "-b", "--boot", "-f", "--fqdn", "-i", "--ip-address"},
    "ls": {"-l", "--long", "--color", "--color=auto"},
    "md5sum": {"-c", "--check"},
    "sha256sum": {"-c", "--check"},
    "sort": {"-o", "--output", "--compress-program", "-T", "--temporary-directory"},
    "ss": {"-K", "--kill", "-r", "--resolve", "-D", "--diag"},
    "tail": {"-f", "--follow", "-F", "--retry"},
    "uniq": {"--group", "-D", "--all-repeated"},
    "wc": {"--files0-from"},
}


def test_ubuntu_allowlist_matches_reviewed_policy():
    assert ALLOWLIST.is_file(), f"missing Ubuntu policy data: {ALLOWLIST}"
    with ALLOWLIST.open("rb") as stream:
        entries = tomllib.load(stream)

    assert entries.keys().isdisjoint(OMITTED)
    for command, denied in FORBIDDEN_OPTIONS.items():
        entry = entries.get(command, {})
        assert denied.isdisjoint(entry.get("flags", ())), command
        assert denied.isdisjoint(entry.get("options", ())), command

    fields = {"flags", "options", "subcommands", "max_operands", "stdin"}
    for command, entry in entries.items():
        assert isinstance(entry, dict), command
        assert entry.keys() <= fields, command
        for field in ("flags", "options", "subcommands"):
            if field in entry:
                assert isinstance(entry[field], list), (command, field)
                assert all(isinstance(word, str) for word in entry[field]), (command, field)
        if "max_operands" in entry:
            assert type(entry["max_operands"]) is int and entry["max_operands"] >= 0, command
        if "stdin" in entry:
            assert entry["stdin"] is True, command

    assert entries == EXPECTED
