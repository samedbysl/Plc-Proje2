import math
import re

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
_RESERVED = {"AND", "OR", "NOT", "TRUE", "FALSE"}

class EngineError(ValueError):
    pass

class DivisionByZero(EngineError):
    pass

def check_name(name):
    if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name) or name.upper() in _RESERVED:
        raise EngineError(f"Invalid variable name '{name}'")

def number(value, where):
    if type(value) not in (int, float):
        raise EngineError(f"{where} requires a number")
    if isinstance(value, float) and not math.isfinite(value):
        raise EngineError(f"{where} requires a finite number")
    return value

def boolean(value, where):
    if type(value) is not bool:
        raise EngineError(f"{where} requires a boolean")
    return value

class Context:
    def __init__(self):
        self._bindings = {}

    def set(self, name, value):
        check_name(name)
        if type(value) is not bool:
            number(value, name)
        self._bindings[name] = value

    def get(self, name):
        if not self.has(name):
            raise EngineError(f"Undefined variable '{name}'")
        return self._bindings[name]

    def has(self, name):
        return name in self._bindings
