from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from delivery_sim.common.exceptions import (
    DuplicateIdError,
    InvalidEdgeError,
    InvalidLocationError,
    MapDataError,
)
from delivery_sim.common.storage import JSONStorage
from delivery_sim.map.map_loader import MapLoader

Data = dict[str, Any]


@pytest.fixture
def loader() -> MapLoader:
    return MapLoader()


@pytest.fixture
def data() -> Data:
    """A-B dài 5 (Euclid), B-C dài 9. Kho W2 đang đóng."""
    return {
        "distance_unit": "km",
        "locations": [
            {"id": "A", "name": "Điểm A", "x": 0, "y": 0},
            {"id": "B", "name": "Điểm B", "x": 3, "y": 4},
            {"id": "C", "name": "Điểm C", "x": 6, "y": 8},
        ],
        "edges": [
            {"from": "A", "to": "B"},
            {"from": "B", "to": "C", "distance": 9},
        ],
        "warehouses": [
            # Không có "available" nên mặc định là đang mở
            {"warehouse_id": "W1", "location_id": "A", "service_radius_km": 20},
            {
                "warehouse_id": "W2",
                "location_id": "C",
                "service_radius_km": 20,
                "available": False,
            },
        ],
    }


def test_from_dict_builds_map(loader: MapLoader, data: Data) -> None:
    manager = loader.from_dict(data)
    graph = manager.get_graph()

    assert len(graph) == 3
    assert graph.get_distance("A", "B") == pytest.approx(5.0)
    assert graph.get_distance("B", "C") == pytest.approx(9.0)
    assert len(manager.get_warehouses()) == 2
    assert manager.get_warehouse("W1").is_available()
    # W2 gần C hơn nhưng đang đóng
    assert manager.get_nearest_warehouse("C").warehouse_id == "W1"


def test_load_uses_storage(loader: MapLoader, data: Data) -> None:
    # Mock việc đọc file: không cần file thật
    with patch.object(JSONStorage, "read", return_value=data) as fake_read:
        manager = loader.load("khong_ton_tai.json")

    fake_read.assert_called_once()
    assert len(manager.get_graph()) == 3


def test_save_then_load(loader: MapLoader, data: Data, tmp_path: Path) -> None:
    path = tmp_path / "map.json"
    loader.save(loader.from_dict(data), path)
    manager = loader.load(path)
    graph = manager.get_graph()

    assert len(graph) == 3
    assert graph.get_distance("A", "B") == pytest.approx(5.0)
    assert graph.get_distance("B", "C") == pytest.approx(9.0)
    assert manager.get_warehouse("W1").is_available()
    assert not manager.get_warehouse("W2").is_available()


def test_load_missing_file(loader: MapLoader, tmp_path: Path) -> None:
    with pytest.raises(MapDataError):
        loader.load(tmp_path / "none.json")


def test_load_invalid_json(loader: MapLoader, tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(MapDataError):
        loader.load(path)


@pytest.mark.parametrize(
    "key", ["distance_unit", "locations", "edges", "warehouses"]
)
def test_missing_top_level_key(loader: MapLoader, data: Data, key: str) -> None:
    del data[key]
    with pytest.raises(MapDataError):
        loader.from_dict(data)


@pytest.mark.parametrize(
    ("change", "error"),
    [
        (lambda d: d.update(distance_unit="m"), MapDataError),
        (lambda d: d.update(locations={}), MapDataError),
        (lambda d: d["locations"].append(d["locations"][0]), DuplicateIdError),
        (lambda d: d["locations"][0].update(id=1), MapDataError),
        (lambda d: d["locations"][0].update(x="abc"), InvalidLocationError),
        (lambda d: d["edges"].append({"from": "B", "to": "A"}), InvalidEdgeError),
        (lambda d: d["edges"].append({"from": "A", "to": "Z"}), InvalidEdgeError),
        (lambda d: d["edges"].append({"from": "A", "to": "A"}), InvalidEdgeError),
        (lambda d: d["edges"][0].update(distance=-1), InvalidEdgeError),
        (lambda d: d["edges"][0].update(distance=True), InvalidEdgeError),
        (lambda d: d["warehouses"].append(d["warehouses"][0]), DuplicateIdError),
        (lambda d: d["warehouses"][0].update(location_id="Z"), MapDataError),
        (lambda d: d["warehouses"][0].update(service_radius_km=0), MapDataError),
        (lambda d: d["warehouses"][0].update(available="false"), MapDataError),
    ],
)
def test_invalid_map_data(
    loader: MapLoader,
    data: Data,
    change: Callable[[Data], None],
    error: type[Exception],
) -> None:
    change(data)
    with pytest.raises(error):
        loader.from_dict(data)