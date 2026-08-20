"""
Configuration files
"""
import os
from importlib.resources import files
from pathlib import Path

import toml


def get_enem_config():
    """Get the configuration for ENEM data.

    Returns:
        dict: A dictionary with the configuration.
    """
    # Load configuration file
    configuration_file = files("publicdata.enem.assets")\
            .joinpath("enemdata.toml")\
            .open("r")
    config = toml.load(configuration_file)
    return config


def expand_and_make_dir(local_dir : Path):
    """Expand user directory and create it if not exists."""
    local_dir = Path(local_dir).expanduser()

    # Check if the local path exists
    if not os.path.exists(local_dir):
        os.makedirs(
            local_dir,
            exist_ok=True,
        )
    return local_dir
