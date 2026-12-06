"""Guard: experiments/core_loop_final imports nothing from outside itself at runtime.

Scans every .py under the package (AST, module-level and nested imports). Fails, listing file:line, when an import:
  - starts with `experiments.` but not `experiments.core_loop_final`, or
  - is the top-level `engine` package (the repo's engine/ folder, which is not vendored).

Exemptions (they compare against the old research loop `experiments.core_loop`, not runtime):
  - in sim.py, rapid_check.py, tests/test_sim.py, tests/test_mastery.py: imports of `experiments.core_loop`;
  - any import inside the body of a try that catches ImportError, or a pytest.importorskip call.
"""

from __future__ import annotations

import ast
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
OWN = "experiments.core_loop_final"
OLD_LOOP_FILES = {"sim.py", "rapid_check.py", "tests/test_sim.py", "tests/test_mastery.py"}


def _catches_import_error(handler: ast.ExceptHandler) -> bool:
    types = handler.type
    if types is None:
        return False
    names = [types] if not isinstance(types, ast.Tuple) else list(types.elts)
    return any(isinstance(t, ast.Name) and t.id == "ImportError" for t in names)


def _guarded_import_ids(tree: ast.AST) -> set[int]:
    """ids of import nodes that sit in the body of a try which catches ImportError."""
    guarded: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try) and any(_catches_import_error(h) for h in node.handlers):
            for stmt in node.body:
                for sub in ast.walk(stmt):
                    if isinstance(sub, (ast.Import, ast.ImportFrom)):
                        guarded.add(id(sub))
    return guarded


def _imported_modules(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
        return [node.module]
    return []


def _violations() -> list[str]:
    found: list[str] = []
    for path in sorted(PKG.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        rel = path.relative_to(PKG).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        guarded = _guarded_import_ids(tree)
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)) or id(node) in guarded:
                continue
            for module in _imported_modules(node):
                if module == "engine" or module.startswith("engine."):
                    bad = True
                elif module == "experiments" or module.startswith("experiments."):
                    own = module == OWN or module.startswith(OWN + ".")
                    old_loop = rel in OLD_LOOP_FILES and (
                        module == "experiments.core_loop" or module.startswith("experiments.core_loop.")
                    )
                    bad = not own and not old_loop
                else:
                    bad = False
                if bad:
                    found.append(f"experiments/core_loop_final/{rel}:{node.lineno}: import {module}")
    return found


def test_core_loop_final_imports_only_itself():
    problems = _violations()
    assert not problems, "imports from outside experiments/core_loop_final:\n" + "\n".join(problems)
