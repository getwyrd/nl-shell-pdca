import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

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


# ---- the ~/.bashrc helper writes only into the home the suite made (#338) --

BASHRC_HELPER_MODULES = ("test_session", "test_session_terminal")
NOT_THE_SUITE_HOME = "is not the suite's temporary home"
WITH_AND_WITHOUT_BASHRC = pytest.mark.parametrize(
    "bashrc", [b"original\n", None], ids=["bashrc", "no-bashrc"])


def _put(path, content):
    """``path`` holds ``content``, or does not exist if that is None."""
    if content is not None:
        path.write_bytes(content)


def _content(path):
    return path.read_bytes() if os.path.lexists(path) else None


@WITH_AND_WITHOUT_BASHRC
@pytest.mark.parametrize("conftest", [None, b"UNRELATED = True\n"],
                         ids=["no-conftest", "unrelated-conftest"])
def test_bashrc_helper_refuses_outside_the_suite(tmp_path, conftest, bashrc):
    home, scratch = tmp_path / "home", tmp_path / "scratch"
    home.mkdir()
    scratch.mkdir()
    _put(home / ".bashrc", bashrc)
    _put(scratch / "conftest.py", conftest)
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
    report = tmp_path / "report.xml"
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider",
         "-c", os.devnull, f"--rootdir={scratch}", f"--junitxml={report}",
         str(scratch / "test_scratch.py")],
        cwd=scratch, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        timeout=60)

    assert _content(home / ".bashrc") == bashrc
    output = result.stdout + result.stderr
    # 1: tests ran and failed. A collection error exits with 2.
    assert result.returncode == pytest.ExitCode.TESTS_FAILED, output
    # Read from the report: the caller's colour and warning settings change the printed text.
    failures = [case.find("failure") for case in ElementTree.parse(report).iter("testcase")]
    assert len(failures) == len(BASHRC_HELPER_MODULES), output
    for failure in failures:
        assert failure is not None and NOT_THE_SUITE_HOME in failure.get("message"), output


@WITH_AND_WITHOUT_BASHRC
@pytest.mark.parametrize("how", ["home-changed", "directory-replaced", "directory-linked"])
@pytest.mark.parametrize("module", BASHRC_HELPER_MODULES)
def test_bashrc_helper_refuses_a_home_the_fixture_did_not_make(
        tmp_path, monkeypatch, module, how, bashrc):
    write_bashrc = importlib.import_module(module)._write_bashrc
    made, other = Path(os.environ["HOME"]), tmp_path / "other"
    other.mkdir()
    _put(other / ".bashrc", bashrc)
    if how == "home-changed":
        monkeypatch.setenv("HOME", str(other))
    else:  # HOME keeps its value, but that path now leads to the other directory
        made.rename(tmp_path / "moved")
        if how == "directory-replaced":
            other.rename(made)
        else:
            made.symlink_to(other)

    with pytest.raises(RuntimeError, match=NOT_THE_SUITE_HOME):
        write_bashrc("PS1=X\n")

    if how == "directory-replaced":
        made.rename(other)  # look at it under its own name, not through HOME
    assert _content(other / ".bashrc") == bashrc


@pytest.mark.parametrize("make_link,target", [(os.symlink, b"original\n"), (os.symlink, None),
                                              (os.link, b"original\n")],
                         ids=["symlink", "dangling-symlink", "hard-link"])
@pytest.mark.parametrize("module", BASHRC_HELPER_MODULES)
def test_bashrc_helper_refuses_to_write_through_a_link(tmp_path, module, make_link, target):
    write_bashrc = importlib.import_module(module)._write_bashrc
    other = tmp_path / "other"
    _put(other, target)
    make_link(other, Path(os.environ["HOME"]) / ".bashrc")
    with pytest.raises(FileExistsError):
        write_bashrc("PS1=X\n")
    assert _content(other) == target


@pytest.mark.parametrize("module", BASHRC_HELPER_MODULES)
def test_bashrc_helper_writes_the_suite_home(module):
    importlib.import_module(module)._write_bashrc("PS1=X\n")
    assert _content(Path(os.environ["HOME"]) / ".bashrc") == b"PS1=X\n"
