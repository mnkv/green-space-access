"""Read workflow settings and check them against the packaged JSON Schema."""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


def _read_schema() -> dict[str, Any]:
    schema_file = files("green_space_access").joinpath("config.schema.json")
    return json.loads(schema_file.read_text(encoding="utf-8"))


def config_template() -> dict[str, Any]:
    """Build an editable configuration from the packaged schema."""
    schema = _read_schema()
    definitions = schema["$defs"]

    def template_value(field: dict[str, Any], name: str) -> Any:
        if "$ref" in field:
            definition = definitions[field["$ref"].removeprefix("#/$defs/")]
            properties = definition.get("properties", {}) | field.get("properties", {})
            field = definition | field | {"properties": properties}

        if "default" in field:
            return field["default"]
        if field["type"] == "object":
            return {
                key: template_value(value, key)
                for key, value in field["properties"].items()
            }
        if field["type"] == "string":
            return f"<{name}>"
        raise ValueError(f"No template value for {name!r} in the config schema")

    return template_value(schema, "config")


def load_config(path: str | Path) -> LoadConfig:
    """Load settings, validate their structure and fill in the distance default."""
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    schema = _read_schema()
    try:
        Draft202012Validator(schema).validate(data)
    except ValidationError as error:
        field = ".".join(str(part) for part in error.absolute_path) or "config"
        raise ValueError(f"{path}: {field}: {error.message}") from error

    distance = schema["properties"]["analysis"]["properties"]["max_walking_distance_m"]
    # Create the analysis section if absent, then fill in a missing distance.
    data.setdefault("analysis", {}).setdefault(
        "max_walking_distance_m", distance["default"]
    )
    return LoadConfig(data)


class LoadConfig:
    """Expose config keys and nested sections as attributes."""

    def __init__(self, data, depth=0, max_depth=10):
        if depth > max_depth:
            raise ValueError(f"Config nesting exceeds the maximum depth of {max_depth}")

        for key, value in data.items():
            if isinstance(value, dict):
                value = LoadConfig(value, depth + 1, max_depth)
            setattr(self, key, value)
