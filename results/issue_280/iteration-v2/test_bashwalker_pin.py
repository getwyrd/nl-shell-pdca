import re
from importlib.metadata import requires, version
from pathlib import Path


def test_bashwalker_and_its_parser_are_pinned_to_installed_versions():
    import tomllib

    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with pyproject.open("rb") as config:
        dependencies = tomllib.load(config)["project"]["dependencies"]

    def requirements_for(requirements: list[str], name: str) -> list[str]:
        return [req for req in requirements if re.match(rf"{name}(?![\w.-])", req)]

    walker = "bashwalker"
    parser_packages = ("tree-sitter", "tree-sitter-bash")
    for name in (walker, *parser_packages):
        assert requirements_for(dependencies, name) == [f"{name}=={version(name)}"]

    walker_requirements = requires(walker) or []
    for name in parser_packages:
        assert requirements_for(dependencies, name) == requirements_for(
            walker_requirements, name
        )

    assert requirements_for(dependencies, walker) == ["bashwalker==0.2.0"]
