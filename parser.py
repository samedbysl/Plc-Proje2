"""Build an expression tree from prefix text; each operator consumes its own operands."""

import re
from collections import deque

from context import EngineError, Value, check_name, number
from expressions import (
    AddExpr, AndExpr, BoolLiteral, CompareExpr, DivExpr, Expr, MulExpr,
    NotExpr, NumberLiteral, OrExpr, SubExpr, VariableExpr,
)

_BINARY = {"+": AddExpr, "-": SubExpr, "*": MulExpr, "/": DivExpr, "AND": AndExpr, "OR": OrExpr}
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_MAX_DEPTH = 80


def literal(token: str) -> Value | None:
    upper = token.upper()
    if upper in ("TRUE", "FALSE"):
        return upper == "TRUE"
    if not _NUMBER.fullmatch(token):
        return None
    if "." in token or "e" in token.lower():
        return number(float(token), "Numeric literal")
    try:
        return int(token)
    except ValueError as error:
        raise EngineError("Integer literal exceeds the supported size") from error


def parse_expression(source: str) -> Expr:
    tokens = deque(re.findall(r"[()]|[^\s()]+", source))

    def read(depth: int) -> Expr:
        if depth > _MAX_DEPTH:
            raise EngineError(f"Expression nesting exceeds {_MAX_DEPTH}")
        if not tokens:
            raise EngineError("Expected an operand, reached end of expression")
        token = tokens.popleft()
        op = token.upper()
        if token == "(":
            child = read(depth + 1)
            if not tokens or tokens.popleft() != ")":
                raise EngineError("Expected ')' after grouped expression")
            return child
        if token == ")":
            raise EngineError("Unexpected ')' where an operand was required")
        if op == "NOT":
            return NotExpr(read(depth + 1))
        if op in _BINARY or op in CompareExpr.operators:
            left = read(depth + 1)
            right = read(depth + 1)
            if op in _BINARY:
                return _BINARY[op](left, right)
            return CompareExpr(left, right, op)
        value = literal(token)
        if type(value) is bool:
            return BoolLiteral(value)
        if value is not None:
            return NumberLiteral(value)
        check_name(token)
        return VariableExpr(token)

    root = read(0)
    if tokens:
        raise EngineError(f"Unexpected trailing token '{tokens[0]}'")
    return root
