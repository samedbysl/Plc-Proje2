"""The expression tree. Only the parser needs to choose a concrete node class."""

import operator
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar

from context import Context, DivisionByZero, EngineError, Kind, Number, Value
from context import boolean, check_name, number


class Expr(ABC):
    @abstractmethod
    def evaluate(self, context: Context) -> Value:
        """Evaluate this node for one record."""

    @abstractmethod
    def validate(self) -> Kind | None:
        """Check the tree and return its known type, or None for a variable."""

    @abstractmethod
    def to_string(self) -> str:
        """Render this node in infix notation."""

    def evaluate_for_rule(self, context: Context) -> tuple[Value, Number | None]:
        """A root comparison can also report the quantity it compared."""
        return self.evaluate(context), None


def require_child(child: Expr, expected: Kind, where: str) -> None:
    if not isinstance(child, Expr):
        raise EngineError(f"{where} requires an expression child")
    actual = child.validate()
    if actual is not None and actual != expected:
        raise EngineError(f"{where} requires a {expected}, got {actual}")


@dataclass(frozen=True)
class NumberLiteral(Expr):
    value: Number

    def evaluate(self, context: Context) -> Number:
        return number(self.value, "Number literal")

    def validate(self) -> Kind:
        number(self.value, "Number literal")
        return "number"

    def to_string(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class BoolLiteral(Expr):
    value: bool

    def evaluate(self, context: Context) -> bool:
        return boolean(self.value, "Boolean literal")

    def validate(self) -> Kind:
        boolean(self.value, "Boolean literal")
        return "boolean"

    def to_string(self) -> str:
        return "TRUE" if self.value else "FALSE"


@dataclass(frozen=True)
class VariableExpr(Expr):
    name: str

    def evaluate(self, context: Context) -> Value:
        return context.get(self.name)

    def validate(self) -> None:
        check_name(self.name)

    def to_string(self) -> str:
        return self.name


@dataclass(frozen=True)
class BinaryExpr(Expr):
    left: Expr
    right: Expr
    symbol: ClassVar[str]
    operand_kind: ClassVar[Kind]
    result_kind: ClassVar[Kind]

    def validate(self) -> Kind:
        require_child(self.left, self.operand_kind, self.symbol)
        require_child(self.right, self.operand_kind, self.symbol)
        return self.result_kind

    def to_string(self) -> str:
        return f"({self.left.to_string()} {self.symbol} {self.right.to_string()})"


class ArithmeticExpr(BinaryExpr):
    operand_kind = result_kind = "number"

    @staticmethod
    @abstractmethod
    def calculate(left: Number, right: Number) -> Number:
        """Apply one arithmetic operator to checked operands."""

    def evaluate(self, context: Context) -> Number:
        left = number(self.left.evaluate(context), self.symbol)
        right = number(self.right.evaluate(context), self.symbol)
        try:
            return number(self.calculate(left, right), self.symbol)
        except OverflowError as error:
            raise EngineError(f"Numeric overflow in {self.symbol}") from error


class AddExpr(ArithmeticExpr):
    symbol = "+"
    calculate = staticmethod(operator.add)


class SubExpr(ArithmeticExpr):
    symbol = "-"
    calculate = staticmethod(operator.sub)


class MulExpr(ArithmeticExpr):
    symbol = "*"
    calculate = staticmethod(operator.mul)


class DivExpr(ArithmeticExpr):
    symbol = "/"

    @staticmethod
    def calculate(left: Number, right: Number) -> Number:
        if right == 0:
            raise DivisionByZero("Division by zero")
        return left / right


@dataclass(frozen=True)
class CompareExpr(BinaryExpr):
    symbol: str
    operand_kind = "number"
    result_kind = "boolean"
    operators: ClassVar = {
        "==": operator.eq, "!=": operator.ne, "<": operator.lt,
        "<=": operator.le, ">": operator.gt, ">=": operator.ge,
    }

    def validate(self) -> Kind:
        if self.symbol not in self.operators:
            raise EngineError(f"Unknown comparison '{self.symbol}'")
        return super().validate()

    def evaluate_for_rule(self, context: Context) -> tuple[bool, Number]:
        left = number(self.left.evaluate(context), self.symbol)
        right = number(self.right.evaluate(context), self.symbol)
        return self.operators[self.symbol](left, right), left

    def evaluate(self, context: Context) -> bool:
        result, _ = self.evaluate_for_rule(context)
        return result


class AndExpr(BinaryExpr):
    symbol = "AND"
    operand_kind = result_kind = "boolean"

    def evaluate(self, context: Context) -> bool:
        return boolean(self.left.evaluate(context), self.symbol) and boolean(
            self.right.evaluate(context), self.symbol
        )


class OrExpr(BinaryExpr):
    symbol = "OR"
    operand_kind = result_kind = "boolean"

    def evaluate(self, context: Context) -> bool:
        return boolean(self.left.evaluate(context), self.symbol) or boolean(
            self.right.evaluate(context), self.symbol
        )


@dataclass(frozen=True)
class NotExpr(Expr):
    child: Expr

    def validate(self) -> Kind:
        require_child(self.child, "boolean", "NOT")
        return "boolean"

    def evaluate(self, context: Context) -> bool:
        return not boolean(self.child.evaluate(context), "NOT")

    def to_string(self) -> str:
        return f"(NOT {self.child.to_string()})"
