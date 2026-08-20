"""Module for ingesting data into the database."""

import os
import sqlite3
import zipfile
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from tqdm import tqdm

from publicdata.enem.configurations import get_enem_config, expand_and_make_dir

OUTPUT_FORMATS = ('sqlite', 'parquet')


def extract_file_from_zip(
    zipfile_path: str,
    filename: str,
    local_dir: str,
    force: bool = False,
):
    """
    Extract a file from a zip file.

    Args:
        zipfile (str): Path to the zip file.
        filename (str): Name of the file to extract.
        local_dir (str): Local directory to save the extracted file.
    """
    local_dir = expand_and_make_dir(local_dir)

    # Check if the zip file exists
    if not os.path.exists(zipfile_path):
        raise FileNotFoundError(f"Zip file {zipfile_path} not found.")

    # Check if the file already exists
    local_path = Path(local_dir) / filename
    if os.path.exists(local_path) and not force:
        print(f"File {filename} already exists in {local_dir}")
        return local_dir / filename

    # Extract the file from the zip file
    with zipfile.ZipFile(zipfile_path, 'r') as zip_ref:
        zip_ref.extract(filename, local_dir)

    print(f"File {filename} extracted to {local_dir}")
    return local_dir / filename


def ingest_enem_csv_file(
    csv_file: str,
    database_file: str,
    table_name: str,
    force: bool = False,
):
    """
    Ingest CSV datafile into the database.
    """

    # Connect to the SQLite database
    conn = sqlite3.connect(database_file)

    # Check if the table exists in the database
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?;",
        (table_name, ))
    if cursor.fetchone() is not None:
        if not force:
            print(
                f"Table {table_name} already exists in the database. Skipping."
            )
            return
        print(
            f"Table {table_name} already exists in the database. Dropping it.")
        cursor.execute(f"DROP TABLE {table_name};")
        conn.commit()

    # Read CSV in chunks and insert into database
    chunk_size = 10000
    for chunk in tqdm(
            pd.read_csv(csv_file,
                        sep=';',
                        decimal=',',
                        encoding='latin1',
                        chunksize=chunk_size)):
        chunk.to_sql(
            table_name,
            conn,
            if_exists='append',
            index=False,
        )

    # Commit and close connection
    conn.commit()
    conn.close()
    print(f"Data ingested into {table_name} table in {database_file}")


def ingest_enem_csv_file_to_parquet(
    csv_file: str,
    output_dir: str,
    table_name: str,
    force: bool = False,
):
    """
    Ingest CSV datafile into a Parquet file.
    """
    output_dir = expand_and_make_dir(output_dir)
    parquet_path = Path(output_dir) / f"{table_name}.parquet"

    if parquet_path.exists() and not force:
        print(f"File {parquet_path} already exists. Skipping.")
        return

    # Read CSV in chunks and write into a single Parquet file
    chunk_size = 10000
    writer = None
    try:
        for chunk in tqdm(
                pd.read_csv(csv_file,
                            sep=';',
                            decimal=',',
                            encoding='latin1',
                            chunksize=chunk_size)):
            table = pa.Table.from_pandas(chunk, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(parquet_path, table.schema)
            else:
                # Later chunks may infer slightly different types
                # (e.g. int vs float when NaNs only appear later).
                table = table.cast(writer.schema)
            writer.write_table(table)
    finally:
        if writer is not None:
            writer.close()

    print(f"Data ingested into {parquet_path}")


def extract_and_ingest_enem(
    local_dir: str,
    force: bool = False,
    year: int = None,
    output_format: str = 'sqlite',
):
    """Ingest all ENEM data

    Args:
        local_dir (str): Local data directory.
        force (bool, optional): Force ingestion. Overwrites data if necessary. Defaults to False.
        year (int, optional): Year to work with. Defaults to None.
        output_format (str, optional): Either "sqlite" or "parquet". Defaults to "sqlite".
    """
    if output_format not in OUTPUT_FORMATS:
        raise ValueError(
            f"Unsupported output format: {output_format}. "
            f"Must be one of {OUTPUT_FORMATS}.")

    # Expand ~ in local_dir to full path
    local_dir = Path(local_dir).expanduser()

    # Check if the local path exists
    if not os.path.exists(local_dir):
        raise FileNotFoundError(f"Local directory {local_dir} not found.")

    # Load configuration file
    config = get_enem_config()

    urls = config['enem']['files']['urls']
    datafiles = config['enem']['files']['datafiles']
    years = config['enem']['files']['years']

    if year is not None:
        try:
            urls = [url[years.index(year)] for url in urls]
            datafiles = [datafile[years.index(year)] for datafile in datafiles]
            years = [year[years.index(year)] for year in years]
        except ValueError:
            print(f"Year {year} not found in the config file.")
            return

    for url, datafile, this_year in zip(urls, datafiles, years):
        filename = Path(url).name
        local_path = Path(local_dir) / filename

        # Extract zip file
        print("Extracting CSV file...")
        csv_filename = extract_file_from_zip(
            zipfile_path=local_path,
            filename=datafile,
            local_dir=local_dir / '.tmp',
            force=force,
        )

        table_name = f"{config['enem']['table_name_prefix']}{this_year}"

        # Ingest data
        print(f"Ingesting data ({output_format})...")
        if output_format == 'parquet':
            parquet_dir = local_dir / config['enem']['local_parquet_dir']
            ingest_enem_csv_file_to_parquet(
                csv_file=csv_filename,
                output_dir=parquet_dir,
                table_name=table_name,
                force=force,
            )
        else:
            local_db_file = local_dir / config['enem']['local_db_file']
            ingest_enem_csv_file(
                csv_file=csv_filename,
                database_file=local_db_file,
                table_name=table_name,
                force=force,
            )

    if output_format == 'parquet':
        print(f"All data ingested into {parquet_dir}")
    else:
        print(f"All data ingested into {local_db_file}")


def enem_database_info(local_dir: str):
    """Get information about the ENEM database.

    Returns:
        dict: A dictionary with the database information.
    """
    # Load configuration file
    config = get_enem_config()

    local_dir = Path(local_dir)
    local_db_file = local_dir / config['enem']['local_db_file']
    local_db_file = local_db_file.expanduser()
    table_name_prefix = config['enem']['table_name_prefix']

    # Connect to the SQLite database
    conn = sqlite3.connect(local_db_file)
    cursor = conn.cursor()

    # Get the list of tables in the database
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    # Get the number of rows in each table
    table_info = {}
    for table in tables:
        table_name = table[0]
        if table_name.startswith(table_name_prefix):
            cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
            row_count = cursor.fetchone()[0]
            table_info[table_name] = row_count

    conn.close()
    return table_info


def enem_parquet_info(local_dir: str):
    """Get information about the ingested ENEM Parquet files.

    Returns:
        dict: A dictionary mapping table names to row counts.
    """
    # Load configuration file
    config = get_enem_config()

    local_dir = Path(local_dir).expanduser()
    parquet_dir = local_dir / config['enem']['local_parquet_dir']
    table_name_prefix = config['enem']['table_name_prefix']

    table_info = {}
    if not parquet_dir.exists():
        return table_info

    for parquet_file in sorted(parquet_dir.glob(f"{table_name_prefix}*.parquet")):
        table_info[parquet_file.stem] = pq.ParquetFile(parquet_file).metadata.num_rows

    return table_info
