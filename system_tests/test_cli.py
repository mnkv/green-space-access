import json
import subprocess

from green_space_access.load_config import load_config


def test_get_config_template(tmp_path):
    result = subprocess.run(
        ["green-space-access", "get-config-template"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    template = json.loads(result.stdout)
    assert template["analysis"]["max_walking_distance_m"] == 800
    assert template["population_density"]["units"]

    config_path = tmp_path / "config.json"
    config_path.write_text(result.stdout, encoding="utf-8")
    load_config(config_path)
