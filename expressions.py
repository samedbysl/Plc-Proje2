"""The expression tree. Only the parser needs to choose a concrete node class."""

import operator
from abc import ABC, abstractmethod

from context import DivisionByZero, EngineError
from context import boolean, check_name, number


class Expr(ABC):
    @abstractmethod
    def evaluate(self, context):
        """Evaluate this node for one record."""

    @abstractmethod
    def validate(self):
        """Check the tree and return its known type, or None for a variable."""

    @abstractmethod
    def to_string(self):
        """Render this node in infix notation."""

    def evaluate_for_rule(self, context):
        """A root comparison can also report the quantity it compared."""
        return self.evaluate(context), None


def require_child(child, expected, where):
    if not isinstance(child, Expr):
        raise EngineError(f"{where} requires an expression child")
    actual = child.validate()
    if actual is not None and actual != expected:
        raise EngineError(f"{where} requires a {expected}, got {actual}")


class NumberLiteral(Expr):
    def __init__(self, value):
        self.value = value

    def evaluate(self, context):
        return number(self.value, "Number literal")

    def validate(self):
        number(self.value, "Number literal")
        return "number"

    def to_string(self):
        return str(self.value)


class BoolLiteral(Expr):
    def __init__(self, value):
        self.value = value

    def evaluate(self, context):
        return boolean(self.value, "Boolean literal")

    def validate(self):
        boolean(self.value, "Boolean literal")
        return "boolean"

    def to_string(self):
        return "TRUE" if self.value else "FALSE"


class VariableExpr(Expr):
    def __init__(self, name):
        self.name = name

    def evaluate(self, context):
        return context.get(self.name)

    def validate(self):
        check_name(self.name)

    def to_string(self):
        return self.name


class BinaryExpr(Expr):
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def validate(self):
        require_child(self.left, self.operand_kind, self.symbol)
        require_child(self.right, self.operand_kind, self.symbol)
        return self.result_kind

    def to_string(self):
        return f"({self.left.to_string()} {self.symbol} {self.right.to_string()})"


class ArithmeticExpr(BinaryExpr):
    operand_kind = result_kind = "number"

    @abstractmethod
    def calculate(self, left, right):
        """Apply one arithmetic operator to checked operands."""

    def evaluate(self, context):
        left = number(self.left.evaluate(context), self.symbol)
        right = number(self.right.evaluate(context), self.symbol)
        try:
            return number(self.calculate(left, right), self.symbol)
        except OverflowError:
            raise EngineError(f"Numeric overflow in {self.symbol}")


class AddExpr(ArithmeticExpr):
    symbol = "+"

    def calculate(self, left, right):
        return left + right


class SubExpr(ArithmeticExpr):
    symbol = "-"

    def calculate(self, left, right):
        return left - right


class MulExpr(ArithmeticExpr):
    symbol = "*"

    def calculate(self, left, right):
        return left * right


class DivExpr(ArithmeticExpr):
    symbol = "/"

    def calculate(self, left, right):
        if right == 0:
            raise DivisionByZero("Division by zero")
        return left / right


class CompareExpr(BinaryExpr):
    operand_kind = "number"
    result_kind = "boolean"
    operators = {
        "==": operator.eq, "!=": operator.ne, "<": operator.lt,
        "<=": operator.le, ">": operator.gt, ">=": operator.ge,
    }

    def __init__(self, left, right, symbol):
        super().__init__(left, right)
        self.symbol = symbol

    def validate(self):
        if self.symbol not in self.operators:
            raise EngineError(f"Unknown comparison '{self.symbol}'")
        return super().validate()

    def evaluate_for_rule(self, context):
        left = number(self.left.evaluate(context), self.symbol)
        right = number(self.right.evaluate(context), self.symbol)
        return self.operators[self.symbol](left, right), left

    def evaluate(self, context):
        result, _ = self.evaluate_for_rule(context)
        return result


class AndExpr(BinaryExpr):
    symbol = "AND"
    operand_kind = result_kind = "boolean"

    def evaluate(self, context):
        return boolean(self.left.evaluate(context), self.symbol) and boolean(
            self.right.evaluate(context), self.symbol
        )


class OrExpr(BinaryExpr):
    symbol = "OR"
    operand_kind = result_kind = "boolean"

    def evaluate(self, context):
        return boolean(self.left.evaluate(context), self.symbol) or boolean(
            self.right.evaluate(context), self.symbol
        )


class NotExpr(Expr):
    def __init__(self, child):
        self.child = child

    def validate(self):
        require_child(self.child, "boolean", "NOT")
        return "boolean"

    def evaluate(self, context):
        return not boolean(self.child.evaluate(context), "NOT")

    def to_string(self):
        return f"(NOT {self.child.to_string()})"
