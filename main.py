"""Command-line entry point for the COM2043 rule engine."""

import argparse
import sys
from pathlib import Path
from typing import TextIO

from context import EngineError, Number
from loader import InputData, load


def decimal_text(value: Number) -> str:
    # Formatting an integer as a float can lose precision or overflow.
    if type(value) is int:
        try:
            return f"{value}.00"
        except ValueError as error:
            raise EngineError("Computed integer exceeds the printable size") from error
    return f"{value:.2f}"


def run(data: InputData, output: TextIO) -> None:
    print("=== OBJECT-ORIENTED RULE EVALUATION ENGINE ===", file=output)
    print(f"\nLoaded {len(data.rules)} Rules:", file=output)
    for rule in data.rules:
        print(f"- {rule.name} : {rule.expression.to_string()}", file=output)
    if data.diagnostics:
        print("\n--- INPUT DIAGNOSTICS ---", file=output)
        for diagnostic in data.diagnostics:
            print(diagnostic, file=output)

    print("\n--- EVALUATING RECORDS ---", file=output)
    passed = failed = errors = 0
    for record_id, context in data.records:
        print(f"\n[RECORD {record_id}]", file=output)
        for rule in data.rules:
            try:
                decision = rule.evaluate(context)
                text = "TRUE" if decision.passed else "FALSE"
                if decision.computed is not None:
                    text += f" (Computed: {decimal_text(decision.computed)})"
                if decision.action is not None and decision.action != rule.name:
                    text += f" [Action: {decision.action}]"
                if decision.passed:
                    passed += 1
                else:
                    failed += 1
            except EngineError as error:
                text = f"ERROR: {error}"
                errors += 1
            print(f"{rule.name} -> {text}", file=output)

    print("\n=== SUMMARY ===", file=output)
    print(f"Records Evaluated : {len(data.records)}", file=output)
    print(f"Total Rule Checks : {passed + failed + errors} "
          f"(Passed: {passed}, Failed: {failed}, Errors: {errors})", file=output)


def main() -> int:
    cli = argparse.ArgumentParser(description="Evaluate prefix rules for each input record.")
    cli.add_argument("input", nargs="?", type=Path, default=Path(__file__).with_name("input.txt"),
                     help="path to an input file (default: bundled input.txt)")
    path = cli.parse_args().input
    try:
        with path.open(encoding="utf-8-sig") as source:
            data = load(source)
    except (OSError, UnicodeError) as error:
        print(f"Cannot read {path}: {error}", file=sys.stderr)
        return 2
    run(data, sys.stdout)
    return 1 if data.diagnostics else 0


if __name__ == "__main__":
    raise SystemExit(main())
