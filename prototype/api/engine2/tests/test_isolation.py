from pathlib import Path
from subprocess import run


def test_no_student_surface_reads_p2_tables():
    root = Path(__file__).resolve().parents[4]
    result = run(
        ["git", "grep", "-n", "p2_", "--", "prototype/web", "prototype/api", "engine", "app",
         ":!prototype/api/engine2", ":!prototype/api/admin_shadow.py", ":!prototype/web/app/admin/engine2"],
        cwd=root, capture_output=True, text=True, check=False,
    )
    assert result.returncode in {0, 1}, result.stderr
    assert not result.stdout, result.stdout
