"""Pin the reviewed data, not a future live policy consumer."""

import tomllib
from pathlib import Path


ALLOWLIST = Path(__file__).resolve().parents[1] / "targets/ubuntu-26.04/allowlist.toml"

# Literal review fixture. Omitted fields must stay absent, including subcommands.
EXPECTED = {
    "ls": {
        "flags": [
            "-1", "-a", "--all", "-A", "--almost-all", "-d", "--directory",
            "-r", "--reverse", "-t", "-S",
        ],
        "options": ["--color"],
    },
    "file": {"flags": ["-b", "--brief", "-i", "--mime", "--mime-type", "--mime-encoding"]},
    "realpath": {"flags": ["-e", "--canonicalize-existing", "-m", "--canonicalize-missing"]},
    "readlink": {
        "flags": ["-f", "--canonicalize", "-e", "--canonicalize-existing", "-m", "--canonicalize-missing"],
    },
    "basename": {"max_operands": 1},
    "dirname": {"max_operands": 1},
    "pwd": {"flags": ["-L", "-P"], "max_operands": 0},
    "dirs": {"flags": ["-l", "-p", "-v"], "max_operands": 0},
    "cat": {"flags": ["-n", "--number", "-b", "--number-nonblank"], "stdin": True},
    "head": {"options": ["-n", "--lines", "-c", "--bytes"], "stdin": True},
    "tail": {"flags": ["-f"], "options": ["-n", "--lines", "-c", "--bytes"], "stdin": True},
    "wc": {
        "flags": [
            "-c", "--bytes", "-m", "--chars", "-l", "--lines", "-w", "--words",
            "-L", "--max-line-length",
        ],
        "stdin": True,
    },
    "nl": {
        "flags": ["-p", "--no-renumber"],
        "options": ["-w", "--number-width", "-s", "--number-separator"],
        "stdin": True,
    },
    "cut": {
        "flags": ["-s", "--only-delimited"],
        "options": ["-b", "--bytes", "-c", "--characters", "-d", "--delimiter", "-f", "--fields"],
        "max_operands": 1,
        "stdin": True,
    },
    "grep": {
        "flags": ["-E", "-F", "-i", "--ignore-case", "-n", "--line-number", "-v", "--invert-match"],
        "options": ["--color", "-e", "--regexp"],
        "max_operands": 0,
        "stdin": True,
    },
    "uniq": {
        "flags": ["-c", "--count", "-d", "--repeated", "-i", "--ignore-case", "-u", "--unique"],
        "max_operands": 1,
        "stdin": True,
    },
    "base64": {
        "flags": ["-d", "--decode", "-i", "--ignore-garbage"],
        "options": ["-w", "--wrap"],
        "max_operands": 1,
        "stdin": True,
    },
    "column": {"flags": ["-t", "--table"], "max_operands": 1, "stdin": True},
    "xxd": {"max_operands": 1, "stdin": True},
    "md5sum": {"flags": ["-b", "--binary", "-t", "--text"], "stdin": True},
    "sha256sum": {"flags": ["-b", "--binary", "-t", "--text"], "stdin": True},
    "echo": {"flags": ["-n", "-e", "-E"]},
    "du": {
        "flags": ["-a", "--all", "-h", "--human-readable", "-s", "--summarize", "-x", "--one-file-system"],
        "options": ["-d", "--max-depth"],
    },
    "free": {
        "flags": ["-b", "--bytes", "-h", "--human", "-t", "--total", "-w", "--wide"],
        "max_operands": 0,
    },
    "uptime": {"flags": ["-p", "--pretty", "-s", "--since"], "max_operands": 0},
    "uname": {
        "flags": ["-a", "--all", "-m", "--machine", "-n", "--nodename", "-r", "--kernel-release", "-s", "--kernel-name"],
        "max_operands": 0,
    },
    "nproc": {"flags": ["--all"], "max_operands": 0},
    "lscpu": {"flags": ["-J", "--json"], "max_operands": 0},
    "hostname": {"max_operands": 0},
    "date": {"flags": ["-u", "--utc", "--universal"], "max_operands": 0},
    "env": {"max_operands": 0},
    "printenv": {"max_operands": 0},
    "type": {"flags": ["-a", "-f", "-P", "-p", "-t"]},
    "history": {"max_operands": 0},
}

# Whole-command denial also denies every option, operand and subcommand.
OMITTED = {
    "apt", "apt-cache", "awk", "cd", "cmp", "command", "df", "diff", "dpkg",
    "dpkg-query", "egrep", "fgrep", "find", "git", "groups", "id", "ip", "journalctl", "jq",
    "less", "lsblk", "lspci", "lsusb", "man", "more", "nvidia-smi", "od",
    "popd", "printf", "ps", "pushd", "rocminfo", "sed", "sort", "ss", "stat",
    "strings", "systemctl", "timeout", "tr", "tree", "vulkaninfo", "watch",
    "which", "whoami", "xargs",
}

# Named negatives remain pinned if a deferred command is ever reviewed back in.
FORBIDDEN_OPTIONS = {
    "date": {"-s", "--set"},
    "dirs": {"-c"},
    "dpkg": {"-i", "--install"},
    "env": {"-S", "--split-string"},
    "file": {"-C", "--compile", "-f", "--files-from", "-m", "--magic-file", "-s", "--special-files", "-z", "-Z"},
    "grep": {"--pre", "--pre-glob", "-f", "--file", "-r", "--recursive", "-R", "--dereference-recursive"},
    "egrep": {"--pre", "-f", "--file", "-r", "-R"},
    "fgrep": {"--pre", "-f", "--file", "-r", "-R"},
    "history": {"-a", "-w", "-c", "-d", "-n", "-r", "-s", "-p"},
    "hostname": {"-F", "--file", "-b", "--boot"},
    "jq": {"--rawfile", "--slurpfile"},
    "journalctl": {"--vacuum-size", "--vacuum-time", "--vacuum-files", "--rotate", "--flush"},
    "ls": {"-l", "-g", "-o", "-G", "-n", "--format"},
    "man": {"-P", "-H", "--pager", "--html", "-k"},
    "nvidia-smi": {"-f", "--filename", "-pm", "--persistence-mode", "--gpu-reset"},
    "printf": {"-v"},
    "sort": {"-o", "--output", "--compress-program", "-T", "--temporary-directory"},
    "ss": {"-K", "--kill", "-D", "--diag", "-N", "--net", "-r", "--resolve"},
    "xxd": {"-r", "-revert"},
}


def test_ubuntu_allowlist_matches_reviewed_v1_policy():
    assert ALLOWLIST.is_file(), f"missing Ubuntu target policy: {ALLOWLIST}"
    with ALLOWLIST.open("rb") as policy:
        entries = tomllib.load(policy)

    assert entries.keys().isdisjoint(OMITTED)
    for command, forbidden in FORBIDDEN_OPTIONS.items():
        entry = entries.get(command, {})
        assert forbidden.isdisjoint(entry.get("flags", ())), command
        assert forbidden.isdisjoint(entry.get("options", ())), command

    for command, entry in entries.items():
        assert type(entry) is dict, command
        assert entry.keys() <= {
            "flags", "options", "subcommands", "max_operands", "stdin"
        }, command
        if "max_operands" in entry:
            assert type(entry["max_operands"]) is int, command
        if "stdin" in entry:
            assert entry["stdin"] is True, command

    assert entries == EXPECTED
