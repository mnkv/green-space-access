import json
import sys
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
    *,
    overwrite: bool = False,
):
    """Write walking-access results. Analysis is not yet available.

    Parameters
    ----------
    overwrite
        Replace existing centroid_access results after processing succeeds.
    """
    try:
        result = workflow.run(config_path, output_path, region, overwrite=overwrite)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
    print(f"Processing complete: {result}. Analysis is not yet available.")


@app.command
def run_processing(
    config_path: Path,
    output_path: Path,
    region: Annotated[str, cyclopts.Parameter(name="--region")],
    *,
    overwrite: bool = False,
):
    """Write walking distances and population density to centroid_access.

    Parameters
    ----------
    overwrite
        Replace existing centroid_access results after processing succeeds.
    """
    try:
        result = workflow.run_processing(config_path, output_path, region, overwrite=overwrite)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
    print(f"Processing complete: {result}")


@app.command
def run_analyse_data(access_data: Path):
    """Analyse processed access data (currently unavailable)."""
    print(f"Analysis is not yet available for {access_data}.", file=sys.stderr)
    raise SystemExit(1)


if __name__ == "__main__":
    app()
