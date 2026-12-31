from typing import Any

import pytest

from delivery_sim.common.exceptions import (
    InvalidLocationError,
    MapDataError,
)
from delivery_sim.map.location import Location
from delivery_sim.map.warehouse import Warehouse

A = Location("A", "Điểm A", 0.0, 0.0)
B = Location("B", "Điểm B", 3.0, 4.0)


# ---------- Warehouse ----------


@pytest.mark.parametrize("bad_id", ["", "   "])
def test_empty_id(bad_id: str) -> None:
    with pytest.raises(MapDataError):
        Warehouse(bad_id, A, 10.0)


@pytest.mark.parametrize("radius", [0.0, -1.0, float("inf"), float("nan")])
def test_invalid_radius(radius: float) -> None:
    with pytest.raises(MapDataError):
        Warehouse("W1", A, radius)


@pytest.mark.parametrize(
    ("radius", "available", "expected"),
    [
        (5.0, True, True),  # đúng trên biên bán kính
        (4.9, True, False),
        (10.0, False, False),  # kho đóng
    ],
)
def test_can_serve(radius: float, available: bool, expected: bool) -> None:
    assert Warehouse("W1", A, radius, available).can_serve(B) is expected


def test_from_dict() -> None:
    data = {"warehouse_id": "W1", "location_id": "A", "service_radius_km": 10}
    warehouse = Warehouse.from_dict(data, {"A": A})

    assert warehouse.warehouse_id == "W1"
    assert warehouse.location_id == "A"
    assert warehouse.is_available()
    assert "open" in str(warehouse)


@pytest.mark.parametrize(
    "changes",
    [
        {"service_radius_km": "abc"},
        {"service_radius_km": None},
        {"available": "false"},
    ],
)
def test_from_dict_wrong_value(changes: dict[str, Any]) -> None:
    data = {"warehouse_id": "W1", "location_id": "A", "service_radius_km": 10}
    with pytest.raises(MapDataError):
        Warehouse.from_dict(data | changes, {"A": A})


@pytest.mark.parametrize(
    "key", ["warehouse_id", "location_id", "service_radius_km"]
)
def test_from_dict_missing_field(key: str) -> None:
    data = {"warehouse_id": "W1", "location_id": "A", "service_radius_km": 10}
    del data[key]
    with pytest.raises(MapDataError):
        Warehouse.from_dict(data, {"A": A})


def test_from_dict_unknown_location() -> None:
    data = {"warehouse_id": "W1", "location_id": "Z", "service_radius_km": 10}
    with pytest.raises(InvalidLocationError):
        Warehouse.from_dict(data, {"A": A})