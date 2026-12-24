"""Manifest model for the HTEC AI Engineering Hub (see docs/adr/0002-define-manifest-schema.md)."""

# Manifest schema versions this code can read; ADR-0002 defines version 1.
SUPPORTED_SCHEMA_VERSIONS: frozenset[int] = frozenset({1})
