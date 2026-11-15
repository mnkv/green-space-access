import cyclopts
from green_space_access.main import run

from pathlib import Path

app = cyclopts.App()

@app.command
def run(
    config_path: Path,
    output_path: Path, 
    region: str =None
):

    run(config_path, output_path, region)

if __name__ == "__main__":
    app()
    