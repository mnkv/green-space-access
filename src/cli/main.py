import json
from pathlib import Path
from typing import Annotated

import cyclopts
from green_space_access import main as workflow
from green_space_access.load_config import config_template

app = cyclopts.App()


@app.command
def get_config_template() -> None:
    """Print an editable JSON config template."""
    print(json.dumps(config_template(), indent=2))


@app.command
def run(
    config_path: Path,
    output_path: Path,
    region: Annotated[str, cyclopts.Parameter(name="--region")],
):
    workflow.run(config_path, output_path, region)


@app.command
def run_processing(
    config_path: Path,
    output_path: Path,
    region: Annotated[str, cyclopts.Parameter(name="--region")],
):
    workflow.run_processing(config_path, output_path, region)


@app.command
def run_analyse_data(access_data: Path):
    workflow.run_analyse(access_data)


if __name__ == "__main__":
    app()
