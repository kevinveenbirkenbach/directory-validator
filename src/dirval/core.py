from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

STAMP_FILENAME = "directory_stemp.json"
SHA256 = re.compile(r"[0-9a-f]{64}")


def _iter_relative_paths(directory_path: Path) -> list[str]:
    """
    Collect all relative paths (files + directories) in a deterministic order.
    The stamp file in the directory root is excluded.
    """
    paths: list[str] = []
    pending = [""]

    while pending:
        parent = pending.pop()
        with os.scandir(directory_path / parent) as entries:
            for entry in entries:
                rel_path = parent + entry.name
                if rel_path == STAMP_FILENAME:
                    continue
                paths.append(rel_path)
                if entry.is_dir(follow_symlinks=False):
                    pending.append(f"{rel_path}/")

    paths.sort()
    return paths


def generate_directory_hash(directory_path: Union[str, Path]) -> str | int:
    """
    Generate a SHA-256 hash based on the directory's structure (relative paths).
    Returns:
      - hex digest string on success
      - -1 if directory does not exist
    """
    directory = Path(directory_path)

    if not directory.exists():
        print("Directory does not exist.")
        return -1

    sha_hash = hashlib.sha256()

    for rel_path in _iter_relative_paths(directory):
        sha_hash.update(os.fsencode(rel_path))

    print(f"Generated hash for directory: {directory}")
    return sha_hash.hexdigest()


def _names_hash(directory: Path) -> str:
    """
    Returns:
      - hex digest of all relative paths, each closed by a null byte
    """
    total = hashlib.sha256()
    for rel_path in _iter_relative_paths(directory):
        total.update(os.fsencode(rel_path) + b"\0")
    return total.hexdigest()


def _entry_digest(path: Path) -> bytes:
    mode = os.lstat(path).st_mode
    if stat.S_ISLNK(mode):
        return b"l" + hashlib.sha256(os.fsencode(os.readlink(path))).digest()
    if stat.S_ISREG(mode):
        content = hashlib.sha256()
        with path.open("rb") as handle:
            while chunk := handle.read(1024 * 1024):
                content.update(chunk)
        return b"f" + content.digest()
    return b"d" if stat.S_ISDIR(mode) else b"o"


def generate_content_hash(directory: Path) -> str:
    """
    directory: Existing directory; the stamp file in its root is left out.
    """
    total = hashlib.sha256()
    for rel_path in _iter_relative_paths(directory):
        total.update(os.fsencode(rel_path) + b"\0" + _entry_digest(directory / rel_path))
    return total.hexdigest()


def create_stamp_file(directory_path: Union[str, Path], content: bool = False) -> None:
    """
    Create the stamp file in the directory root.
    content: also cover what the files hold, which reads each of them now and at every validation.
    Exits with code 2 if the stamp file already exists.
    Exits with code 3 if the target is missing or not a directory.
    Exits with code 4 if an entry of the directory cannot be read.
    """
    directory = Path(directory_path)

    try:
        if not directory.is_dir():
            print("Directory does not exist or is not a directory.")
            raise SystemExit(3)

        stamp_path = directory / STAMP_FILENAME

        if os.path.lexists(stamp_path):
            print("Error: Stamp file already exists.")
            raise SystemExit(2)

        hash_value = generate_directory_hash(directory)
        if hash_value == -1:
            raise FileNotFoundError(f"{directory} went away")

        # An earlier version reads "hash" alone and calls every other value a failed validation.
        stamp = {"hash": hash_value, "names_hash": _names_hash(directory), "date": datetime.now().isoformat()}
        if content:
            stamp["content_hash"] = generate_content_hash(directory)

        stamp_path.write_text(json.dumps(stamp))
    except OSError as error:
        print(f"Directory cannot be read: {error}")
        raise SystemExit(4)
    print("Stamp file created.")


def _read_stamp(stamp_path: Path) -> dict:
    try:
        stamp = json.loads(stamp_path.read_text())
    except (ValueError, RecursionError):
        stamp = None
    hashes = [None]
    if isinstance(stamp, dict):
        hashes = [stamp.get("hash"), *(stamp[key] for key in ("names_hash", "content_hash") if key in stamp)]
    if not all(isinstance(value, str) and SHA256.fullmatch(value) for value in hashes):
        print("Stamp file holds no stamp.")
        raise SystemExit(3)
    return stamp


def _find_difference(directory: Path, stamp: dict) -> Optional[tuple[int, str]]:
    """
    Returns:
      - exit code and sentence of the first difference
      - None if the directory matches the stamp
    """
    current_hash = generate_directory_hash(directory)
    if current_hash == -1:
        raise FileNotFoundError(f"{directory} went away")
    if current_hash != stamp["hash"]:
        return 1, "The hash value does not match."
    if "names_hash" in stamp and _names_hash(directory) != stamp["names_hash"]:
        return 1, "The names do not match."
    if "content_hash" in stamp and generate_content_hash(directory) != stamp["content_hash"]:
        return 5, "The content does not match."
    return None


def validate(directory_path: Union[str, Path]) -> None:
    """
    Validate the directory stamp.
    Exits with:
      - 0 if valid
      - 1 if files, subdirectories or links were added, removed or renamed
      - 3 if directory is missing/not a directory, or stamp file not found or not readable as a stamp
      - 4 if an entry of the directory cannot be read
      - 5 if all names match and the content of a file or the target of a link differs
    """
    directory = Path(directory_path)

    try:
        if not directory.is_dir():
            print("Directory does not exist or is not a directory.")
            raise SystemExit(3)

        stamp_path = directory / STAMP_FILENAME

        if not stamp_path.exists():
            print("Stamp file not found.")
            raise SystemExit(3)

        difference = _find_difference(directory, _read_stamp(stamp_path))
    except OSError as error:
        print(f"Directory cannot be read: {error}")
        raise SystemExit(4)

    if difference:
        code, sentence = difference
        print(f"Validation failed. {sentence}")
        raise SystemExit(code)

    print("Validation successful. The hash value matches.")
    raise SystemExit(0)
