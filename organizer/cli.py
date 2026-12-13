"""Command-line entry point: python -m organizer <folder> [options]"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

from .config import ConfigError, load_rules
from .core import Organizer
from .report import print_summary, save_report, summarize


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="organizer",
        description="Sort the files in a folder into category folders using configurable rules.",
    )
    parser.add_argument("folder", help="the folder to organise")
    parser.add_argument(
        "-c", "--config", help="path to a rules JSON file (default: rules.json)"
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="preview what would happen without moving anything",
    )
    parser.add_argument(
        "--report-dir",
        default="reports",
        help="where to save logs and run reports (default: ./reports)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="show detailed log messages"
    )
    return parser.parse_args(argv)


def setup_logging(report_dir, verbose):
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    log_file = report_dir / f"organizer_{datetime.now():%Y%m%d}.log"

    logger = logging.getLogger("organizer")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    # Full detail goes to the log file
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s")
    )

    # The console stays quiet unless --verbose is set
    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG if verbose else logging.WARNING)
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))

    logger.addHandler(file_handler)
    logger.addHandler(console)
    return log_file


def main(argv=None):
    args = parse_args(argv)

    try:
        rules = load_rules(args.config)
    except ConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    log_file = setup_logging(args.report_dir, args.verbose)

    try:
        organizer = Organizer(args.folder, rules, dry_run=args.dry_run)
        results = organizer.run()
    except NotADirectoryError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    summary = summarize(results)
    print_summary(summary, results, args.dry_run)
    report_path = save_report(
        summary, results, organizer.source, args.dry_run, args.report_dir
    )
    print(f"\nReport saved to {report_path}")
    print(f"Log saved to    {log_file}")

    if args.dry_run and summary["moved"] + summary["duplicates"]:
        print("\nThis was a preview. Run again without --dry-run to apply.")

    return 1 if summary["errors"] else 0
