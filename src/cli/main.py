import json

import cyclopts
from green_space_access.load_config import config_template
from green_space_access.main import run as run_workflow

from pathlib import Path

app = cyclopts.App()


@app.command
def get_config_template() -> None:
    """Print an editable JSON config template."""
    print(json.dumps(config_template(), indent=2))


@app.command
def run(
    config_path: Path,
    output_path: Path,
    region: str = None,
):
    run_workflow(config_path, output_path, region)

@app.command
def run_processing(
    config_path: Path,
    output_path: Path,
    region: str = None,
):
    run_processing(config_path, output_path, region)

@app.command
def run_analyse_data(access_data: Path):
    run_analyse_data(access_data)

if __name__ == "__main__":
    app()
