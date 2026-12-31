import pytest

from delivery_sim.common.exceptions import (
    DuplicateIdError,
    InvalidLocationError,
    MapDataError,
    NoPathError,
)
from delivery_sim.map.location import Location
from delivery_sim.map.map_manager import MapManager
from delivery_sim.map.warehouse import Warehouse

A = Location("A", "Điểm A", 0.0, 0.0)
B = Location("B", "Điểm B", 3.0, 4.0)
C = Location("C", "Điểm C", 6.0, 8.0)  # không có cạnh nối
D = Location("D", "Điểm D", 3.0, 0.0)


@pytest.fixture
def manager() -> MapManager:
    """A-B đi vòng 20 km, D-B dài 6 km, C bị cô lập."""
    result = MapManager()
    for location in (A, B, C, D):
        result.add_location(location)
    result.get_graph().add_edge("A", "B", 20.0)
    result.get_graph().add_edge("D", "B", 6.0)
    return result


def test_add_location(manager: MapManager) -> None:
    assert len(manager.get_graph()) == 4
    assert "A" in manager.get_graph()


def test_add_duplicate_location(manager: MapManager) -> None:
    with pytest.raises(DuplicateIdError):
        manager.add_location(A)


def test_add_and_get_warehouse(manager: MapManager) -> None:
    warehouse = Warehouse("W1", A, 10.0)
    manager.add_warehouse(warehouse)
    assert manager.get_warehouse("W1") is warehouse


def test_add_duplicate_warehouse(manager: MapManager) -> None:
    manager.add_warehouse(Warehouse("W1", A, 10.0))
    with pytest.raises(DuplicateIdError):
        manager.add_warehouse(Warehouse("W1", B, 10.0))


def test_add_warehouse_outside_map(manager: MapManager) -> None:
    outside = Location("Z", "Ngoài bản đồ", 1.0, 1.0)
    with pytest.raises(InvalidLocationError):
        manager.add_warehouse(Warehouse("W1", outside, 10.0))


def test_get_unknown_warehouse(manager: MapManager) -> None:
    with pytest.raises(MapDataError):
        manager.get_warehouse("W9")


def test_get_warehouses_returns_copy(manager: MapManager) -> None:
    manager.add_warehouse(Warehouse("W1", A, 10.0))
    manager.get_warehouses().clear()
    assert len(manager.get_warehouses()) == 1


def test_nearest_uses_road_distance(manager: MapManager) -> None:
    # Đường chim bay: A-B = 5, D-B = 4; đường đi: A-B = 20, D-B = 6
    manager.add_warehouse(Warehouse("W_A", A, 50.0))
    manager.add_warehouse(Warehouse("W_D", D, 50.0))
    assert manager.get_nearest_warehouse("B").warehouse_id == "W_D"


def test_nearest_skips_warehouse_without_path(manager: MapManager) -> None:
    manager.add_warehouse(Warehouse("W_C", C, 50.0))
    manager.add_warehouse(Warehouse("W_A", A, 50.0))
    assert manager.get_nearest_warehouse("B").warehouse_id == "W_A"


@pytest.mark.parametrize(
    ("location", "radius", "available"),
    [
        (A, 1.0, True),  # ngoài bán kính
        (A, 50.0, False),  # kho đóng
        (C, 50.0, True),  # không có đường
    ],
)
def test_no_warehouse_can_serve(
    manager: MapManager, location: Location, radius: float, available: bool
) -> None:
    manager.add_warehouse(Warehouse("W1", location, radius, available))
    with pytest.raises(NoPathError):
        manager.get_nearest_warehouse("B")


def test_nearest_unknown_destination(manager: MapManager) -> None:
    with pytest.raises(InvalidLocationError):
        manager.get_nearest_warehouse("Z")


def test_repr_lists_warehouse_ids(manager: MapManager) -> None:
    manager.add_warehouse(Warehouse("W1", A, 10.0))
    assert "W1" in repr(manager)