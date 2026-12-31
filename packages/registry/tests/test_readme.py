"""Reading a README from a stored archive (R5, R9 and AC14 in docs/specs/view-package.md)."""

import gzip
import io
import tarfile
from collections.abc import Callable

import pytest

from htec_ai_registry.services.readme import ReadmeError, read_readme
from htec_ai_registry.storage import LocalStorage

KEY = "embedded/cpp-code-review/1.0.0.tar.gz"
MakeArchive = Callable[[dict[str, bytes]], bytes]


def test_returns_text_of_the_readme(storage: LocalStorage, make_archive: MakeArchive) -> None:
    files = {"AGENT.md": b"agent", "README.md": "# Čitač\n".encode(), "manifest.yaml": b"name: x"}
    storage.put(KEY, make_archive(files))

    assert read_readme(storage, KEY) == "# Čitač\n"


def test_drops_byte_order_mark(storage: LocalStorage, make_archive: MakeArchive) -> None:
    # Some Windows editors write it. The first heading wouldn't be recognised after it.
    storage.put(KEY, make_archive({"README.md": b"\xef\xbb\xbf# Title"}))

    assert read_readme(storage, KEY) == "# Title"


def test_accepts_readme_of_200_kb(storage: LocalStorage, make_archive: MakeArchive) -> None:
    storage.put(KEY, make_archive({"README.md": b"x" * 200_000}))

    assert len(read_readme(storage, KEY)) == 200_000


def test_refuses_readme_over_200_kb(storage: LocalStorage, make_archive: MakeArchive) -> None:
    storage.put(KEY, make_archive({"README.md": b"x" * 200_001}))

    with pytest.raises(ReadmeError, match="200000 bytes"):
        read_readme(storage, KEY)


def test_refuses_missing_archive(storage: LocalStorage) -> None:
    # The system's reason tells a lost file from wrong permissions in our log.
    with pytest.raises(ReadmeError, match="No such file"):
        read_readme(storage, KEY)


def test_refuses_archive_without_readme(storage: LocalStorage, make_archive: MakeArchive) -> None:
    storage.put(KEY, make_archive({"manifest.yaml": b"name: x"}))

    with pytest.raises(ReadmeError):
        read_readme(storage, KEY)


def test_refuses_file_that_is_not_an_archive(storage: LocalStorage) -> None:
    storage.put(KEY, b"archive")

    with pytest.raises(ReadmeError):
        read_readme(storage, KEY)


def test_refuses_archive_cut_off_halfway(storage: LocalStorage, make_archive: MakeArchive) -> None:
    archive = make_archive({"README.md": b"# Title"})
    storage.put(KEY, archive[: len(archive) // 2])

    with pytest.raises(ReadmeError):
        read_readme(storage, KEY)


def test_refuses_readme_that_is_not_utf8(storage: LocalStorage, make_archive: MakeArchive) -> None:
    storage.put(KEY, make_archive({"README.md": b"caf\xe9"}))

    with pytest.raises(ReadmeError):
        read_readme(storage, KEY)


def test_refuses_readme_that_is_a_link(storage: LocalStorage) -> None:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        manifest = tarfile.TarInfo("manifest.yaml")
        manifest.size = 7
        tar.addfile(manifest, io.BytesIO(b"name: x"))
        link = tarfile.TarInfo("README.md")
        link.type = tarfile.SYMTYPE
        link.linkname = "manifest.yaml"
        tar.addfile(link)
    storage.put(KEY, buffer.getvalue())

    with pytest.raises(ReadmeError, match="regular file"):
        read_readme(storage, KEY)


def test_refuses_archive_that_unpacks_to_over_10_mb(
    storage: LocalStorage, make_archive: MakeArchive
) -> None:
    archive = make_archive({"README.md": b"# Title", "zeros.bin": b"\0" * 11_000_000})
    assert len(archive) < 20_000  # its own size gives no warning
    # Unpacking must stop at the limit. If it went on, the bad bytes would give another error.
    storage.put(KEY, archive + b"not gzip")

    with pytest.raises(ReadmeError, match="10000000 bytes"):
        read_readme(storage, KEY)


def test_refuses_archive_that_makes_tarfile_recurse(storage: LocalStorage) -> None:
    # Each "long name" entry makes tarfile call itself to read the next one, until Python stops it.
    # That gives a RecursionError, which isn't one of tarfile's own errors.
    entry = tarfile.TarInfo("././@LongLink")
    entry.type = tarfile.GNUTYPE_LONGNAME
    entry.size = 1
    block = entry.tobuf(tarfile.GNU_FORMAT) + b"a".ljust(512, b"\0")
    storage.put(KEY, gzip.compress(block * 5_000))

    with pytest.raises(ReadmeError, match="RecursionError"):
        read_readme(storage, KEY)
