"""Tests for repository LOC counting and automation scripts."""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from loc_counter import analyze_repository, count_file_lines  # noqa: E402


def test_count_file_lines_python_ignores_comments_and_blanks(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    sample.write_text(
        "# header comment\n\ndef add(a, b):\n    # inline\n    return a + b\n\n",
        encoding="utf-8",
    )
    total, non_empty, code = count_file_lines(sample, "Python")
    assert total == 6
    assert non_empty == 4
    assert code == 2


def test_analyze_repository_excludes_vendor_and_counts_areas(tmp_path: Path) -> None:
    (tmp_path / "backend" / "app").mkdir(parents=True)
    (tmp_path / "frontend" / "src").mkdir(parents=True)
    (tmp_path / "node_modules" / "pkg").mkdir(parents=True)
    (tmp_path / "backend" / "app" / "main.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
    (tmp_path / "frontend" / "src" / "app.tsx").write_text("export const A = 1;\n", encoding="utf-8")
    (tmp_path / "node_modules" / "pkg" / "index.js").write_text("var z = 9;\n" * 100, encoding="utf-8")

    summary, _ = analyze_repository(tmp_path)
    assert summary.backend_loc == 2
    assert summary.frontend_loc == 1
    assert summary.total_source_code_lines == 3
    assert summary.by_language["Python"] == 2
    assert summary.by_language["TypeScript"] == 1
