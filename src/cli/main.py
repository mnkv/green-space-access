import cyclopts
from green_space_access.load_config import load_config

app = cyclopts.App()

@app.command
def run(
    config_path,
    output_path
):

    config = load_config(config_path)
    print(config)

if __name__ == "__main__":
    app()
    