"""Manifest v1: the fields and their rules (docs/adr/0002-define-manifest-schema.md)."""

import re
import unicodedata
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)
from semver import Version

# Manifest schema versions this code can read; ADR-0002 defines version 1.
SUPPORTED_SCHEMA_VERSIONS: frozenset[int] = frozenset({1})

MAX_NAMESPACE_LENGTH = 32
MAX_NAME_LENGTH = 64

# Lowercase letters and digits, separated by single hyphens.
_SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
_PACKAGE_NAME = re.compile(rf"@({_SLUG})/({_SLUG})")
_COMPARATOR = re.compile(r"(?:>=|<=|==|!=|>|<)(.+)")
_WINDOWS_DRIVE = re.compile(r"[A-Za-z]:")


def _check_package_name(value: str) -> str:
    match = _PACKAGE_NAME.fullmatch(value)
    if match is None:
        raise ValueError(
            "must look like @namespace/name, using lowercase letters, digits and single hyphens"
        )
    namespace, name = match.groups()
    if len(namespace) > MAX_NAMESPACE_LENGTH:
        raise ValueError(f"the namespace is longer than {MAX_NAMESPACE_LENGTH} characters")
    if len(name) > MAX_NAME_LENGTH:
        raise ValueError(f"the name is longer than {MAX_NAME_LENGTH} characters")
    return value


def _check_version(value: str) -> str:
    # semver ignores build metadata when comparing: 1.0.0+a and 1.0.0+b would be the same version.
    if Version.parse(value).build is not None:
        raise ValueError("build metadata (+...) is not allowed")
    return value


def _check_version_range(value: str) -> str:
    for part in value.split(","):
        comparator = _COMPARATOR.fullmatch(part.strip(" "))
        if comparator is None:
            raise ValueError("must be comparators separated by commas, e.g. >=1.0.0, <2.0.0")
        _check_version(comparator.group(1))
    return value


def _check_description(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    if "\0" in value:  # PostgreSQL can't store it
        raise ValueError("must not contain a null character")
    return value


def _check_file_path(value: str) -> str:
    if "\\" in value or any(unicodedata.category(character) == "Cc" for character in value):
        raise ValueError("must use / between folders, without backslashes or control characters")
    if value.startswith("/") or _WINDOWS_DRIVE.match(value):
        raise ValueError("must be a relative path")
    # Only one spelling per file, so that ./README.md can't hide a duplicate of README.md.
    if any(part in ("", ".", "..") for part in value.split("/")):
        raise ValueError("must not contain empty, . or .. parts")
    return value


def _check_unique(values: list[str]) -> list[str]:
    if len(set(values)) != len(values):
        raise ValueError("must not contain duplicates")
    return values


PackageType = Literal["skill", "agent", "workflow", "template", "mcp-config", "prompt"]
Target = Literal["claude", "codex"]

PackageName = Annotated[str, AfterValidator(_check_package_name)]
PackageVersion = Annotated[str, AfterValidator(_check_version)]
VersionRange = Annotated[str, AfterValidator(_check_version_range)]
Description = Annotated[str, Field(max_length=300), AfterValidator(_check_description)]
Tag = Annotated[str, Field(pattern=rf"^{_SLUG}$")]
FilePath = Annotated[str, AfterValidator(_check_file_path)]


class Dependency(BaseModel):
    """Another package this one needs, with the versions that work."""

    model_config = ConfigDict(extra="forbid")

    name: PackageName
    version: VersionRange


class Manifest(BaseModel):
    """The content of a package's `manifest.yaml`."""

    model_config = ConfigDict(extra="forbid")

    # strict: otherwise `true` would count as 1.
    schema_version: Annotated[int, Field(strict=True)]
    name: PackageName
    version: PackageVersion
    type: PackageType
    description: Description
    tags: Annotated[list[Tag], Field(max_length=10), AfterValidator(_check_unique)] = []
    targets: Annotated[list[Target], Field(min_length=1), AfterValidator(_check_unique)]
    dependencies: list[Dependency] = []
    files: Annotated[list[FilePath], AfterValidator(_check_unique)]

    @field_validator("schema_version")
    @classmethod
    def _schema_version_is_supported(cls, value: int) -> int:
        if value not in SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError(f"schema_version {value} is not supported")
        return value

    @field_validator("dependencies")
    @classmethod
    def _dependencies_make_sense(
        cls, value: list[Dependency], info: ValidationInfo
    ) -> list[Dependency]:
        names = [dependency.name for dependency in value]
        _check_unique(names)
        # `name` is missing from info.data if it was invalid itself.
        if info.data.get("name") in names:
            raise ValueError("a package can't depend on itself")
        return value

    @field_validator("files")
    @classmethod
    def _files_include_readme(cls, value: list[str]) -> list[str]:
        if "README.md" not in value:
            raise ValueError("must include README.md")
        return value
