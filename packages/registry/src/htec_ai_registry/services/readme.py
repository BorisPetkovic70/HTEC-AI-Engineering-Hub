"""Read the README of a stored package version."""

import gzip
import io
import tarfile

from htec_ai_registry.storage import Storage

README_FILE = "README.md"
MAX_README_BYTES = 200_000
# A tiny archive can unpack to gigabytes. Publishing will set the final limit.
MAX_UNPACKED_BYTES = 10_000_000


class ReadmeError(Exception):
    """The README can't be shown. The message is for our own log, not for visitors."""


def read_readme(storage: Storage, key: str) -> str:
    """Return the text of `README.md` in a stored archive. Raises `ReadmeError` if that fails."""
    try:
        return _unpack_readme(storage.get(key))
    except ReadmeError:
        raise
    except Exception as error:
        # Not a list of errors: damaged archives raise many kinds, even RecursionError.
        raise ReadmeError(f"{type(error).__name__}: {error}") from error


def _unpack_readme(archive: bytes) -> str:
    # Everything stays in memory, so nothing from the archive is ever written to disk.
    with gzip.GzipFile(fileobj=io.BytesIO(archive)) as compressed:
        # One byte more than allowed is enough to notice that it's too large.
        data = compressed.read(MAX_UNPACKED_BYTES + 1)
    if len(data) > MAX_UNPACKED_BYTES:
        raise ReadmeError(f"the archive unpacks to more than {MAX_UNPACKED_BYTES} bytes")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tar:
        entry = tar.getmember(README_FILE)
        file = tar.extractfile(entry) if entry.isreg() else None
        if file is None:  # a link could show another file under this name
            raise ReadmeError(f"{README_FILE} isn't a regular file")
        if entry.size > MAX_README_BYTES:
            raise ReadmeError(f"{README_FILE} is larger than {MAX_README_BYTES} bytes")
        # Unlike utf-8, utf-8-sig drops the invisible marker (BOM) that some editors write first.
        return file.read().decode("utf-8-sig")
