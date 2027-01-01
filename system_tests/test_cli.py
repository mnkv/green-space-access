import json
import subprocess
import pytest
from cli.main import app, workflow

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


@pytest.mark.parametrize("command", ["run", "run-processing"])
def test_processing_commands(command, monkeypatch, capsys):
    calls = []
    def process(config, output, region, *, overwrite):
        calls.append((region, overwrite))
        return "result"

    monkeypatch.setattr(workflow, "process_data", process)
    monkeypatch.setattr(workflow, "load_config", lambda path: {})
    with pytest.raises(SystemExit) as success:
        app([command, "config", "output", "--region", "Leeds", "--overwrite"])
    assert success.value.code == 0
    assert calls == [("Leeds", True)]
    assert "result" in capsys.readouterr().out
    with pytest.raises(SystemExit) as error:
        app([command, "config", "output"])
    assert error.value.code


@pytest.mark.parametrize("args", [
    ["run-analyse-data", "missing"],
    ["run", "missing", "out", "--region", "Leeds"],
])
def test_cli_errors(args, tmp_path):
    result = subprocess.run(
        ["green-space-access", *args], cwd=tmp_path, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "missing" in result.stderr
    assert "Traceback" not in result.stderr
