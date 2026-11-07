"""Load config values from config.json"""

import json
from typing import List


def load_config(path):
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    return LoadConfig(data)


class LoadConfig:
    def __init__(self, data):
        for key, value in data.items():
            if isinstance(value, dict):
                value = LoadConfig(value)
            setattr(self, key, value)
