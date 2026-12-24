# pytest patterns

One short example per kind of test. Function, route and class names are illustrative until the real code exists. When it
does, replace an example with a link to a real test. The rules behind these are in [SKILL.md](../SKILL.md).

## Unit test

```python
def test_prerelease_sorts_before_its_release() -> None:
    versions = ["1.10.0", "1.9.0", "1.10.0-beta.1"]

    result = sort_versions(versions)

    assert result == ["1.9.0", "1.10.0-beta.1", "1.10.0"]
```

For many inputs with the same check, use `@pytest.mark.parametrize` (example in SKILL.md, section 7).

## Useful checks

| To check | Write |
|---|---|
| Exact result | `assert result == expected` |
| An error | `with pytest.raises(OurError, match="part of the message"):` with only the failing call inside |
| Some fields of a response | `assert body["version"] == "1.1.0"`, one line per field that matters |
| Order doesn't matter | `assert set(names) == {"a", "b"}` |
| Nothing was written | `assert list(folder.iterdir()) == []` |

## Fixture that takes arguments

Return a function when each test needs different data.

```python
@pytest.fixture
def make_archive(tmp_path: Path) -> Callable[[dict[str, str]], Path]:
    def make(files: dict[str, str]) -> Path:
        path = tmp_path / "package.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            for name, text in files.items():
                data = text.encode()
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        return path

    return make


def test_unpack_refuses_path_outside_target(
    make_archive: Callable[[dict[str, str]], Path], tmp_path: Path
) -> None:
    archive = make_archive({"../evil.txt": "x"})

    with pytest.raises(UnsafeArchiveError):
        unpack(archive, tmp_path / "target")

    assert not (tmp_path / "evil.txt").exists()
```

## API route

`client` is a fixture that wraps `create_app()` in a `TestClient`.

```python
def test_unknown_package_returns_404(client: TestClient) -> None:
    response = client.get("/packages/@embedded/missing")

    assert response.status_code == 404
```

Cases to consider for each route: success, not found, invalid input, not logged in, logged in as the wrong user. For
the last three, also check that nothing was saved.

## Portal page

Check what the user sees, not CSS classes or the full HTML, so a restyle doesn't break the test.

```python
def test_search_without_matches_shows_message(client: TestClient) -> None:
    response = client.get("/", params={"q": "nothing-matches"})

    assert response.status_code == 200
    assert "No packages found" in response.text
```

## CLI command

`CliRunner` also reports exit code 1 when the command crashes, so check the message too.

```python
def test_install_keeps_existing_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    existing = tmp_path / ".claude" / "skills" / "cpp-code-review" / "SKILL.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("my own notes")

    result = CliRunner().invoke(app, ["install", "@embedded/cpp-code-review"])

    assert result.exit_code == 1
    assert "already exists" in result.output
    assert existing.read_text() == "my own notes"
```

## Forcing a failure

Replace only the step that should fail and keep the rest real. Pass the stand-in as an argument instead of patching.

```python
class FailingStorage(LocalStorage):
    def put(self, key: str, data: bytes) -> None:
        raise StorageError("push failed")
```

## What to replace

| Keep real | May be replaced |
|---|---|
| PostgreSQL | Git host (use the local-folder `Storage`) |
| Files (use `tmp_path`) | Current time (pass it in as an argument) |
| Our own validation, services and helpers | One step that must fail in this test |
