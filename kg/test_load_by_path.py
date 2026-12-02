"""The prototype loads load_pg by file path, with kg/ not on sys.path: the imports it makes later must still work."""
import subprocess
import sys
from pathlib import Path

LOAD_PG = Path(__file__).resolve().parent / "load_pg.py"
CODE = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("funda_load_pg", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
import release, hint_check  # what stamp() and hints() import
assert release.latest()[0] > 0 and module.hints()
"""


def test_load_pg_loads_by_file_path(tmp_path):
    run = subprocess.run([sys.executable, "-I", "-c", CODE, str(LOAD_PG)], cwd=tmp_path, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr[-1500:]
