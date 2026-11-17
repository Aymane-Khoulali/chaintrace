"""Ensure Cypher query files use UTF-8 without a BOM."""

from pathlib import Path

import pytest

QUERY_DIRECTORY = (
    Path(__file__).resolve().parents[1] / "queries" / "cypher"
)

QUERY_FILES = sorted(QUERY_DIRECTORY.rglob("*.cypher"))


def test_cypher_library_is_not_empty():
    assert QUERY_FILES, "No Cypher query files found."


@pytest.mark.parametrize(
    "path",
    QUERY_FILES,
    ids=lambda path: str(path.relative_to(QUERY_DIRECTORY)),
)
def test_cypher_file_has_no_utf8_bom(path):
    assert not path.read_bytes().startswith(b"\xef\xbb\xbf"), (
        f"{path} contains a UTF-8 BOM."
    )
