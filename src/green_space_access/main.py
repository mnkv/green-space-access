""" Orchestrate functions."""
from green_space_access.load_config import load_config
from green_space_access.processing import process_data
from green_space_access.analysis import analyse_data

def run(config_path, output_dir):
    config = load_config(config_path)
    process_data(config, output_dir)
    analyse_data(config, output_dir)