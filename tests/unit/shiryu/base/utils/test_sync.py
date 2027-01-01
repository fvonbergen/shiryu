"""test_sync module."""

import pytest

from shiryu.base.utils.sync import dump_lock, is_valid, load_lock


def test_lock_round_trip() -> None:
    """Test that the lock file preserves the contents."""
    files = {"a.ini": "[a]\n\nb = 1\n", "b.yml": "key:   \n\tvalue", "c": ""}

    assert load_lock(dump_lock(files)) == files


@pytest.mark.parametrize(
    ("path", "contents"),
    [("a.toml", "a = 1\na = 2\n"), ("a.yml", "a: [\n"), ("a.ini", "a = 1\n")],
)
def test_is_valid_rejects_broken_files(path: str, contents: str) -> None:
    """Test that unparsable contents are rejected.

    Args:
        path: Output path of the file.
        contents: File contents.
    """
    assert not is_valid(path, contents)
