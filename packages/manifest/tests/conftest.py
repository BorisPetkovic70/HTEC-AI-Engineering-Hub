import pytest


@pytest.fixture
def valid_manifest() -> dict[str, object]:
    """The example from ADR-0002, as Python data."""
    return {
        "schema_version": 1,
        "name": "@embedded/cpp-code-review",
        "version": "1.3.0",
        "type": "skill",
        "description": "C++ code review workflow",
        "tags": ["cpp", "code-review"],
        "targets": ["claude", "codex"],
        "dependencies": [
            {"name": "@embedded/cpp-coding-guidelines", "version": ">=1.0.0, <2.0.0"},
        ],
        "files": ["README.md", "SKILL.md", "references/memory-safety.md"],
    }
