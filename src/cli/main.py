import cyclopts
from green_space_access.main import run as run_workflow

from pathlib import Path

app = cyclopts.App()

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
    