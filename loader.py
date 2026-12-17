"""Read the two input sections and keep line diagnostics alongside valid entries."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from context import Context, EngineError, check_name
from parser import literal, parse_expression
from rules import Rule


@dataclass
class InputData:
    rules: list[Rule] = field(default_factory=list)
    records: list[tuple[str, Context]] = field(default_factory=list)
    diagnostics: list[str] = field(default_factory=list)


def logical_lines(lines: Iterable[str]) -> Iterator[tuple[int, str]]:
    # The supplied PDF export wraps records after a comma and starts with "Plaintext".
    pending = ""
    start = 0
    in_records = False
    first = True
    for lineno, raw in enumerate(lines, 1):
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        if first and line == "Plaintext":
            first = False
            continue
        first = False
        if pending:
            if "|" not in line and not line.startswith("[") and "=" in line:
                line = pending + " " + line
                lineno = start
            else:
                yield start, pending
            pending = ""
        if line.startswith("["):
            in_records = line == "[RECORDS]"
        if in_records and "|" in line and line.endswith(","):
            pending, start = line, lineno
        else:
            yield lineno, line
    if pending:
        yield start, pending


def parse_record(body: str) -> Context:
    context = Context()
    for pair in body.split(","):
        name, separator, token = pair.partition("=")
        name, token = name.strip(), token.strip()
        if not separator or not token:
            raise EngineError("Expected a key=value binding")
        check_name(name)
        if context.has(name):
            raise EngineError(f"Duplicate binding '{name}'")
        value = literal(token)
        if value is None:
            raise EngineError(f"Invalid value '{token}' for '{name}'")
        context.set(name, value)
    return context


def load(lines: Iterable[str]) -> InputData:
    data = InputData()
    sections = {"[RULES]", "[RECORDS]"}
    seen_sections: set[str] = set()
    names: dict[str, set[str]] = {section: set() for section in sections}
    section = ""
    for lineno, line in logical_lines(lines):
        try:
            if line.startswith("["):
                section = line
                if section not in sections:
                    raise EngineError(f"Unknown section '{line}'")
                if section in seen_sections:
                    raise EngineError(f"Repeated section '{line}'")
                seen_sections.add(section)
                continue
            if section not in sections:
                raise EngineError("Entry outside [RULES] or [RECORDS]")
            parts = [part.strip() for part in line.split("|")]
            if len(parts) < 2 or not all(parts):
                raise EngineError("Expected non-empty fields separated by '|'")
            name, body = parts[:2]
            if name in names[section]:
                raise EngineError(f"Duplicate name '{name}' in {section}")
            if section == "[RULES]":
                if len(parts) > 3:
                    raise EngineError("Expected NAME | EXPRESSION or NAME | EXPRESSION | ACTION")
                action = parts[2] if len(parts) == 3 else name
                data.rules.append(Rule(name, parse_expression(body), action))
            else:
                if len(parts) != 2:
                    raise EngineError("Expected ID | key=value, ...")
                data.records.append((name, parse_record(body)))
            names[section].add(name)
        except EngineError as error:
            data.diagnostics.append(f"Line {lineno}: {error}")
    for missing in sorted(sections - seen_sections):
        data.diagnostics.append(f"Missing section {missing}")
    return data
