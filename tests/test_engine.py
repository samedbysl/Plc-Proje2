"""Run from the repository root: python -m unittest discover -s tests -v"""

from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from context import Context, EngineError
from expressions import AddExpr, BoolLiteral, CompareExpr, NumberLiteral
from loader import load
from main import run
from parser import parse_expression
from rules import Rule

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests"


def evaluate(source, **bindings):
    context = Context()
    for name, value in bindings.items():
        context.set(name, value)
    expr = parse_expression(source)
    expr.validate()
    return expr.evaluate(context)


def run_fixture(path):
    with path.open(encoding="utf-8-sig") as source:
        data = load(source)
    output = StringIO()
    run(data, output)
    return data, output.getvalue()


class ExpressionTests(unittest.TestCase):
    def test_arithmetic_order_literals_and_infix(self):
        tree = parse_expression(">= (+ (* -2 3) (/ (- 14 2) 4)) -3.0")
        self.assertEqual(tree.to_string(), "(((-2 * 3) + ((14 - 2) / 4)) >= -3.0)")
        self.assertEqual(tree.validate(), "boolean")
        self.assertIs(tree.evaluate(Context()), True)
        self.assertEqual(evaluate("+ .5 2e1"), 20.5)

    def test_every_comparison(self):
        for op, below, equal, above in [
            ("==", False, True, False), ("!=", True, False, True),
            ("<", True, False, False), ("<=", True, True, False),
            (">", False, False, True), (">=", False, True, True),
        ]:
            for x, result in [(1, below), (2, equal), (3, above)]:
                with self.subTest(op=op, x=x):
                    self.assertIs(evaluate(f"{op} x 2", x=x), result)

    def test_short_circuit_and_live_branches(self):
        self.assertIs(evaluate("AND FALSE (> (/ 1 0) 0)"), False)
        self.assertIs(evaluate("OR TRUE missing"), True)
        with self.assertRaisesRegex(EngineError, "Division by zero"):
            evaluate("AND TRUE (> (/ 1 0) 0)")
        with self.assertRaisesRegex(EngineError, "Undefined variable 'missing'"):
            evaluate("OR FALSE missing")

    def test_static_and_record_dependent_types(self):
        for source in ["AND 1 TRUE", "+ FALSE 2", "== TRUE FALSE", "OR TRUE 7", "NOT 0"]:
            with self.subTest(source=source), self.assertRaises(EngineError):
                parse_expression(source).validate()
        with self.assertRaisesRegex(EngineError, "requires a boolean"):
            evaluate("AND x TRUE", x=1)
        with self.assertRaisesRegex(EngineError, "requires a number"):
            evaluate("+ x 1", x=True)

    def test_invalid_trees_built_directly(self):
        for expr in (AddExpr(None, NumberLiteral(1)), BoolLiteral(1), NumberLiteral(True),
                     CompareExpr(NumberLiteral(1), NumberLiteral(2), "~")):
            with self.subTest(expr=expr), self.assertRaises(EngineError):
                expr.validate()

    def test_rule_result_and_action(self):
        with self.assertRaisesRegex(EngineError, "requires a boolean"):
            Rule("R", NumberLiteral(3), "ALLOW")
        rule = Rule("R", parse_expression("flag"), "ALLOW")
        context = Context()
        for value, action in [(True, "ALLOW"), (False, None)]:
            context.set("flag", value)
            self.assertEqual(rule.evaluate(context).action, action)
        context.set("flag", 1)
        with self.assertRaisesRegex(EngineError, "requires a boolean"):
            rule.evaluate(context)

    def test_computed_value_uses_one_lookup(self):
        class CountingContext(Context):
            reads = 0

            def get(self, name):
                self.reads += 1
                return super().get(name)

        context = CountingContext()
        context.set("x", 4)
        result = Rule("R", parse_expression(">= (* x 2) 8"), "ALLOW").evaluate(context)
        self.assertEqual((result.passed, result.computed, context.reads), (True, 8, 1))

    def test_invalid_input_and_numeric_range(self):
        for text in ["", "()", "+ 1", "+ 1 )", "(+ 1 2", "1 2", "@", "1e500",
                     "NOT " * 1000 + "TRUE"]:
            with self.subTest(source=text[:20]), self.assertRaises(EngineError):
                parse_expression(text)
        with self.assertRaises(EngineError):
            evaluate("* 1e308 1e308")

    def test_context_isolation_and_overwrite(self):
        first, second = Context(), Context()
        first.set("x", 0)
        self.assertTrue(first.has("x"))
        self.assertFalse(second.has("x"))
        first.set("x", False)
        self.assertIs(first.get("x"), False)
        with self.assertRaisesRegex(EngineError, "Undefined variable"):
            second.get("x")
        for name, value in [("not valid", 1), ("AND", 0), ("x", "12")]:
            with self.subTest(name=name), self.assertRaises(EngineError):
                first.set(name, value)


class FileTests(unittest.TestCase):
    def test_supplied_input_matches_every_output_line(self):
        data, output = run_fixture(ROOT / "input.txt")
        self.assertFalse(data.diagnostics)
        expected = (FIXTURES / "expected_output.txt").read_text(encoding="utf-8")
        self.assertEqual(output, expected)

    def test_nested_fixture(self):
        data, output = run_fixture(FIXTURES / "nested_and_short_circuit.txt")
        self.assertFalse(data.diagnostics)
        self.assertIn("Total Rule Checks : 9 (Passed: 5, Failed: 4, Errors: 0)", output)
        self.assertEqual(output.count("[Action: GRANT_ACCESS]"), 2)
        self.assertIn("WITHIN_BUDGET -> FALSE (Computed: 37.00)", output)

    def test_error_fixture_recovers(self):
        data, output = run_fixture(FIXTURES / "errors_and_recovery.txt")
        self.assertEqual([line.split(":")[0] for line in data.diagnostics],
                         ["Line 4", "Line 5", "Line 6", "Line 7", "Line 11", "Line 13"])
        self.assertIn("Undefined variable 'total'", output)
        self.assertIn("Division by zero", output)
        self.assertIn("[RECORD RECOVERED]\nQUOTIENT -> TRUE (Computed: 6.00)", output)
        self.assertIn("Total Rule Checks : 12 (Passed: 7, Failed: 1, Errors: 4)", output)

    def test_bad_wrapped_record_does_not_swallow_next_record(self):
        data = load(StringIO("[RULES]\nOK | TRUE\n[RECORDS]\nA | x=1,\nB | x=2\nC | y=3,"))
        self.assertEqual([name for name, _ in data.records], ["B"])
        self.assertEqual(len(data.diagnostics), 2)
        self.assertTrue(data.diagnostics[0].startswith("Line 4:"))
        self.assertTrue(data.diagnostics[1].startswith("Line 6:"))

    def test_sections_duplicates_and_empty_fields(self):
        data = load(StringIO("X | TRUE\n[RULES]\nX | TRUE\nX | FALSE\nY |\n[BAD]\nQ | TRUE\n"))
        self.assertEqual([rule.name for rule in data.rules], ["X"])
        self.assertEqual(len(data.diagnostics), 6)
        self.assertIn("Missing section [RECORDS]", data.diagnostics)
        records = load(StringIO("[RULES]\nOK | TRUE\n[RECORDS]\nA | x=false\nA | x=1\nB | x=str\n"))
        self.assertEqual(len(records.records), 1)
        self.assertEqual(len(records.diagnostics), 2)

    def test_cli_default_path_exit_codes_and_encoding(self):
        with tempfile.TemporaryDirectory() as folder:
            def cli(*args):
                return subprocess.run([sys.executable, "-B", str(ROOT / "main.py"), *args],
                                      cwd=folder, capture_output=True, text=True)

            self.assertEqual(cli().returncode, 0)
            self.assertEqual(cli(str(FIXTURES / "errors_and_recovery.txt")).returncode, 1)
            bad = Path(folder) / "bad.txt"
            self.assertEqual(cli(str(bad)).returncode, 2)
            bad.write_bytes(b"\xff")
            self.assertEqual(cli(str(bad)).returncode, 2)
            bad.write_text("[RULES]\nOK | TRUE\n[RECORDS]\nA | x=2\n", encoding="utf-8-sig")
            self.assertEqual(cli(str(bad)).returncode, 0)


if __name__ == "__main__":
    unittest.main()
