"""Accurate Source Lines of Code (LOC) measurement utility for FinSight.

Excludes dependency, build, cache, VCS, and generated artifact directories
so metrics reflect genuine engineering output only.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    ".next",
    "out",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    "htmlcov",
    "coverage",
    "playwright-report",
    "test-results",
    ".idea",
    ".vscode",
}

VENDOR_OR_GENERATED_DIRS = {
    "data",
    "ml/models",
}

EXTENSION_LANGUAGE_MAP = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".css": "CSS",
    ".scss": "CSS",
    ".sql": "SQL",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".json": "JSON",
    ".md": "Markdown",
    ".sh": "Shell",
    ".ps1": "PowerShell",
    ".ini": "Config",
    ".toml": "Config",
    ".txt": "Text",
}

CODE_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".css", ".scss", ".sql", ".sh", ".ps1"}
CONFIG_EXTENSIONS = {".yml", ".yaml", ".json", ".ini", ".toml"}
DOC_EXTENSIONS = {".md", ".txt"}


@dataclass
class FileMetric:
    """Line counts for an individual repository file."""

    path: str
    language: str
    area: str
    is_test: bool
    total_lines: int
    non_empty_lines: int
    code_lines: int


@dataclass
class LocSummary:
    """Aggregated repository LOC breakdown."""

    total_source_code_lines: int = 0
    total_source_non_empty_lines: int = 0
    total_source_all_lines: int = 0
    frontend_loc: int = 0
    backend_loc: int = 0
    ml_loc: int = 0
    scripts_loc: int = 0
    test_loc: int = 0
    docs_lines: int = 0
    config_lines: int = 0
    generated_or_data_lines: int = 0
    by_language: dict[str, int] = field(default_factory=dict)
    file_count: int = 0
    target_loc: int = 500_000
    target_completion_pct: float = 0.0


def _is_excluded(rel_parts: tuple[str, ...]) -> bool:
    return any(part in EXCLUDED_DIRS for part in rel_parts)


def _is_generated_or_data(rel_posix: str) -> bool:
    for prefix in VENDOR_OR_GENERATED_DIRS:
        if rel_posix == prefix or rel_posix.startswith(prefix + "/"):
            return True
    return False


def _classify_area(rel_posix: str) -> str:
    if rel_posix.startswith("frontend/"):
        return "frontend"
    if rel_posix.startswith("backend/"):
        return "backend"
    if rel_posix.startswith("ml/"):
        return "ml"
    if rel_posix.startswith("scripts/"):
        return "scripts"
    if rel_posix.startswith("docs/"):
        return "docs"
    return "root"


def _is_test_file(rel_posix: str) -> bool:
    lower = rel_posix.lower()
    name = lower.rsplit("/", 1)[-1]
    return (
        "/tests/" in lower
        or "/__tests__/" in lower
        or name.startswith("test_")
        or ".test." in name
        or ".spec." in name
    )


def count_file_lines(file_path: Path, language: str) -> tuple[int, int, int]:
    """Return (total_lines, non_empty_lines, code_lines) for a text file."""
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0, 0, 0

    lines = content.splitlines()
    total = len(lines)
    non_empty = 0
    code = 0
    in_block_comment = False

    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped:
            continue
        non_empty += 1

        if language == "Python":
            if stripped.startswith("#"):
                continue
            code += 1
        elif language in {"TypeScript", "JavaScript", "CSS"}:
            if in_block_comment:
                if "*/" in stripped:
                    in_block_comment = False
                continue
            if stripped.startswith("/*"):
                if "*/" not in stripped:
                    in_block_comment = True
                continue
            if stripped.startswith("//"):
                continue
            code += 1
        elif language == "SQL":
            if stripped.startswith("--"):
                continue
            code += 1
        else:
            if stripped.startswith("#"):
                continue
            code += 1

    return total, non_empty, code


def analyze_repository(root: Path) -> tuple[LocSummary, list[FileMetric]]:
    """Walk the repository and compute accurate LOC metrics."""
    summary = LocSummary()
    metrics: list[FileMetric] = []

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue

        rel = path.relative_to(root)
        rel_posix = rel.as_posix()

        if _is_excluded(rel.parts):
            continue

        if _is_generated_or_data(rel_posix):
            try:
                line_count = len(path.read_text(encoding="utf-8", errors="ignore").splitlines())
            except OSError:
                line_count = 0
            summary.generated_or_data_lines += line_count
            continue

        ext = path.suffix.lower()
        if path.name == "Dockerfile" or ext == ".dockerfile":
            language = "Docker"
            ext_category = "code"
        elif ext in EXTENSION_LANGUAGE_MAP:
            language = EXTENSION_LANGUAGE_MAP[ext]
            if ext in CODE_EXTENSIONS:
                ext_category = "code"
            elif ext in CONFIG_EXTENSIONS:
                ext_category = "config"
            else:
                ext_category = "docs"
        else:
            continue

        total, non_empty, code = count_file_lines(path, language)
        area = _classify_area(rel_posix)
        is_test = _is_test_file(rel_posix)

        metrics.append(
            FileMetric(
                path=rel_posix,
                language=language,
                area=area,
                is_test=is_test,
                total_lines=total,
                non_empty_lines=non_empty,
                code_lines=code,
            )
        )
        summary.file_count += 1

        if ext_category == "code":
            summary.total_source_code_lines += code
            summary.total_source_non_empty_lines += non_empty
            summary.total_source_all_lines += total
            summary.by_language[language] = summary.by_language.get(language, 0) + code

            if area == "frontend":
                summary.frontend_loc += code
            elif area == "backend":
                summary.backend_loc += code
            elif area == "ml":
                summary.ml_loc += code
            elif area == "scripts":
                summary.scripts_loc += code

            if is_test:
                summary.test_loc += code
        elif ext_category == "config":
            summary.config_lines += non_empty
            summary.by_language[language] = summary.by_language.get(language, 0) + non_empty
        else:
            summary.docs_lines += non_empty
            summary.by_language[language] = summary.by_language.get(language, 0) + non_empty

    summary.target_completion_pct = round(
        (summary.total_source_code_lines / summary.target_loc) * 100, 4
    )
    return summary, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Count meaningful LOC in FinSight repository.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true", help="Output JSON summary.")
    args = parser.parse_args()

    summary, _ = analyze_repository(args.root)
    if args.json:
        print(json.dumps(asdict(summary), indent=2))
        return

    print("=== FinSight Meaningful LOC Report ===")
    print(f"Files analyzed        : {summary.file_count}")
    print(f"Total source code LOC : {summary.total_source_code_lines:,}")
    print(f"  - Backend LOC       : {summary.backend_loc:,}")
    print(f"  - Frontend LOC      : {summary.frontend_loc:,}")
    print(f"  - ML pipeline LOC   : {summary.ml_loc:,}")
    print(f"  - Scripts LOC       : {summary.scripts_loc:,}")
    print(f"  - Test LOC (subset) : {summary.test_loc:,}")
    print(f"Config non-empty lines: {summary.config_lines:,}")
    print(f"Docs non-empty lines  : {summary.docs_lines:,}")
    print(f"Data/generated lines  : {summary.generated_or_data_lines:,}")
    print(f"Target (500,000 LOC)  : {summary.target_completion_pct:.4f}%")
    print("\nBy Language:")
    for lang, count in sorted(summary.by_language.items(), key=lambda x: -x[1]):
        print(f"  {lang:<14} {count:,}")


if __name__ == "__main__":
    main()
