"""Syntax check and JSON Schema check with the four result types of SPEC.md 7.3."""

from dataclasses import dataclass

from jsonschema import Draft202012Validator
from jsonschema.validators import validator_for

from . import documents

VALID = "valid"
SYNTAX_ERROR = "syntax_error"
SCHEMA_ERROR = "schema_error"
NO_SCHEMA = "no_schema"


@dataclass(frozen=True)
class Result:
    kind: str
    line: int | None = None
    path: str = ""
    message: str = ""

    @property
    def ok(self) -> bool:
        """True when the document may be used (valid, or nothing to check against)."""
        return self.kind in (VALID, NO_SCHEMA)

    @property
    def text(self) -> str:
        """The validation line as shown below an editor."""
        if self.kind == VALID:
            return "✅ Valid"
        if self.kind == SYNTAX_ERROR:
            return f"❌ Syntax error, line {self.line}: {self.message}"
        if self.kind == SCHEMA_ERROR:
            return f"❌ Schema error, line {self.line} ({self.path}): {self.message}"
        return "ℹ️ No schema referenced"


def _first_error(text: str, fmt: str, errors) -> Result:
    found = []
    for error in errors:
        path = list(error.absolute_path)
        line = documents.line_of(text, fmt, path)
        found.append((line, [str(p) for p in path], error.message))
    if not found:
        return Result(VALID)
    line, path, message = min(found, key=lambda item: (item[0], item[1]))
    return Result(SCHEMA_ERROR, line, ".".join(path) or "(root)", message)


def validate(text: str, fmt: str, schema: dict | None) -> Result:
    """Check an instance document. schema None means the document references no schema."""
    try:
        data = documents.parse(text, fmt)
    except documents.DocumentError as e:
        return Result(SYNTAX_ERROR, e.line, message=e.message)
    if schema is None:
        return Result(NO_SCHEMA)
    validator = validator_for(schema, default=Draft202012Validator)(schema)
    return _first_error(text, fmt, validator.iter_errors(data))


def validate_schema_document(text: str, fmt: str) -> Result:
    """Check a schema document against the JSON Schema meta schema."""
    try:
        data = documents.parse(text, fmt)
    except documents.DocumentError as e:
        return Result(SYNTAX_ERROR, e.line, message=e.message)
    meta = validator_for(data, default=Draft202012Validator)
    return _first_error(text, fmt, meta(meta.META_SCHEMA).iter_errors(data))
