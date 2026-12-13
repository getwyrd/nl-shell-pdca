import re
import tomllib
from importlib.metadata import requires, version
from pathlib import Path


def test_bashwalker_pin_matches_installed_requirements():
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with pyproject.open("rb") as file:
        dependencies = tomllib.load(file)["project"]["dependencies"]

    def for_package(requirements, package):
        return [
            spec
            for spec in requirements
            if re.split(r"[^\w.-]", spec, maxsplit=1)[0] == package
        ]

    for package in ("bashwalker", "tree-sitter", "tree-sitter-bash"):
        assert for_package(dependencies, package) == [f"{package}=={version(package)}"]

    walker_requirements = requires("bashwalker") or []
    for package in ("tree-sitter", "tree-sitter-bash"):
        assert for_package(dependencies, package) == for_package(walker_requirements, package)

    assert for_package(dependencies, "bashwalker") == ["bashwalker==0.2.0"]
