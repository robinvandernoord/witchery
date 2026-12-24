"""
witchery declares no runtime dependencies, so it may only import from the standard library.

Version 0.3.1 imported typing_extensions without declaring it, which made `import witchery` fail in a clean venv.
The clean-install job in the CI workflow proves the built wheel imports; these tests catch the same mistake locally.
"""

import ast
import sys
import tomllib
from pathlib import Path

from src.witchery import generate_magic_code

ROOT = Path(__file__).parent.parent
PACKAGE = ROOT / "src" / "witchery"


def imported_top_level_modules(source: str) -> set[str]:
    modules = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module.split(".")[0])
    return modules


def test_no_runtime_dependencies_declared():
    # if this changes, the tests below (and tests/clean_install_check.py) need to allow the new dependency.
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert pyproject["project"]["dependencies"] == []


def test_package_only_imports_stdlib():
    files = list(PACKAGE.rglob("*.py"))
    assert files

    for file in files:
        third_party = imported_top_level_modules(file.read_text()) - sys.stdlib_module_names
        assert not third_party, f"{file.name} imports undeclared dependencies: {sorted(third_party)}"


def test_generated_magic_code_only_imports_stdlib(monkeypatch):
    code = generate_magic_code({"some_missing_variable"})

    third_party = imported_top_level_modules(code) - sys.stdlib_module_names
    assert not third_party, f"generated code imports undeclared dependencies: {sorted(third_party)}"

    # None in sys.modules makes `import typing_extensions` raise ImportError, like in a clean venv:
    monkeypatch.setitem(sys.modules, "typing_extensions", None)

    namespace: dict[str, object] = {}
    exec(code, namespace)  # nosec: B102
    assert not namespace["some_missing_variable"]
