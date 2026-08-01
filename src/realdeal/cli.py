"""realdeal command-line interface.

Exit code 0 when verification succeeded, 1 otherwise, so the CLI composes
with CI pipelines and pre-commit hooks.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from realdeal.api import verify, verify_code
from realdeal.reporting import render_report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="realdeal",
        description="Verify AI-generated code. Never trust the model.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    verify_parser = subparsers.add_parser(
        "verify", help="Generate output for a prompt via an LLM adapter and verify it"
    )
    verify_parser.add_argument("prompt", help="Prompt to send to the LLM adapter")
    verify_parser.add_argument("--llm", default="claude", help="LLM adapter name (default: claude)")
    verify_parser.add_argument("--retries", type=int, default=3, help="Max retries (default: 3)")
    verify_parser.add_argument("--no-tests", action="store_true", help="Skip requesting unit tests")
    verify_parser.add_argument(
        "--no-facts", action="store_true", help="Skip requesting fact verification"
    )
    verify_parser.add_argument(
        "--no-citations", action="store_true", help="Skip requesting citation verification"
    )

    check_parser = subparsers.add_parser(
        "check", help="Verify code you already have (a file, or '-' for stdin)"
    )
    check_parser.add_argument("path", help="Path to a Python file, or '-' to read stdin")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "verify":
        report = verify(
            prompt=args.prompt,
            llm=args.llm,
            run_tests=not args.no_tests,
            verify_facts=not args.no_facts,
            verify_citations=not args.no_citations,
            retries=args.retries,
        )
    else:
        if args.path == "-":
            code = sys.stdin.read()
            label = "stdin"
        else:
            path = Path(args.path)
            if not path.is_file():
                print(f"realdeal: file not found: {args.path}", file=sys.stderr)
                return 2
            code = path.read_text(encoding="utf-8")
            label = str(path)
        report = verify_code(code, label=label)

    print(render_report(report))
    return 0 if report.succeeded else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
