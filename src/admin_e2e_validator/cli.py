"""CLI for Admin E2E Validator."""

from __future__ import annotations

import argparse
import json
import sys

from .core import run_validation_suite, format_report


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="admin-validator",
        description="End-to-end validation for admin panels with evidence capture",
    )
    parser.add_argument("base_url", help="Base URL of the admin panel (e.g., http://localhost:3000)")
    parser.add_argument("--username", default="admin", help="Admin username")
    parser.add_argument("--password", default="admin", help="Admin password")
    parser.add_argument("--resources", nargs="+", default=["users", "posts", "categories"], help="Resources to validate CRUD for")
    parser.add_argument("--evidence-dir", default="./evidence", help="Directory to store evidence screenshots")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format")

    args = parser.parse_args()

    report = run_validation_suite(
        base_url=args.base_url,
        username=args.username,
        password=args.password,
        resources=tuple(args.resources),
        evidence_dir=args.evidence_dir,
    )

    if args.format == "text":
        print(format_report(report))
    else:
        print(json.dumps(report.to_dict(), indent=2))

    sys.exit(0 if report.all_passed else 1)


if __name__ == "__main__":
    main()
