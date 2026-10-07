"""
Command-line interface (CLI) entry point for the VLSI Grader.
Usage:
    python -m grader.cli grade --problem mux2to1 --file path/to/solution.v
"""

import argparse
import sys
from grader.grader import run_submission


def main():
    parser = argparse.ArgumentParser(
        prog="grader",
        description="VLSI Platform Command-Line Grader"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Grade subcommand
    grade_parser = subparsers.add_parser("grade", help="Grade a Verilog code submission")
    grade_parser.add_argument(
        "--problem",
        "-p",
        required=True,
        help="ID of the problem to grade against (e.g. mux2to1)"
    )
    grade_parser.add_argument(
        "--file",
        "-f",
        required=True,
        help="Path to the Verilog solution file to grade"
    )
    grade_parser.add_argument(
        "--sandbox",
        action="store_true",
        help="Run submission inside locked-down Docker sandbox"
    )

    args = parser.parse_args()

    if args.command == "grade":
        if args.sandbox:
            from grader.sandbox import run_submission_sandboxed
            result = run_submission_sandboxed(problem_id=args.problem, user_code_path=args.file)
        else:
            result = run_submission(problem_id=args.problem, user_code_path=args.file)
        
        print("=" * 60)
        print(f"GRADER RESULT: {args.problem}")
        print("=" * 60)
        print(f"Status:     {result['status']}")
        print(f"Message:    {result['message']}")
        print(f"Runtime:    {result['runtime_ms']} ms")
        print("-" * 60)
        print("Details:")
        if result["details"]:
            print(result["details"])
        else:
            print("(No additional details)")
        print("=" * 60)

        # Exit code: 0 if PASS, non-zero if failed / error
        if result["status"] == "PASS":
            sys.exit(0)
        else:
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
