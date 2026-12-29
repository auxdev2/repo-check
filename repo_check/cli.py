"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .api import GitHub, GitHubError
from .checks import analyse, parse_repository

GREEN = "\033[32m"
RED = "\033[31m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _paint(text: str, colour: str, enabled: bool) -> str:
    return f"{colour}{text}{RESET}" if enabled else text


def render(report) -> str:
    colour = sys.stdout.isatty()
    lines = [
        f"{_paint(report.full_name, BOLD, colour)}  {_paint(report.html_url, DIM, colour)}",
        "",
        f"score: {report.score}/{report.max_score}",
        "",
    ]
    for check in report.checks:
        mark = _paint("pass", GREEN, colour) if check.passed else _paint("fail", RED, colour)
        points = f"{check.points:>2}/{check.weight:<2}"
        lines.append(f"  [{mark}] {check.label:<24} {points}")
        if not check.passed and check.hint:
            lines.append(f"         {_paint(check.hint, DIM, colour)}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="repo-check",
        description="Score a GitHub repository on the things people look for.",
    )
    parser.add_argument("repository", help="owner/name, or a github.com URL")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--token", help="GitHub token (or set GITHUB_TOKEN)")
    parser.add_argument(
        "--min-score",
        type=int,
        default=0,
        metavar="N",
        help="exit with status 1 when the score is below N",
    )
    parser.add_argument("--version", action="version", version=f"repo-check {__version__}")
    args = parser.parse_args(argv)

    try:
        full_name = parse_repository(args.repository)
        report = analyse(GitHub(token=args.token), full_name)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except GitHubError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(
            json.dumps(
                {
                    "repository": report.full_name,
                    "url": report.html_url,
                    "score": report.score,
                    "max_score": report.max_score,
                    "checks": [
                        {
                            "key": check.key,
                            "label": check.label,
                            "passed": check.passed,
                            "points": check.points,
                            "weight": check.weight,
                            "hint": check.hint,
                        }
                        for check in report.checks
                    ],
                },
                indent=2,
            )
        )
    else:
        print(render(report))

    if args.min_score and report.score < args.min_score:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
