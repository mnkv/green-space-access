""" Orchestrate functions."""
from green_space_access.load_config import load_config
from green_space_access.processing import process_data
from green_space_access.analysis import analyse_data
from pathlib import Path

def run(config_path, output_dir, region=None, *, overwrite=False):
    access_data = run_processing(config_path, output_dir, region, overwrite=overwrite)
    analyse_data(access_data)
    return access_data

def run_processing(config_path, output_dir, region=None, *, overwrite=False):
    config = load_config(config_path)
    return process_data(config, output_dir, region, overwrite=overwrite)

def run_analyse(access_data: Path):
    analyse_data(access_data)
