# publicdata

Downloading and ingesting Brazilian public data sources. ENEM is the first
source; more can be added as sibling subpackages under `src/publicdata/`.

## Installation

Install directly from GitHub with pip:

```bash
pip install git+https://github.com/tiagoft/publicdata.git
```

Or clone the repo and install it locally (editable, so changes to the
source are picked up immediately):

```bash
git clone https://github.com/tiagoft/publicdata.git
cd publicdata
pip install -e .
```

Either way, this exposes the `publicdata` CLI command.

## Setup

For development, use `uv` instead of `pip -e`:

```bash
uv sync
```

Set the environment variable for where ENEM data should live (e.g. in a
`.env` file):

```
ENEM_DATA_DIR=~/data/enem
```

## Usage

```bash
publicdata download-enem
publicdata ingest-enem
publicdata info-enem
```

Each command accepts `--local-dir` to override `ENEM_DATA_DIR`, and
`--year` to restrict to a single ENEM edition.

`ingest-enem` and `info-enem` also accept `--output-format`/`-o` to choose
between `sqlite` (default) and `parquet`:

```bash
publicdata ingest-enem --output-format parquet
publicdata info-enem --output-format parquet
```

## Data contract

By default, `ingest-enem` writes to `<ENEM_DATA_DIR>/enemdata.db`, a
SQLite database with one table per year named `enem_<year>` (e.g.
`enem_2023`), following the raw INEP microdata column schema. This layout
is also relied upon by other projects (e.g. `brdata`'s `factors/*`
commands) that read the same database, so the `local_db_file` and
`table_name_prefix` values in `src/publicdata/enem/assets/enemdata.toml`
should not change without checking those consumers.

With `--output-format parquet`, `ingest-enem` instead writes one Parquet
file per year to `<ENEM_DATA_DIR>/parquet/enem_<year>.parquet` (the
directory name comes from `local_parquet_dir` in `enemdata.toml`), using
the same `enem_<year>` naming and column schema as the SQLite tables.
Parquet ingestion skips a year whose file already exists unless `--force`
is passed, mirroring the SQLite behavior.

## Examples

[examples/enem_2023_parquet_quickstart.py](examples/enem_2023_parquet_quickstart.py)
shows `publicdata` used as a library rather than a CLI: it downloads ENEM
2023, ingests it as Parquet, and loads the result with pandas for a quick
analysis, all in one script.

```bash
uv run python examples/enem_2023_parquet_quickstart.py
```

## Adding a new data source

Create a new subpackage under `src/publicdata/` (mirroring `enem/`), then
register its commands on the shared `app` in `src/publicdata/main.py`.
