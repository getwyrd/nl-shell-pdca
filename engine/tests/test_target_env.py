"""Engine tests: the gates run in the environment engine/scripts/lib/target-env.sh names.

Run: python3 -m unittest discover -s engine/tests
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

INSTANCE = Path(__file__).resolve().parents[2]
SCRIPTS = INSTANCE / "engine" / "scripts"


def _target_env(root: Path) -> tuple[str, str]:
    out = subprocess.run(
        ["bash", "-c", '. "$0"; printf "%s\\n" "$BASHWALKER" "$TARGET_PY"',
         str(SCRIPTS / "lib" / "target-env.sh")],
        env={**os.environ, "TARGET_ROOT": str(root)}, capture_output=True, text=True, check=True,
    ).stdout.split("\n")
    return out[0], out[1]


class TargetEnv(unittest.TestCase):
    def test_pdca_toml_names_the_same_environment(self):
        version, _ = _target_env(INSTANCE)
        config = tomllib.loads((INSTANCE / "pdca.toml").read_text(encoding="utf-8"))
        path = f".venv-bashwalker-{version}/bin/python3"
        self.assertIn(path, config["manual_test"]["cmd"])
        checks = {c["id"]: c["cmd"] for c in config["doctor"]["checks"]}
        self.assertIn(path, checks[f"bashwalker-{version}"])
        self.assertIn(path, checks["pytest importable (gates)"])

    def _run(self, script: str, with_target_env: bool) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "instance"
            shutil.copytree(SCRIPTS, root / "engine" / "scripts")
            pythons = [root / ".venv" / "bin" / "python3"]
            if with_target_env:
                pythons.append(Path(_target_env(root)[1]))
            for python in pythons:
                python.parent.mkdir(parents=True)
                python.write_text(f"#!/bin/sh\necho ran {python.parents[1].name}\nexit 5\n")
                python.chmod(0o755)
            worktree, bundle = Path(tmp) / "wt", Path(tmp) / "bundle"
            worktree.mkdir()
            bundle.mkdir()
            (worktree / "pyproject.toml").write_text("")
            (bundle / "patch.diff").write_text("")
            env = {**os.environ, "PDCA_WORKTREE": str(worktree), "PDCA_BUNDLE": str(bundle)}
            return subprocess.run([str(root / "engine" / "scripts" / script)], env=env,
                                  capture_output=True, text=True)

    def test_the_suite_runs_in_the_target_environment(self):
        result = self._run("run-suite.sh", with_target_env=True)
        self.assertIn(f"ran .venv-bashwalker-{_target_env(INSTANCE)[0]}", result.stdout)

    def test_a_missing_environment_stops_the_gate(self):
        for script in ("run-suite.sh", "run-verify.sh"):
            with self.subTest(script=script):
                result = self._run(script, with_target_env=False)
                self.assertEqual(result.returncode, 77, result.stdout + result.stderr)
                self.assertIn("is missing", result.stdout)
                self.assertNotIn("ran .venv", result.stdout)


if __name__ == "__main__":
    unittest.main()
