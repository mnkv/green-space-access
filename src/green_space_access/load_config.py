"""Read workflow settings and check them against the packaged JSON Schema."""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


def load_config(path: str | Path) -> LoadConfig:
    """Load settings, validate their structure and fill in the distance default."""
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    schema_file = files("green_space_access").joinpath("config.schema.json")
    schema = json.loads(schema_file.read_text(encoding="utf-8"))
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
