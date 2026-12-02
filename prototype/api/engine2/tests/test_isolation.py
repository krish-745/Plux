import ast
import re
from importlib.util import resolve_name
from pathlib import Path
from subprocess import run

from fastapi.routing import APIRoute

ROOT = Path(__file__).resolve().parents[4]
ENGINE2 = "prototype.api.engine2"
STORE_MODULES = {"engine", "events_v2", "shadow", "store", "triggers"}
P2_TABLE = re.compile(r"\bp2_[a-z][a-z_]*\b")


def _engine2_imports(tree, package):
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                module = resolve_name("." * node.level + module, package)
            if module == ENGINE2:
                yield from ((alias.name, node.lineno) for alias in node.names)
            elif module.startswith(f"{ENGINE2}."):
                yield module.split(".")[3], node.lineno
            elif module == "prototype.api":
                yield from (("*", node.lineno) for alias in node.names if alias.name == "engine2")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(f"{ENGINE2}."):
                    yield alias.name.split(".")[3], node.lineno
                elif alias.name == ENGINE2:
                    yield "*", node.lineno


def _api_routes(routes, prefix=""):
    for route in routes:
        if isinstance(route, APIRoute):
            yield f"{prefix}{route.path}", route.endpoint.__module__
        elif hasattr(route, "original_router"):
            # FastAPI versions with lazy includes keep the child router in app.routes.
            yield from _api_routes(route.original_router.routes, prefix + route.include_context.prefix)


def test_p2_reader_routes_use_admin_namespace():
    from prototype.api.main import app

    readers = set()
    for path, module in _api_routes(app.routes):
        # Main registers both surfaces and invokes the append and enqueue hooks.
        source_file = ROOT.joinpath(*module.split(".")).with_suffix(".py")
        if module == "prototype.api.main" or not source_file.is_file():
            continue
        source = ast.parse(source_file.read_text(encoding="utf-8"))
        if any(P2_TABLE.search(node.value) for node in ast.walk(source)
               if isinstance(node, ast.Constant) and isinstance(node.value, str)) or any(
            name in STORE_MODULES | {"*"} for name, _ in _engine2_imports(source, module.rpartition(".")[0])
        ):
            readers.add(path)

    exposed = sorted(path for path in readers if not path.startswith("/api/admin/"))
    assert not exposed, "p2 readers outside /api/admin/: " + ", ".join(exposed)
    assert {
        "/api/admin/engine2/{sid}/levels", "/api/admin/engine2/{sid}/evidence",
        "/api/admin/engine2/{sid}/state", "/api/admin/engine2/{sid}/next", "/api/admin/engine2/shadow",
    } <= readers


def test_student_surface_does_not_import_engine2_stores():
    violations = []
    for directory in ("prototype/api", "engine", "app", "experiments/prototype_1_3"):
        for file in sorted((ROOT / directory).rglob("*.py")):
            relative = file.relative_to(ROOT)
            if "engine2" in relative.parts or any(part.startswith("test") for part in relative.parts):
                continue
            source = ast.parse(file.read_text(encoding="utf-8"))
            package = ".".join(relative.parts[:-1])
            for name, line in _engine2_imports(source, package):
                if name not in STORE_MODULES | {"*"}:
                    continue
                if relative.as_posix() == "prototype/api/main.py" and name in {"events_v2", "shadow"}:
                    continue  # append-only telemetry and the gated shadow enqueue
                violations.append(f"{relative}:{line}: {name}")
    assert not violations, "\n".join(violations)


def test_main_uses_only_the_engine2_submit_hooks():
    source = ast.parse((ROOT / "prototype/api/main.py").read_text(encoding="utf-8"))
    access = {(node.value.id, node.attr) for node in ast.walk(source)
              if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
              and node.value.id in {"events_v2", "shadow"}}
    assert access == {("events_v2", "record_answer"), ("shadow", "record_submit_async")}


def test_no_student_surface_reads_p2_tables():
    result = run(
        ["git", "grep", "-n", "p2_", "--", "prototype/web", "prototype/api", "engine", "app",
         ":!prototype/api/engine2", ":!prototype/api/admin_shadow.py", ":!prototype/web/app/admin/engine2"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode in {0, 1}, result.stderr
    assert not result.stdout, result.stdout
