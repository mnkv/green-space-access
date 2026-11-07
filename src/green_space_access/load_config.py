"""Load config values from config.json"""

import json
from typing import List


def load_config(path):
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    return LoadConfig(data)


class LoadConfig:
    def __init__(self, data, depth=0, max_depth=10):
        if depth > max_depth:
            raise ValueError(f"Config nesting exceeds the maximum depth of {max_depth}")

        for key, value in data.items():
            if isinstance(value, dict):
                value = LoadConfig(value, depth + 1, max_depth)
            setattr(self, key, value)
