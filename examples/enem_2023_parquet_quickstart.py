"""
Example: use publicdata as a library to download ENEM 2023 data, ingest it
as Parquet (instead of the default SQLite database), and then analyze it
with pandas.

Note: this downloads the full ENEM 2023 microdata zip file (multiple GB)
from INEP and extracts a large CSV from it, so it needs a good internet
connection, free disk space, and will take a while to run. Re-running the
script is cheap after the first run: both the download and the ingestion
steps skip work that is already done, unless `force=True` is passed.

Run with:
    uv run python examples/enem_2023_parquet_quickstart.py
"""

from pathlib import Path

import pandas as pd

from publicdata.enem import download, ingest
from publicdata.enem.configurations import get_enem_config

YEAR = 2023
LOCAL_DIR = Path("~/data/enem").expanduser()

# Columns for the exam's four objective test scores and the essay score.
SCORE_COLUMNS = [
    "NU_NOTA_CN",  # Natural Sciences
    "NU_NOTA_CH",  # Humanities
    "NU_NOTA_LC",  # Languages
    "NU_NOTA_MT",  # Mathematics
    "NU_NOTA_REDACAO",  # Essay
]


def main():
    # 1. Download the raw ENEM 2023 microdata zip.
    download.download_enem_data(
        local_dir=LOCAL_DIR,
        force_download=False,
        year=YEAR,
    )

    # 2. Extract the CSV from the zip and ingest it as a Parquet file.
    ingest.extract_and_ingest_enem(
        local_dir=LOCAL_DIR,
        force=False,
        year=YEAR,
        output_format="parquet",
    )

    # 3. Locate the Parquet file that was just created.
    config = get_enem_config()
    table_name = f"{config['enem']['table_name_prefix']}{YEAR}"
    parquet_path = (
        LOCAL_DIR / config["enem"]["local_parquet_dir"] / f"{table_name}.parquet"
    )

    # 4. Load it with pandas. Parquet lets us read only the columns we
    # need, which is much faster and lighter on memory than loading the
    # full ~140-column table.
    print(f"Loading {parquet_path}...")
    df = pd.read_parquet(parquet_path, columns=["NU_INSCRICAO", *SCORE_COLUMNS])
    print(f"{len(df):,} candidates loaded\n")

    # Rows with no scores are candidates absent from the exam.
    took_exam = df.dropna(subset=SCORE_COLUMNS)
    print(f"{len(took_exam):,} candidates completed all tests\n")

    print("Score summary:")
    print(took_exam[SCORE_COLUMNS].describe())


if __name__ == "__main__":
    main()
