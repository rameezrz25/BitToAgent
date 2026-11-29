"""Validate model-generated JSON against a caller-supplied schema."""

from typing import TypeVar

from pydantic import BaseModel, ValidationError

from bittoagent.errors import ModelError

Schema = TypeVar("Schema", bound=BaseModel)


def parse_structured(text: str, schema: type[Schema]) -> Schema:
    """Parse JSON with strict field validation and a controlled error."""
    try:
        return schema.model_validate_json(text, strict=True)
    except ValidationError as exc:
        raise ModelError("Model output did not match the requested JSON schema.") from exc
