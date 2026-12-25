import pytest
from pydantic import ValidationError

from htec_ai_manifest import Manifest

GUIDELINES = "@embedded/cpp-coding-guidelines"


def test_accepts_adr_example(valid_manifest: dict[str, object]) -> None:
    manifest = Manifest.model_validate(valid_manifest)

    assert manifest.name == "@embedded/cpp-code-review"
    assert manifest.dependencies[0].version == ">=1.0.0, <2.0.0"


def test_tags_and_dependencies_are_optional(valid_manifest: dict[str, object]) -> None:
    del valid_manifest["tags"]
    del valid_manifest["dependencies"]

    manifest = Manifest.model_validate(valid_manifest)

    assert manifest.tags == []
    assert manifest.dependencies == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", f"@{'a' * 32}/{'b' * 64}"),
        ("name", "@team2/3d-tools"),
        ("version", "1.0.0-beta.1"),
        ("type", "agent"),
        ("type", "workflow"),
        ("type", "template"),
        ("type", "mcp-config"),
        ("type", "prompt"),
        ("description", "x" * 300),
        ("tags", [f"tag-{number}" for number in range(10)]),
        ("targets", ["codex"]),
        ("files", ["README.md", "CHANGELOG.md", ".config/notes..old.md"]),
    ],
)
def test_accepts_values_at_the_limits(
    valid_manifest: dict[str, object], field: str, value: object
) -> None:
    manifest = Manifest.model_validate(valid_manifest | {field: value})

    assert getattr(manifest, field) == value


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("dependancies", []),  # typo, so an unknown field
        ("author", "ana"),  # comes from the login, never from the manifest
        ("schema_version", 2),
        ("schema_version", True),  # Python treats True as equal to 1
        ("name", "cpp-code-review"),  # no namespace
        ("name", "embedded/cpp-code-review"),  # no @
        ("name", "@embedded/Cpp"),
        ("name", "@embedded/cpp--review"),
        ("name", "@embedded/-cpp"),
        ("name", "@embedded/cpp_review"),
        ("name", "@embedded/../cpp"),
        ("name", "@embedded/cpp\n"),
        ("name", f"@{'a' * 33}/cpp"),
        ("name", f"@embedded/{'b' * 65}"),
        ("version", "1.0"),
        ("version", "v1.0.0"),
        ("version", "01.0.0"),
        ("version", "1.0.0\n"),
        ("version", "1.0.0+build1"),  # build metadata
        ("type", "plugin"),
        ("description", "x" * 301),
        ("description", ""),
        ("description", "   "),
        ("description", "a\x00b"),  # PostgreSQL can't store a null character
        ("tags", [f"tag-{number}" for number in range(11)]),
        ("tags", ["Code Review"]),
        ("tags", ["cpp tools"]),
        ("tags", ["cpp", "cpp"]),
        ("targets", []),
        ("targets", ["cursor"]),
        ("targets", ["claude", "claude"]),
        ("files", []),
        ("files", ["SKILL.md"]),  # no README.md
        ("files", ["README.md", "README.md"]),
        ("files", ["README.md", "../secrets.txt"]),
        ("files", ["README.md", "docs/../../secrets.txt"]),
        ("files", ["README.md", "/etc/passwd"]),
        ("files", ["README.md", "./README.md"]),  # a hidden duplicate
        ("files", ["README.md", "docs//a.md"]),
        ("files", ["README.md", "docs/"]),
        ("files", ["README.md", ""]),
        ("files", ["README.md", "..\\secrets.txt"]),
        ("files", ["README.md", "C:/secrets.txt"]),
        ("files", ["README.md", "a\x00.md"]),
        ("files", ["README.md", "a\x9b.md"]),  # starts a command in some terminals
    ],
)
def test_rejects_invalid_field(
    valid_manifest: dict[str, object], field: str, bad_value: object
) -> None:
    with pytest.raises(ValidationError) as error:
        Manifest.model_validate(valid_manifest | {field: bad_value})

    assert {e["loc"][0] for e in error.value.errors()} == {field}


@pytest.mark.parametrize(
    "field", ["schema_version", "name", "version", "type", "description", "targets", "files"]
)
def test_rejects_missing_required_field(valid_manifest: dict[str, object], field: str) -> None:
    del valid_manifest[field]

    with pytest.raises(ValidationError) as error:
        Manifest.model_validate(valid_manifest)

    assert {e["loc"][0] for e in error.value.errors()} == {field}


@pytest.mark.parametrize(
    "version_range", ["==1.0.0", "!=1.2.0", ">1.0.0,<2.0.0", "<=2.0.0", ">=1.0.0-beta.1"]
)
def test_accepts_dependency_range(valid_manifest: dict[str, object], version_range: str) -> None:
    dependencies = [{"name": GUIDELINES, "version": version_range}]

    manifest = Manifest.model_validate(valid_manifest | {"dependencies": dependencies})

    assert manifest.dependencies[0].version == version_range


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("name", "cpp-coding-guidelines"),  # no namespace
        ("version", ""),
        ("version", "1.0.0"),  # no operator
        ("version", "^1.0.0"),
        ("version", "=1.0.0"),
        ("version", ">=1.0"),
        ("version", ">=1.0.0 <2.0.0"),  # no comma
        ("version", ">=1.0.0,"),
        ("version", ">=1.0.0+build1"),
        ("versoin", ">=1.0.0"),  # typo, so an unknown field
    ],
)
def test_rejects_invalid_dependency_field(
    valid_manifest: dict[str, object], field: str, bad_value: str
) -> None:
    dependency = {"name": GUIDELINES, "version": ">=1.0.0"} | {field: bad_value}

    with pytest.raises(ValidationError) as error:
        Manifest.model_validate(valid_manifest | {"dependencies": [dependency]})

    assert {e["loc"] for e in error.value.errors()} == {("dependencies", 0, field)}


def test_rejects_same_dependency_twice(valid_manifest: dict[str, object]) -> None:
    dependencies = [
        {"name": GUIDELINES, "version": ">=1.0.0"},
        {"name": GUIDELINES, "version": "<1.0.0"},
    ]

    with pytest.raises(ValidationError) as error:
        Manifest.model_validate(valid_manifest | {"dependencies": dependencies})

    assert {e["loc"] for e in error.value.errors()} == {("dependencies",)}


def test_rejects_dependency_on_itself(valid_manifest: dict[str, object]) -> None:
    dependencies = [{"name": "@embedded/cpp-code-review", "version": ">=1.0.0"}]

    with pytest.raises(ValidationError, match="depend on itself"):
        Manifest.model_validate(valid_manifest | {"dependencies": dependencies})
