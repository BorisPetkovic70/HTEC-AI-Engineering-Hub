"""Where package archives are kept (docs/adr/0003-design-host-agnostic-storage.md)."""

import os
import tempfile
from pathlib import Path
from typing import Protocol


class StorageError(Exception):
    """An archive can't be stored or read."""


class KeyExistsError(StorageError):
    """The key is taken. Stored archives are never overwritten."""


class Storage(Protocol):
    """What every storage can do. A key looks like `embedded/cpp-code-review/1.0.0.tar.gz`."""

    def put(self, key: str, data: bytes) -> None:
        """Store a new archive.

        Raises `KeyExistsError` if the key is taken, and `StorageError` if writing fails.
        """

    def get(self, key: str) -> bytes:
        """Read an archive. Raises `StorageError` if there is none."""

    def exists(self, key: str) -> bool:
        """Tell whether the key is taken."""


class LocalStorage:
    """Keeps archives in a local folder, for development and tests."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    def put(self, key: str, data: bytes) -> None:
        path = self._path(key)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            # Write to a temporary file first, so a crash never leaves half an archive.
            with tempfile.NamedTemporaryFile(dir=path.parent) as file:
                file.write(data)
                file.flush()
                try:
                    # Unlike a rename, a link fails if the name is taken, even at the same moment.
                    os.link(file.name, path)
                except FileExistsError as error:
                    raise KeyExistsError(f"{key} already exists") from error
        except OSError as error:
            raise StorageError(f"{key} can't be stored") from error

    def get(self, key: str) -> bytes:
        try:
            return self._path(key).read_bytes()
        except OSError as error:
            raise StorageError(f"{key} can't be read: {error.strerror}") from error

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def _path(self, key: str) -> Path:
        # Resolve first: `..` and links could otherwise lead outside the folder.
        path = (self._root / key).resolve()
        if self._root not in path.parents:
            raise StorageError(f"{key!r} is not a valid key")
        return path
