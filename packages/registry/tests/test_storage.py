from pathlib import Path

import pytest

from htec_ai_registry.storage import KeyExistsError, LocalStorage, StorageError

KEY = "embedded/cpp-code-review/1.0.0.tar.gz"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "storage"


@pytest.fixture
def storage(root: Path) -> LocalStorage:
    return LocalStorage(root)


def test_get_returns_stored_bytes(storage: LocalStorage) -> None:
    storage.put(KEY, b"\x00archive\r\n")

    assert storage.get(KEY) == b"\x00archive\r\n"


def test_exists_only_after_put(storage: LocalStorage) -> None:
    before = storage.exists(KEY)
    storage.put(KEY, b"archive")

    assert (before, storage.exists(KEY)) == (False, True)


def test_put_never_overwrites(storage: LocalStorage, root: Path) -> None:
    storage.put(KEY, b"old")

    with pytest.raises(KeyExistsError):
        storage.put(KEY, b"new")

    assert storage.get(KEY) == b"old"
    # Also no temporary file left behind.
    assert [path for path in root.rglob("*") if path.is_file()] == [root / KEY]


def test_put_reports_failed_write(storage: LocalStorage, tmp_path: Path) -> None:
    too_long = "a" * 300  # file systems allow about 255 characters

    with pytest.raises(StorageError) as error:
        storage.put(too_long, b"archive")

    assert str(tmp_path) not in str(error.value)


def test_get_refuses_missing_key(storage: LocalStorage) -> None:
    with pytest.raises(StorageError):
        storage.get(KEY)


# The last one starts with the same text as the storage folder.
OUTSIDE_KEYS = ["../secret", "embedded/../../secret", "../storage-other/secret"]


@pytest.mark.parametrize("key", OUTSIDE_KEYS)
def test_put_refuses_key_outside_folder(storage: LocalStorage, tmp_path: Path, key: str) -> None:
    with pytest.raises(StorageError):
        storage.put(key, b"evil")

    assert list(tmp_path.rglob("secret")) == []


@pytest.mark.parametrize("key", OUTSIDE_KEYS)
def test_get_refuses_key_outside_folder(
    storage: LocalStorage, root: Path, tmp_path: Path, key: str
) -> None:
    (root / "embedded").mkdir(parents=True)
    (tmp_path / "storage-other").mkdir()
    (tmp_path / "secret").write_text("private")
    (tmp_path / "storage-other" / "secret").write_text("private")

    with pytest.raises(StorageError):
        storage.get(key)


def test_put_refuses_absolute_key(storage: LocalStorage, tmp_path: Path) -> None:
    with pytest.raises(StorageError):
        storage.put(str(tmp_path / "secret"), b"evil")

    assert not (tmp_path / "secret").exists()
