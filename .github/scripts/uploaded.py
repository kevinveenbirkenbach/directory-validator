"""Decide whether the built files still have to be uploaded to PyPI.

Args:
    argv[1]: address of the JSON interface, https://pypi.org/pypi
    argv[2]: folder that holds the built wheel and the built source archive
    GITHUB_OUTPUT: environment, file that receives publish=true or publish=false

Exit codes:
    0 the answer is written, 1 PyPI holds other files for this version or gives no answer
"""

import hashlib
import io
import json
import os
import sys
import tarfile
import urllib.error
import urllib.request
import zipfile
from http import HTTPStatus
from pathlib import Path

TIMEOUT_SECONDS = 30


def fetch(address):
    with urllib.request.urlopen(address, timeout=TIMEOUT_SECONDS) as answer:
        return answer.read()


def contents(name, data):
    if name.endswith(".whl"):
        with zipfile.ZipFile(io.BytesIO(data)) as wheel:
            return {path: hashlib.sha256(wheel.read(path)).hexdigest() for path in wheel.namelist()}
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        return {
            entry.name: hashlib.sha256(archive.extractfile(entry).read()).hexdigest()
            if entry.isfile()
            else f"{entry.type} {entry.linkname}"
            for entry in archive
        }


def uploaded(index, built):
    [wheel] = [name for name in built if name.endswith(".whl")]
    project, version = wheel.split("-")[:2]
    try:
        release = json.loads(fetch(f"{index}/{project}/{version}/json"))
    except urllib.error.HTTPError as error:
        if error.code == HTTPStatus.NOT_FOUND:
            return None
        raise
    return {
        file["filename"]: contents(file["filename"], fetch(file["url"])) for file in release["urls"]
    }


def main(index, folder):
    built = {path.name: contents(path.name, path.read_bytes()) for path in Path(folder).iterdir()}
    there = uploaded(index, built)
    if there not in (None, built):
        names = sorted(
            name for name in built.keys() | there.keys() if built.get(name) != there.get(name)
        )
        sys.exit(f"PyPI holds this version with other files: {', '.join(names)}")
    print(
        "PyPI does not know this version yet."
        if there is None
        else "PyPI holds exactly these files already."
    )
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write(f"publish={str(there is None).lower()}\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
