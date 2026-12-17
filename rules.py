"""A named decision and the label it emits when its condition holds."""

from dataclasses import dataclass

from context import Context, DivisionByZero, EngineError, Number, boolean
from expressions import Expr, require_child


@dataclass(frozen=True)
class Decision:
    passed: bool
    computed: Number | None
    action: str | None


@dataclass(frozen=True)
class Rule:
    name: str
    expression: Expr
    action: str

    def __post_init__(self) -> None:
        require_child(self.expression, "boolean", f"Rule '{self.name}'")

    def evaluate(self, context: Context) -> Decision:
        try:
            value, computed = self.expression.evaluate_for_rule(context)
        except DivisionByZero as error:
            raise EngineError(f"{error} in expression {self.expression.to_string()}") from error
        passed = boolean(value, f"Rule '{self.name}'")
        return Decision(passed, computed, self.action if passed else None)
