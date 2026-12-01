from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

from control_traceability.load import LoadError, load_assessment
from control_traceability.models import Assessment
from control_traceability.report import GAP_MD, MATRIX_CSV, MATRIX_MD, write_reports
from control_traceability.validate import Issue, validate

_STRICT_CODES = frozenset({"overdue_poam", "expired_acceptance"})


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        assessment = load_assessment(args.directory)
    except LoadError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.as_of is not None:
        assessment = replace(assessment, as_of=args.as_of)

    if args.command == "build":
        return _build(assessment, args.output, strict=args.strict)
    if args.command == "validate":
        return _validate(assessment, strict=args.strict)
    raise AssertionError(args.command)


def cli(argv: list[str] | None = None) -> None:
    raise SystemExit(main(argv))


def _build(assessment: Assessment, output: Path, *, strict: bool) -> int:
    try:
        issues = write_reports(assessment, output)
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    _print_issues(issues)
    for name in (MATRIX_CSV, MATRIX_MD, GAP_MD):
        print(f"wrote {output / name}")
    _print_summary(assessment, issues)
    return _exit_code(issues, strict=strict)


def _validate(assessment: Assessment, *, strict: bool) -> int:
    issues = validate(assessment)
    _print_issues(issues)
    _print_summary(assessment, issues)
    return _exit_code(issues, strict=strict)


def _print_issues(issues: tuple[Issue, ...]) -> None:
    for issue in issues:
        print(f"{issue.severity}: {issue.code}: {issue.message}")


def _print_summary(assessment: Assessment, issues: tuple[Issue, ...]) -> None:
    errors = sum(issue.severity == "error" for issue in issues)
    overdue = sum(issue.code == "overdue_poam" for issue in issues)
    expired = sum(issue.code == "expired_acceptance" for issue in issues)
    print(
        f"{_counted(len(assessment.controls), 'control', 'controls')}, "
        f"{_counted(errors, 'error', 'errors')}, "
        f"{_counted(overdue, 'overdue milestone', 'overdue milestones')}, "
        f"{_counted(expired, 'expired acceptance', 'expired acceptances')}"
    )


def _counted(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def _exit_code(issues: tuple[Issue, ...], *, strict: bool) -> int:
    if any(issue.severity == "error" for issue in issues):
        return 1
    if strict and any(issue.code in _STRICT_CODES for issue in issues):
        return 1
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ctm",
        description=(
            "Build a control traceability matrix from a small assessment directory. "
            "The directory needs assessment.yaml, catalog.yaml, evidence.yaml, "
            "findings.yaml, and risks.yaml."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Write the matrix (CSV and Markdown) and a gap report")
    _add_common(build)
    build.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        help="Directory to write the matrix and gap report into",
    )

    validate_cmd = sub.add_parser(
        "validate",
        help="Check references, coverage, overdue milestones, and expired acceptances",
    )
    _add_common(validate_cmd)
    return parser


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path, help="Assessment directory")
    parser.add_argument(
        "--as-of",
        dest="as_of",
        type=_date_arg,
        help="Use this date instead of assessment.yaml as_of (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 when a milestone is overdue or an acceptance is expired",
    )


def _date_arg(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use YYYY-MM-DD") from exc
