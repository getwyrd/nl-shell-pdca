"""Issue 280's build-only verdict comparison. Run from the target worktree.

Run under the harness Python. Supply a compatible Python for the old leg and
directories of the old distributions, with their metadata, as arguments.
Nothing in the corpus is executed as a shell command.
"""

import ast
import json
import subprocess
import sys
import tokenize
from collections import Counter, defaultdict
from importlib.metadata import version
from itertools import product
from pathlib import Path

ROOT = Path.cwd()
SCRIPT = Path(__file__).resolve()
ORIGINS = ("proposal", "typed")
PREFIXES = ("echo x ", "cat ", "sudo tee ", "cd /tmp && echo x ", "eval x; echo ")
PACKAGES = ("bashwalker", "tree-sitter", "tree-sitter-bash")


def set_paths(overlays=()):
    sys.path[:0] = [*overlays, str(ROOT / "src"), str(ROOT / "tests")]


def corpus():
    from test_policy_gate import R4_DESCRIPTORS, R4_OPERATORS, R4_TARGETS

    sites = defaultdict(set)
    for path in sorted(Path("tests").rglob("*.py")):
        with tokenize.open(path) as stream:
            tree = ast.parse(stream.read(), filename=str(path))
        formatted_fragments = {
            id(part)
            for node in ast.walk(tree)
            if isinstance(node, ast.JoinedStr)
            for part in node.values
            if isinstance(part, ast.Constant)
        }
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in formatted_fragments
            ):
                sites[node.value].add(f"{path}:{node.lineno}")
    literal_count = len(sites)
    matrix = {
        f"{prefix}{fd}{op}{target}"
        for prefix, op, fd, target in product(PREFIXES, R4_OPERATORS, R4_DESCRIPTORS, R4_TARGETS)
    }
    for line in matrix:
        sites[line].add("tests/test_policy_gate.py:531-556 (Rule 4 matrix)")
    return sites, literal_count, len(matrix)


def classify_worker(overlays):
    set_paths(overlays)
    from nl_shell.gate import classify

    commands = json.load(sys.stdin)
    results = [classify(command, origin=origin).as_log() for command, origin in commands]
    json.dump({"versions": [version(pkg) for pkg in PACKAGES], "results": results}, sys.stdout)


def measure(commands, python, overlays, expected):
    proc = subprocess.run(
        [python, "-B", str(SCRIPT), "--worker", *overlays],
        input=json.dumps(commands),
        text=True,
        encoding="ascii",
        stdout=subprocess.PIPE,
        check=True,
        timeout=120,
    )
    report = json.loads(proc.stdout)
    assert report["versions"] == expected, report["versions"]
    return report["results"]


def direction(a, b, rank):
    # Rejection and class are independent. Treat a drop in either as looser,
    # even if the other dimension rises.
    pairs = ((a["rejected"], b["rejected"]), (rank[a["class"]], rank[b["class"]]))
    if any(new < old for old, new in pairs):
        return "looser"
    if any(new > old for old, new in pairs):
        return "stricter"
    return "unchanged"


def main(old_python, overlays):
    set_paths()
    from nl_shell.gate import RANK

    sites, literal_count, matrix_count = corpus()
    commands = list(product(sorted(sites), ORIGINS))
    old = measure(commands, old_python, overlays, ["0.1.5", "0.26.1", "0.25.1"])
    new = measure(commands, sys.executable, [], ["0.2.0", "0.27.0", "0.25.1"])
    counts = {origin: Counter() for origin in ORIGINS}
    changes = []
    for (command, origin), a, b in zip(commands, old, new, strict=True):
        change = direction(a, b, RANK)
        counts[origin][change] += 1
        if a != b:
            if change == "unchanged":
                diagnostic = "class-only" if a["class"] != b["class"] else "reason-only"
                counts[origin][diagnostic] += 1
            changes.append((change, command, origin, a, b, sorted(sites[command])))
    print(f"{literal_count=} {matrix_count=} unique_commands={len(sites)} {len(commands)=}")
    for origin, count in counts.items():
        print(origin, dict(count))
    print("changed full results:", len(changes))
    for row in sorted(changes):
        print(json.dumps(row))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        classify_worker(sys.argv[2:])
    else:
        main(sys.argv[1], sys.argv[2:])
