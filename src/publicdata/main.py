"""
publicdata - Downloading and ingesting Brazilian public data sources
"""

import os

import typer
from dotenv import load_dotenv
from rich.console import Console

from publicdata.enem import download, ingest

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command('download-enem')
def download_enem(
    local_dir: str = None,
    force_download: bool = False,
    year: int = None,
):
    """Download ENEM data

    Uses configuration from the config file to download the data.
    Please, setup the environment variable:
    ENEM_DATA_PATH
    pointing to the local directory where enem data should be,
    or specify the local-path parameter.
    Args:
        local_path (str): Local path to download the data.
        force_download (bool): Force download the data.
        year (int): Year of the data to download.
    """
    # Get the environment variable ENEM_DATA_DIR
    load_dotenv()
    if local_dir is None:
        local_dir = os.getenv("ENEM_DATA_DIR", None)

    console.print(f"Local dir: {local_dir}")
    download.download_enem_data(local_dir=local_dir,
                                force_download=force_download,
                                year=year)


@app.command('ingest-enem')
def ingest_enem(
    local_dir: str = None,
    force: bool = False,
    year: int = None,
    output_format: str = typer.Option(
        "sqlite",
        "--output-format",
        "-o",
        help="Output format: 'sqlite' or 'parquet'.",
    ),
):
    """Ingest ENEM data

    Uses configuration from the config file to ingest the data.
    Please, setup the environment variable:
    ENEM_DATA_PATH
    pointing to the local directory where enem data should be,
    or specify the local-path parameter.
    Args:
        local_path (str): Local path to downloa the data.
        force (bool): Force download the data.
        year (int): Year of the data to download.
        output_format (str): Output format, either "sqlite" or "parquet".
    """
    # Get the environment variable ENEM_DATA_DIR
    load_dotenv()
    if local_dir is None:
        local_dir = os.getenv("ENEM_DATA_DIR", None)
    console.print(f"Local dir: {local_dir}")
    ingest.extract_and_ingest_enem(
        local_dir=local_dir,
        force=force,
        year=year,
        output_format=output_format,
    )


@app.command('info-enem')
def info_enem(
    local_dir: str = None,
    output_format: str = typer.Option(
        "sqlite",
        "--output-format",
        "-o",
        help="Data format to inspect: 'sqlite' or 'parquet'.",
    ),
):
    """Print information about the ingested ENEM data"""
    load_dotenv()
    if local_dir is None:
        local_dir = os.getenv("ENEM_DATA_DIR", None)
    console.print(f"Local dir: {local_dir}")
    if output_format == 'parquet':
        table_info = ingest.enem_parquet_info(local_dir=local_dir)
    else:
        table_info = ingest.enem_database_info(local_dir=local_dir)
    console.print(table_info)


if __name__ == "__main__":
    app()
