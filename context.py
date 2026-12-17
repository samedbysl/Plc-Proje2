"""Record bindings and the value checks shared by expression nodes and the loader."""

import math
import re
from typing import Literal

Number = int | float
Value = Number | bool
Kind = Literal["number", "boolean"]

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
_RESERVED = {"AND", "OR", "NOT", "TRUE", "FALSE"}


class EngineError(ValueError):
    """An input or evaluation problem that can be reported to the user."""


class DivisionByZero(EngineError):
    """The runner adds the full rule expression to this diagnostic."""


def check_name(name: str) -> None:
    if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name) or name.upper() in _RESERVED:
        raise EngineError(f"Invalid variable name '{name}'")


def number(value: Value, where: str) -> Number:
    # bool inherits from int in Python. The rule language treats them separately.
    if type(value) not in (int, float):
        raise EngineError(f"{where} requires a number")
    if isinstance(value, float) and not math.isfinite(value):
        raise EngineError(f"{where} requires a finite number")
    return value


def boolean(value: Value, where: str) -> bool:
    if type(value) is not bool:
        raise EngineError(f"{where} requires a boolean")
    return value


class Context:
    def __init__(self) -> None:
        self._bindings: dict[str, Value] = {}

    def set(self, name: str, value: Value) -> None:
        check_name(name)
        if type(value) is not bool:
            number(value, name)
        self._bindings[name] = value

    def get(self, name: str) -> Value:
        if not self.has(name):
            raise EngineError(f"Undefined variable '{name}'")
        return self._bindings[name]

    def has(self, name: str) -> bool:
        return name in self._bindings
