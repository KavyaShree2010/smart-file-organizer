"""Summarise a run on screen and save it as a report file."""

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from .core import DUPLICATE, ERROR, MOVED, SKIPPED


def summarize(results):
    actions = Counter(r.action for r in results)
    per_category = Counter(r.category for r in results if r.action == MOVED)
    return {
        "total_files": len(results),
        "moved": actions[MOVED],
        "duplicates": actions[DUPLICATE],
        "skipped": actions[SKIPPED],
        "errors": actions[ERROR],
        "per_category": dict(per_category.most_common()),
    }


def print_summary(summary, results, dry_run):
    verb = "Would move" if dry_run else "Moved"
    print()
    print("=" * 44)
    print(" Run summary" + ("  (DRY RUN - nothing changed)" if dry_run else ""))
    print("=" * 44)
    print(f" Files found     : {summary['total_files']}")
    print(f" {verb:<15} : {summary['moved']}")
    print(f" Duplicates      : {summary['duplicates']}")
    print(f" Skipped         : {summary['skipped']}")
    print(f" Errors          : {summary['errors']}")

    if summary["per_category"]:
        print("-" * 44)
        for category, count in summary["per_category"].items():
            print(f"   {category:<20} {count:>4}")

    problems = [r for r in results if r.action == ERROR]
    if problems:
        print("-" * 44)
        print(" Files that could not be processed:")
        for r in problems:
            print(f"   {r.name}: {r.message}")
    print("=" * 44)


def save_report(summary, results, source, dry_run, report_dir):
    """Write a JSON report with the summary and one entry per file."""
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = report_dir / f"report_{stamp}{'_dryrun' if dry_run else ''}.json"

    data = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "source_folder": str(source),
        "dry_run": dry_run,
        "summary": summary,
        "files": [r.__dict__ for r in results],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return path
