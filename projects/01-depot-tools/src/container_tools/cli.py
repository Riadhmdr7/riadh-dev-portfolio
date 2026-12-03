"""Command line for the container number validator.

Examples:
    python -m container_tools CSQU3054383
    python -m container_tools "csqu 305438-3" TSTU0000015
    python -m container_tools --csv sample_data/containers.csv
    python -m container_tools --csv my.csv --column container

Exit codes: 0 = all valid, 1 = at least one invalid, 2 = usage / file error.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections.abc import Sequence
from pathlib import Path

from container_tools.iso6346 import ValidationResult, validate

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_ERROR = 2

DEFAULT_COLUMN = "container_no"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m container_tools",
        description="Validate shipping container numbers (ISO 6346).",
    )
    parser.add_argument(
        "numbers", nargs="*", metavar="NUMBER",
        help="container number(s) to check, e.g. CSQU3054383",
    )
    parser.add_argument(
        "--csv", type=Path, metavar="FILE",
        help="check every row of a CSV file (first row must be a header)",
    )
    parser.add_argument(
        "--column", default=DEFAULT_COLUMN,
        help=f"CSV column holding the container numbers (default: {DEFAULT_COLUMN})",
    )
    return parser


def format_result(result: ValidationResult, label: str = "") -> str:
    prefix = f"{label}: " if label else ""
    if result.is_valid:
        return f"{prefix}{result.number}  OK"
    return f"{prefix}{result.raw!r}  INVALID - {result.reason} ({result.detail})"


def check_numbers(numbers: Sequence[str]) -> int:
    results = [validate(n) for n in numbers]
    for result in results:
        print(format_result(result))
    return EXIT_OK if all(r.is_valid for r in results) else EXIT_INVALID


def check_csv(path: Path, column: str) -> int:
    try:
        # utf-8-sig strips the invisible BOM that Excel adds to "CSV UTF-8" files
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                print(f"error: {path} is empty", file=sys.stderr)
                return EXIT_ERROR
            if column not in reader.fieldnames:
                print(
                    f"error: column {column!r} not found in {path}. "
                    f"Columns are: {', '.join(reader.fieldnames)}. "
                    f"Use --column to pick one.",
                    file=sys.stderr,
                )
                return EXIT_ERROR

            valid = invalid = 0
            # Row 1 is the header, so data starts at row 2 (same as in Excel).
            for row_number, row in enumerate(reader, start=2):
                result = validate(row.get(column) or "")
                print(format_result(result, label=f"row {row_number}"))
                if result.is_valid:
                    valid += 1
                else:
                    invalid += 1
    except FileNotFoundError:
        print(f"error: file not found: {path}", file=sys.stderr)
        return EXIT_ERROR
    except UnicodeDecodeError:
        print(f"error: {path} is not UTF-8 text. Save it as 'CSV UTF-8'.", file=sys.stderr)
        return EXIT_ERROR

    print(f"\n{valid + invalid} rows: {valid} valid, {invalid} invalid")
    return EXIT_OK if invalid == 0 else EXIT_INVALID


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.csv and args.numbers:
        parser.error("give either numbers or --csv, not both")
    if args.csv:
        return check_csv(args.csv, args.column)
    if args.numbers:
        return check_numbers(args.numbers)
    parser.error("give a container number or --csv FILE")


if __name__ == "__main__":
    sys.exit(main())
