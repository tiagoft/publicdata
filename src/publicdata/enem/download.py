"""Download data from external sources
"""

import os
from pathlib import Path

import requests
from tqdm import tqdm

from publicdata.enem.configurations import get_enem_config, expand_and_make_dir


def download_with_progress_bar(
    url: str,
    local_path: str,
):
    """Downloads a file and shows a progress bar
    Args:
        url (str): URL of the file to download.
        local_path (str): Local path to save the downloaded file.
    """

    headers = {
        'User-Agent':
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
    }
    response = requests.get(
        url,
        stream=True,
        headers=headers,
        timeout=10,
        verify=False
    )

    total_size = int(response.headers.get('content-length', 0))
    block_size = 1024

    with open(local_path, 'wb') as file:
        for data in tqdm(response.iter_content(block_size),
                         total=total_size // block_size,
                         unit='KB',
                         unit_scale=True):
            file.write(data)


def download_enem_data(
    local_dir: str,
    force_download: bool,
    year: int,
):
    """
    Download ENEM data

    Args:
        local_dir (str): Local directory to download the data.
        force_download (bool): Force download the data.
        year (int): Year of the data to download.
    """

    local_dir = expand_and_make_dir(Path(local_dir))
    config = get_enem_config()

    urls = config['enem']['files']['urls']

    if year is not None:
        years = config['enem']['files']['years']
        try:
            urls = [url[years.index(year)] for url in urls]
        except ValueError:
            print(f"Year {year} not found in the config file.")
            return

    for url in urls:
        filename = Path(url).name
        local_path = Path(local_dir) / filename
        # Check if the file already exists
        if os.path.exists(local_path) and not force_download:
            print(f"File {filename} already exists in {local_dir}")
            continue
        download_with_progress_bar(url, local_path)

    return
