import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import GUARD_EXIT, GUARDED


def test_home_and_history_are_temporary(tmp_path_factory):
    home = Path(os.environ["HOME"])
    assert home.is_relative_to(tmp_path_factory.getbasetemp())
    assert Path(os.environ["HISTFILE"]) == home / ".bash_history"
    assert Path(os.path.expanduser("~")) == home


def test_xdg_directories_are_inside_the_temporary_home():
    home = Path(os.environ["HOME"])
    for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
        assert Path(os.environ[var]).is_relative_to(home)
        assert Path(os.environ[var]).is_dir()


def test_bash_history_lands_in_the_temporary_home():
    if shutil.which("bash") is None:
        pytest.skip("bash not available")
    subprocess.run(["bash", "-ic", "history -s 'echo marker'; history -w"],
                   check=True, capture_output=True, env=os.environ)
    assert "echo marker" in (Path(os.environ["HOME"]) / ".bash_history").read_text()


@pytest.mark.parametrize("name", GUARDED)
def test_privilege_commands_hit_the_guard(name):
    found = shutil.which(name)
    assert found is not None
    result = subprocess.run([name, "true"], capture_output=True, text=True)
    assert result.returncode == GUARD_EXIT
    assert "blocked outside the reference VM" in result.stderr


@pytest.mark.parametrize("marker,env", [("sudo", "NL_SHELL_TEST_VM"), ("vm", "NL_SHELL_TEST_VM"),
                                        ("gpu", "NL_SHELL_TEST_GPU"), ("teacher", "NL_SHELL_TEST_TEACHER"),
                                        ("reference_host", "NL_SHELL_TEST_REFERENCE_HOST")])
def test_environment_markers_skip_unless_enabled(pytester, monkeypatch, marker, env):
    pytester.makeconftest((Path(__file__).parent / "conftest.py").read_text())
    pytester.makepyfile(f"""
        import pytest

        @pytest.mark.{marker}
        def test_needs_env():
            pass
    """)
    pytester.makeini(f"[pytest]\nmarkers =\n    {marker}: x\n")

    monkeypatch.delenv(env, raising=False)
    pytester.runpytest("-p", "no:cacheprovider").assert_outcomes(skipped=1)

    monkeypatch.setenv(env, "1")
    pytester.runpytest("-p", "no:cacheprovider").assert_outcomes(passed=1)


# ---- the ~/.bashrc helper refuses every home but the suite's own (#338) --

BASHRC_HELPER_MODULES = ("test_session", "test_session_terminal")
NOT_THE_SUITE_HOME = "is not the suite's temporary home"


def _make_home(path, bashrc):
    """A directory that is not the suite's home, with ``bashrc`` in it unless None."""
    path.mkdir()
    if bashrc is not None:
        (path / ".bashrc").write_bytes(bashrc)
    return path


def _bashrc_bytes(home):
    path = home / ".bashrc"
    return path.read_bytes() if os.path.lexists(path) else None


@pytest.mark.parametrize("bashrc", [b"original\n", None], ids=["bashrc", "no-bashrc"])
@pytest.mark.parametrize("conftest", [None, "UNRELATED = True\n"],
                         ids=["no-conftest", "unrelated-conftest"])
def test_bashrc_helper_refuses_outside_the_suite(tmp_path, conftest, bashrc):
    home = _make_home(tmp_path / "home", bashrc)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    if conftest is not None:
        (scratch / "conftest.py").write_text(conftest)
    (scratch / "test_scratch.py").write_text("".join(
        f"from {module} import _write_bashrc as write_{module}\n"
        for module in BASHRC_HELPER_MODULES
    ) + "".join(
        f"\n\ndef test_through_{module}():\n    write_{module}('PS1=X\\n')\n"
        for module in BASHRC_HELPER_MODULES
    ))

    tests = Path(__file__).resolve().parent
    env = {k: v for k, v in os.environ.items() if k not in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS")}
    env["HOME"] = str(home)
    env["PYTHONPATH"] = os.pathsep.join((str(tests.parent / "src"), str(tests)))
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider",
         "-c", os.devnull, f"--rootdir={scratch}", str(scratch / "test_scratch.py")],
        cwd=scratch, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        timeout=60)

    assert _bashrc_bytes(home) == bashrc
    output = result.stdout + result.stderr
    # 1: tests ran and failed. A collection error exits with 2.
    assert result.returncode == pytest.ExitCode.TESTS_FAILED, output
    assert "2 failed in " in result.stdout, output
    assert result.stdout.count(NOT_THE_SUITE_HOME) >= 2, output


@pytest.mark.parametrize("bashrc", [b"original\n", None], ids=["bashrc", "no-bashrc"])
@pytest.mark.parametrize("module", BASHRC_HELPER_MODULES)
def test_bashrc_helper_refuses_a_home_the_fixture_did_not_make(
        tmp_path, monkeypatch, module, bashrc):
    write_bashrc = importlib.import_module(module)._write_bashrc
    home = _make_home(tmp_path / "home", bashrc)
    monkeypatch.setenv("HOME", str(home))
    with pytest.raises(RuntimeError, match=NOT_THE_SUITE_HOME):
        write_bashrc("PS1=X\n")
    assert _bashrc_bytes(home) == bashrc


@pytest.mark.parametrize("module", BASHRC_HELPER_MODULES)
def test_bashrc_helper_writes_the_suite_home(module):
    importlib.import_module(module)._write_bashrc("PS1=X\n")
    assert _bashrc_bytes(Path(os.environ["HOME"])) == b"PS1=X\n"
