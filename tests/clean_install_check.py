"""
Smoke check for a clean install; not collected by pytest.

Run this with the python of a fresh venv that contains nothing but the built witchery wheel
(see the clean-install job in .github/workflows/su6.yml):

    uv build --wheel
    uv venv clean-venv
    uv pip install --python clean-venv dist/*.whl
    clean-venv/bin/python -I tests/clean_install_check.py

It fails when witchery (or the code it generates) imports something that is not installed with the wheel.
"""

import importlib.metadata
import importlib.util
import sys
from pathlib import Path


def main() -> None:
    # witchery has no runtime dependencies, so a really clean venv does not have typing_extensions.
    # If it is there, this check would not have caught the 0.3.1 bug, so refuse to pass.
    assert importlib.util.find_spec("typing_extensions") is None, "this venv is not clean"

    import witchery

    location = Path(witchery.__file__).resolve()
    assert "site-packages" in location.parts, f"expected the installed wheel, got {location}"

    # exercise the public helpers, including the generated code that gets exec'ed in the user's environment:
    code = "db.define_table('person', Field('name'))"
    missing = witchery.find_missing_variables(code)
    assert missing == {"db", "Field"}, missing

    namespace: dict[str, object] = {}
    exec(witchery.generate_magic_code(missing) + code, namespace)

    version = importlib.metadata.version("witchery")
    print(f"ok: witchery {version} imports from {location} on python {sys.version.split()[0]}")


if __name__ == "__main__":
    main()
