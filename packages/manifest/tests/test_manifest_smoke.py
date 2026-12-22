from htec_ai_manifest import SUPPORTED_SCHEMA_VERSIONS


def test_schema_version_1_is_supported() -> None:
    assert sorted(SUPPORTED_SCHEMA_VERSIONS) == [1]
