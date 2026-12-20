import ast
import sys
from pathlib import Path

DOMAIN_DIR = Path(__file__).resolve().parents[1] / "app" / "domain"


def test_domain_imports_only_stdlib_and_domain() -> None:
    for path in DOMAIN_DIR.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            else:
                continue
            for module in modules:
                if module.startswith("app."):
                    assert module.startswith("app.domain"), f"{path}: {module}"
                else:
                    assert module.split(".")[0] in sys.stdlib_module_names, (
                        f"{path}: {module}"
                    )
