"""A named decision and the label it emits when its condition holds."""

from context import DivisionByZero, EngineError, boolean
from expressions import require_child


class Decision:
    def __init__(self, passed, computed, action):
        self.passed = passed
        self.computed = computed
        self.action = action


class Rule:
    def __init__(self, name, expression, action):
        require_child(expression, "boolean", f"Rule '{name}'")
        self.name = name
        self.expression = expression
        self.action = action

    def evaluate(self, context):
        try:
            value, computed = self.expression.evaluate_for_rule(context)
        except DivisionByZero as error:
            raise EngineError(f"{error} in expression {self.expression.to_string()}")
        passed = boolean(value, f"Rule '{self.name}'")
        return Decision(passed, computed, self.action if passed else None)
