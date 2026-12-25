"""Manifest model for the HTEC AI Engineering Hub (see docs/adr/0002-define-manifest-schema.md)."""

from htec_ai_manifest.model import (
    SUPPORTED_SCHEMA_VERSIONS,
    Dependency,
    Manifest,
    PackageType,
    Target,
)
from htec_ai_manifest.parser import ManifestError, parse_manifest

__all__ = [
    "SUPPORTED_SCHEMA_VERSIONS",
    "Dependency",
    "Manifest",
    "ManifestError",
    "PackageType",
    "Target",
    "parse_manifest",
]
