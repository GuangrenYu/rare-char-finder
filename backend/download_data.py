"""Download IDS and Chinese dictionary data for character lookup."""

import os
import subprocess
import sys
import urllib.request

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

IDS_URL = "https://raw.githubusercontent.com/cjkvi/cjkvi-ids/master/ids.txt"
DICT_REPO = "https://github.com/mapull/chinese-dictionary.git"


def download_raw(url: str, path: str) -> None:
    print(f"  Downloading {url} ...")
    urllib.request.urlretrieve(url, path)
    print(f"  Saved to {path}")


def clone_dict(dst: str) -> None:
    if os.path.exists(dst):
        print(f"{dst} already exists, skipping.")
        return
    print(f"  Cloning {DICT_REPO} ...")
    subprocess.run(
        ["git", "clone", "--depth", "1", DICT_REPO, dst],
        check=True,
    )
    print(f"  Cloned to {dst}")


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    ids_path = os.path.join(DATA_DIR, "ids.txt")
    dict_path = os.path.join(DATA_DIR, "chinese-dictionary")

    if not os.path.exists(ids_path):
        download_raw(IDS_URL, ids_path)
    else:
        print(f"{ids_path} already exists, skipping.")

    clone_dict(dict_path)


if __name__ == "__main__":
    main()
