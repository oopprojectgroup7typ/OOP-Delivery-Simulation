from pathlib import Path

import pytest

from delivery_sim.common.exceptions import MapDataError
from delivery_sim.common.storage import JSONStorage


@pytest.fixture
def json_path(tmp_path: Path) -> Path:
    return tmp_path / "data.json"


def test_write_then_read_keeps_vietnamese(json_path: Path) -> None:
    data = {"name": "Kho Đông Bắc", "values": [1, 2.5, True]}
    with JSONStorage(json_path) as storage:
        storage.write(data)
        assert storage.read() == data
    # ensure_ascii=False nên chữ có dấu được ghi nguyên
    assert "Kho Đông Bắc" in json_path.read_text(encoding="utf-8")


def test_read_missing_file(json_path: Path) -> None:
    with pytest.raises(MapDataError), JSONStorage(json_path) as storage:
        storage.read()


@pytest.mark.parametrize("content", [b"{not json", b"", b"\xff\xfe\xfa"])
def test_read_broken_file(json_path: Path, content: bytes) -> None:
    json_path.write_bytes(content)
    with pytest.raises(MapDataError), JSONStorage(json_path) as storage:
        storage.read()


def test_failed_write_keeps_old_file(json_path: Path) -> None:
    json_path.write_text('{"old": 1}', encoding="utf-8")
    with pytest.raises(MapDataError), JSONStorage(json_path) as storage:
        storage.write({"bad": object()})
    assert json_path.read_text(encoding="utf-8") == '{"old": 1}'


def test_other_errors_are_not_swallowed(json_path: Path) -> None:
    with pytest.raises(KeyError), JSONStorage(json_path):
        raise KeyError("x")


def test_str_shows_path(json_path: Path) -> None:
    assert str(json_path) in str(JSONStorage(json_path))