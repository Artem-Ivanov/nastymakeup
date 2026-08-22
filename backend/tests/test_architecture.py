import ast
from pathlib import Path

APP_ROOT = Path(__file__).parents[1] / "app"


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    from_imports = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    }
    direct_imports = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    return from_imports | direct_imports


def test_backend_uses_required_layer_packages() -> None:
    for package in ("views", "usecases", "services", "infrastructure"):
        assert (APP_ROOT / package / "__init__.py").is_file(), package

    for legacy_package in ("api", "repositories", "models"):
        assert not list((APP_ROOT / legacy_package).glob("*.py")), legacy_package
    assert not (APP_ROOT / "db.py").exists()


def test_endpoint_views_do_not_import_infrastructure() -> None:
    forbidden = ("app.infrastructure", "app.repositories", "app.models", "app.db")
    for path in (APP_ROOT / "views").glob("*.py"):
        if path.name == "dependencies.py":
            continue
        modules = imported_modules(path)
        assert not any(module.startswith(forbidden) for module in modules), path


def test_usecases_do_not_import_web_framework() -> None:
    for path in (APP_ROOT / "usecases").glob("*.py"):
        modules = imported_modules(path)
        assert not any(module.startswith(("fastapi", "starlette")) for module in modules), path


def test_services_do_not_import_web_framework() -> None:
    for path in (APP_ROOT / "services").glob("*.py"):
        modules = imported_modules(path)
        assert not any(module.startswith(("fastapi", "starlette")) for module in modules), path
