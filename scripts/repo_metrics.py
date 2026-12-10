"""Repository growth metrics and progress report generator for FinSight.

Reads actual Git commit history, GitHub PR counts (when `gh` is accessible),
and LOC metrics from `scripts/loc_counter.py` to generate an accurate report.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from loc_counter import analyze_repository


def _run_cmd(args: list[str], cwd: Path) -> str:
    try:
        res = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def collect_git_metrics(root: Path) -> dict[str, object]:
    """Collect commit count, branch list, and recent commits from local git."""
    commit_count_raw = _run_cmd(["git", "rev-list", "--count", "HEAD"], root)
    commit_count = int(commit_count_raw) if commit_count_raw.isdigit() else 0

    branches_raw = _run_cmd(["git", "branch", "--format=%(refname:short)"], root)
    branches = [b.strip() for b in branches_raw.splitlines() if b.strip()]

    recent_raw = _run_cmd(["git", "log", "-n", "15", "--oneline"], root)
    recent_commits = [line for line in recent_raw.splitlines() if line.strip()]

    pr_raw = _run_cmd(
        ["gh", "pr", "list", "--state", "all", "--limit", "200", "--json", "number,title,state,mergedAt"],
        root,
    )
    prs: list[dict] = []
    if pr_raw:
        try:
            prs = json.loads(pr_raw)
        except json.JSONDecodeError:
            prs = []

    merged_prs = [p for p in prs if p.get("state") == "MERGED" or p.get("mergedAt")]

    return {
        "commit_count": commit_count,
        "branches": branches,
        "recent_commits": recent_commits,
        "total_prs": len(prs),
        "merged_prs": len(merged_prs),
        "prs": prs,
    }


def generate_markdown_report(root: Path) -> str:
    """Build a truthful Markdown progress report from observed repository metrics."""
    loc, _ = analyze_repository(root)
    git_info = collect_git_metrics(root)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    commit_count = int(git_info["commit_count"])
    total_prs = int(git_info["total_prs"])
    merged_prs = int(git_info["merged_prs"])

    lines = [
        "# FinSight Repository Engineering Progress Report",
        "",
        f"Generated: {now}",
        "",
        "## Long-Term Target Progress",
        "",
        "| Target Metric | Current Actual | Long-Term Goal | Completion | Remaining |",
        "|---|---:|---:|---:|---:|",
        f"| Meaningful Source Code LOC | {loc.total_source_code_lines:,} | 500,000 | {loc.target_completion_pct:.2f}% | {max(0, 500_000 - loc.total_source_code_lines):,} |",
        f"| Git Commits | {commit_count:,} | 100 | {min(100.0, commit_count):.1f}% | {max(0, 100 - commit_count):,} |",
        f"| GitHub Pull Requests | {total_prs:,} | 100 | {min(100.0, total_prs):.1f}% | {max(0, 100 - total_prs):,} |",
        f"| Merged Pull Requests | {merged_prs:,} | 100 | {min(100.0, merged_prs):.1f}% | {max(0, 100 - merged_prs):,} |",
        "",
        "## Source LOC Breakdown by Area",
        "",
        f"- **Backend LOC**: {loc.backend_loc:,}",
        f"- **Frontend LOC**: {loc.frontend_loc:,}",
        f"- **ML Pipeline LOC**: {loc.ml_loc:,}",
        f"- **Automation Scripts LOC**: {loc.scripts_loc:,}",
        f"- **Test LOC (subset across areas)**: {loc.test_loc:,}",
        f"- **Config Lines**: {loc.config_lines:,}",
        f"- **Documentation Lines**: {loc.docs_lines:,}",
        f"- **Data / Generated Lines (excluded from source LOC)**: {loc.generated_or_data_lines:,}",
        "",
        "## Breakdown by Language",
        "",
        "| Language | Lines |",
        "|---|---:|",
    ]
    for lang, count in sorted(loc.by_language.items(), key=lambda x: -x[1]):
        lines.append(f"| {lang} | {count:,} |")

    lines.extend(["", "## Recent Commits", ""])
    for commit in git_info["recent_commits"]:
        lines.append(f"- `{commit}`")

    return "\n".join(lines) + "\n"


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    report = generate_markdown_report(root)
    out_path = root / "docs" / "reports" / "PROGRESS_REPORT.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
