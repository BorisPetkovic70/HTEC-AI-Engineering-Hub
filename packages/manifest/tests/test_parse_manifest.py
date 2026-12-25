import pytest
from pydantic import ValidationError

from htec_ai_manifest import Manifest, ManifestError, parse_manifest

ADR_EXAMPLE = """\
schema_version: 1
name: "@embedded/cpp-code-review"
version: 1.3.0
type: skill
description: C++ code review workflow
tags: [cpp, code-review]
targets: [claude, codex]
dependencies:
  - name: "@embedded/cpp-coding-guidelines"
    version: ">=1.0.0, <2.0.0"
files: [README.md, SKILL.md, references/memory-safety.md]
"""


def test_parses_adr_example(valid_manifest: dict[str, object]) -> None:
    manifest = parse_manifest(ADR_EXAMPLE)

    assert manifest == Manifest.model_validate(valid_manifest)


def test_invalid_field_is_named() -> None:
    text = ADR_EXAMPLE.replace("version: 1.3.0", "version: 1.0")  # YAML reads 1.0 as a number

    with pytest.raises(ValidationError) as error:
        parse_manifest(text)

    assert {e["loc"] for e in error.value.errors()} == {("version",)}


@pytest.mark.parametrize("text", ["", "- a\n- b\n", "just text"])
def test_rejects_yaml_that_is_not_a_mapping(text: str) -> None:
    with pytest.raises(ManifestError, match="mapping"):
        parse_manifest(text)


@pytest.mark.parametrize(
    "text",
    [
        "name: @embedded/cpp-code-review",  # @ needs quotes
        "name: a\x00b",
        "released: 2026-99-99",  # looks like a date, but isn't one
        "[" * 5000,  # nested too deeply for the YAML library
        "? [a, b]\n: 1",  # a list can't be a key
        "a: !!bool maybe",  # the YAML library raises a plain KeyError here
        "a: !!python/object/apply:os.getcwd []",  # would run code with an unsafe loader
    ],
)
def test_rejects_unreadable_yaml(text: str) -> None:
    with pytest.raises(ManifestError, match="not valid YAML"):
        parse_manifest(text)


@pytest.mark.parametrize(
    "text",
    [
        ADR_EXAMPLE + 'name: "@ana/other"\n',
        ADR_EXAMPLE.replace(
            '    version: ">=1.0.0', '    version: ">=9.0.0"\n    version: ">=1.0.0'
        ),
    ],
)
def test_rejects_duplicate_key(text: str) -> None:
    with pytest.raises(ManifestError, match="duplicate key"):
        parse_manifest(text)


def test_rejects_yaml_alias() -> None:
    # Aliases of aliases let a tiny file grow into billions of values.
    text = ADR_EXAMPLE.replace("tags: [cpp, code-review]", "tags: [&a cpp, *a]")

    with pytest.raises(ManifestError, match="aliases are not allowed"):
        parse_manifest(text)


def test_rejects_yaml_merge_key() -> None:
    text = ADR_EXAMPLE + '<<: {name: "@ana/other"}\n'

    with pytest.raises(ManifestError, match="merge keys are not allowed"):
        parse_manifest(text)


@pytest.mark.parametrize(
    "schema_version",
    ["2", "0x" + "f" * 5000],  # Python refuses to print a number as long as the second one
    ids=["newer", "huge"],
)
def test_unsupported_schema_version_gives_one_clear_error(schema_version: str) -> None:
    text = ADR_EXAMPLE.replace("schema_version: 1", f"schema_version: {schema_version}")
    text += "license: MIT\n"

    with pytest.raises(ManifestError, match="schema_version is not supported"):
        parse_manifest(text)
