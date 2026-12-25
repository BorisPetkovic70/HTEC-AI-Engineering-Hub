"""Read untrusted `manifest.yaml` text into a validated `Manifest`."""

from typing import Any

import yaml

from htec_ai_manifest.model import SUPPORTED_SCHEMA_VERSIONS, Manifest


class ManifestError(ValueError):
    """The text can't be read as a manifest, so its fields were not checked."""


class _StrictLoader(yaml.SafeLoader):
    """`yaml.SafeLoader` that also refuses repeated keys, merge keys (`<<`) and aliases.

    Normally one of two repeated or merged values silently wins, and aliases of aliases let a tiny
    file grow into billions of values.
    """

    def compose_node(self, parent: Any, index: Any) -> yaml.Node | None:
        if self.check_event(yaml.AliasEvent):
            raise ManifestError("YAML aliases are not allowed")
        return super().compose_node(parent, index)

    def compose_mapping_node(self, anchor: Any) -> yaml.MappingNode:
        node = super().compose_mapping_node(anchor)
        seen = set()
        for key, _ in node.value:
            if key.tag == "tag:yaml.org,2002:merge":
                raise ManifestError("YAML merge keys are not allowed")
            if isinstance(key, yaml.ScalarNode):
                if key.value in seen:
                    line = key.start_mark.line + 1
                    raise ManifestError(f"duplicate key {key.value!r} on line {line}")
                seen.add(key.value)
        return node


def _load_yaml(text: str) -> object:
    try:
        loader = _StrictLoader(text)
        try:
            return loader.get_single_data()
        finally:
            loader.dispose()
    except ManifestError:
        raise
    except Exception as error:
        # Not only YAMLError: PyYAML also lets errors like RecursionError and KeyError through.
        raise ManifestError(f"not valid YAML: {error}") from error


def parse_manifest(text: str) -> Manifest:
    """Parse and validate the text of a `manifest.yaml`.

    Raises `ManifestError` if the text can't be read as a manifest of a supported schema version,
    and Pydantic's `ValidationError`, which names each refused field, if a field breaks a rule.
    """
    data = _load_yaml(text)
    if not isinstance(data, dict):
        raise ManifestError("a manifest must be a YAML mapping (`field: value` lines)")
    # Checked first: a newer schema would otherwise also report each of its new fields as unknown.
    schema_version = data.get("schema_version")
    if type(schema_version) is int and schema_version not in SUPPORTED_SCHEMA_VERSIONS:
        supported = ", ".join(str(version) for version in sorted(SUPPORTED_SCHEMA_VERSIONS))
        # The number isn't shown: Python refuses to print one with thousands of digits.
        raise ManifestError(f"this schema_version is not supported (supported: {supported})")
    return Manifest.model_validate(data)
