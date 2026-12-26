# COM2043 Project 2 - Object-Oriented Expression & Rule Evaluation System

A Python rule engine that parses prefix expressions into reusable expression trees and evaluates each rule against every input record. It demonstrates recursive evaluation, encapsulation, inheritance, polymorphism, dynamic dispatch, and the Composite design pattern.

## Requirements

- Python 3.14.3 (tested version)
- Python standard library only; no additional packages are required.

## Running the project

Open a terminal in the project folder.

```bash
python main.py
python main.py input1.txt
python main.py input2.txt
```

The first command uses the instructor-provided `input.txt` by default. The other two commands use the custom e-commerce and robotics input files. You can also pass the path to another input file.

## Project structure

| File | Responsibility |
| --- | --- |
| `main.py` | Command-line interface, evaluation loop, and output summary |
| `expressions.py` | Abstract expression class and concrete expression subclasses |
| `context.py` | Record-specific variable bindings, type checks, and engine errors |
| `parser.py` | Converts prefix expressions into expression trees |
| `loader.py` | Reads input sections, builds rules and contexts, and reports malformed lines |
| `rules.py` | Rule validation, evaluation, and decision results |
| `input.txt` | Instructor-provided student evaluation example |
| `input1.txt` | Custom e-commerce test |
| `input2.txt` | Custom robotics telemetry test |
| `tests/` | Automated unit tests, additional input fixtures, and expected sample output |
| `Design_Report.pdf` | UML diagram, design decisions, error handling, test results, and division of work |

## Input format

An input file has two sections.

- `[RULES]`: Each line follows `RULE_NAME | PREFIX_EXPRESSION`. An optional third field specifies an action label: `RULE_NAME | PREFIX_EXPRESSION | ACTION`.
- `[RECORDS]`: Each line follows `RECORD_ID | key=value, key=value, ...`.

Prefix notation places an operator before its operands. Values can be integers, floating-point numbers, or booleans (`true` and `false`, case-insensitive). Lines starting with `#` are comments. The loader also supports the optional leading `Plaintext` header in the instructor's sample and record lines continued after a trailing comma.

Example:

```text
[RULES]
SCHOLARSHIP | AND ( >= gpa 3.50 ) ( >= credits 60 )

[RECORDS]
STU-01 | gpa=3.65, credits=72
```

This record satisfies both conditions, so the engine reports `SCHOLARSHIP -> TRUE`.

## Object-oriented design

The abstract `Expr` class provides the common interface `evaluate(context)`, `validate()`, and `to_string()`. It has 11 concrete subclasses:

| Category | Classes | Supported operations |
| --- | --- | --- |
| Leaf expressions | `NumberLiteral`, `BoolLiteral`, `VariableExpr` | Constants and variable lookup |
| Arithmetic | `AddExpr`, `SubExpr`, `MulExpr`, `DivExpr` | `+`, `-`, `*`, `/` |
| Comparison | `CompareExpr` | `==`, `!=`, `<`, `<=`, `>`, `>=` |
| Logical | `AndExpr`, `OrExpr`, `NotExpr` | `AND`, `OR`, `NOT` |

In the Composite pattern, child expressions are also `Expr` objects. Evaluation recursively calls their methods, and Python selects the correct implementation through dynamic dispatch. `BinaryExpr` shares validation and infix rendering among binary expressions, while `ArithmeticExpr` shares numeric evaluation.

The `Context` class encapsulates each record's bindings through `set(name, value)`, `get(name)`, and `has(name)`. A `Rule` holds a name, an expression tree, and an action label. A successful rule produces a decision with that action. The same rule tree is reused with a separate context for each record.

## Validation and error handling

Known structural and type errors are detected when rules are loaded. Record-dependent errors are checked during evaluation. Rules must produce boolean results.

- Undefined variables, division by zero, and runtime type mismatches are reported for the affected rule and record.
- Malformed input lines and invalid rules produce line-numbered diagnostics. Loading continues with valid rules and records.
- `AND` skips its right operand when its left operand is false. `OR` skips its right operand when its left operand is true.

The program returns exit code 0 for a valid input structure, 1 when loading reports input diagnostics, and 2 when the input file cannot be read. Individual rule evaluation errors appear in the summary and do not by themselves change the exit code.

## Tests and expected results

Run the additional fixtures and the automated unit tests:

```bash
python main.py tests/nested_and_short_circuit.txt
python main.py tests/errors_and_recovery.txt
python -m unittest discover -s tests -v
```

| Input file | Records | Checks | Passed | Failed | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| `input.txt` | 4 | 16 | 7 | 6 | 3 |
| `input1.txt` | 4 | 16 | 8 | 7 | 1 |
| `input2.txt` | 4 | 16 | 8 | 6 | 2 |
| `tests/nested_and_short_circuit.txt` | 3 | 9 | 5 | 4 | 0 |
| `tests/errors_and_recovery.txt` | 4 | 12 | 7 | 1 | 4 |

The engine prints the loaded rules in infix notation, followed by each record's rule results (`TRUE`, `FALSE`, or `ERROR`) and a summary. Numeric computed results are displayed to two decimal places where applicable.

A failed rule means its condition evaluated to false. The error counts in the table are intentional test cases. The malformed-input fixture reports six loading diagnostics and exits with code 1.

All 15 automated unit tests pass. They cover expression evaluation, short-circuit behavior, type checking, context isolation, malformed-input recovery, sample output matching, and command-line exit codes.

For further details, see [Design_Report.pdf](Design_Report.pdf).
