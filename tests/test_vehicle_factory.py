"""Kiểm thử VehicleFactory (Factory Pattern) và đọc vehicles.json."""

from collections.abc import Iterator
from pathlib import Path
from typing import override

import pytest

from delivery_sim.common.exceptions import (
    DispatchError,
    InvalidLocationError,
    MapDataError,
)
from delivery_sim.logistics.dispatcher import Dispatcher
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone, Motorbike, MotorVehicle, Truck
from delivery_sim.logistics.vehicle_factory import VehicleFactory
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location
from delivery_sim.map.map_loader import MapLoader


@pytest.fixture
def sample_graph() -> Graph:
    graph = Graph()
    graph.add_location(Location("K01", "Kho Tây", 8.0, 7.0))
    graph.add_location(Location("K02", "Kho Đông", 16.0, 6.0))
    return graph


@pytest.fixture
def restore_registry() -> Iterator[None]:
    """Khôi phục danh sách đăng ký của VehicleFactory sau khi test mở rộng."""
    original = dict(VehicleFactory._REGISTRY)
    yield
    VehicleFactory._REGISTRY.clear()
    VehicleFactory._REGISTRY.update(original)


@pytest.mark.parametrize(
    ("kind", "expected_cls"),
    [
        ("motorbike", Motorbike),
        ("Motorbike", Motorbike),
        ("  TRUCK  ", Truck),
        ("drone", Drone),
    ],
)
def test_create_vehicle(
    sample_graph: Graph, kind: str, expected_cls: type[object]
) -> None:
    depot = sample_graph.get_location("K01")
    vehicle = VehicleFactory.create_vehicle(kind, "V01", depot)
    assert isinstance(vehicle, expected_cls)
    assert vehicle.vehicle_id == "V01"
    assert vehicle.position == depot


@pytest.mark.parametrize("bad_kind", ["", "   ", "bicycle", "ship"])
def test_create_vehicle_invalid_kind(sample_graph: Graph, bad_kind: str) -> None:
    depot = sample_graph.get_location("K01")
    with pytest.raises(DispatchError):
        VehicleFactory.create_vehicle(bad_kind, "V01", depot)


def test_supported_types() -> None:
    assert set(VehicleFactory.supported_types()) >= {"motorbike", "truck", "drone"}


def test_from_dict_with_graph_and_mapping(sample_graph: Graph) -> None:
    data: dict[str, object] = {
        "vehicle_id": "M01",
        "type": "motorbike",
        "position_id": "K01",
    }
    from_graph = VehicleFactory.from_dict(data, sample_graph)
    assert isinstance(from_graph, Motorbike)
    assert from_graph.position.id == "K01"

    loc_map = {loc.id: loc for loc in sample_graph}
    from_map = VehicleFactory.from_dict(data, loc_map)
    assert isinstance(from_map, Motorbike)
    assert from_map.position == from_graph.position


@pytest.mark.parametrize(
    "bad_data",
    [
        {"type": "drone", "position_id": "K01"},
        {"vehicle_id": "D01", "position_id": "K01"},
        {"vehicle_id": "D01", "type": "drone"},
        {"vehicle_id": 123, "type": "drone", "position_id": "K01"},
        {"vehicle_id": "D01", "type": "drone", "position_id": "   "},
        {"vehicle_id": "D01", "type": "ufo", "position_id": "K01"},
    ],
)
def test_from_dict_invalid(
    sample_graph: Graph, bad_data: dict[str, object]
) -> None:
    with pytest.raises(DispatchError):
        VehicleFactory.from_dict(bad_data, sample_graph)


def test_from_dict_unknown_location(sample_graph: Graph) -> None:
    data: dict[str, object] = {
        "vehicle_id": "D01",
        "type": "drone",
        "position_id": "UNKNOWN",
    }
    with pytest.raises(InvalidLocationError):
        VehicleFactory.from_dict(data, sample_graph)

    loc_map = {loc.id: loc for loc in sample_graph}
    with pytest.raises(DispatchError):
        VehicleFactory.from_dict(data, loc_map)


def test_register_custom_vehicle(
    sample_graph: Graph, restore_registry: None
) -> None:
    """Mở rộng loại xe mới theo Open/Closed Principle mà không sửa factory."""

    class Van(MotorVehicle):
        def __init__(self, vehicle_id: str, position: Location) -> None:
            super().__init__(
                vehicle_id, position, capacity=300, speed=35, cost_per_km=6000
            )

        @override
        def kind(self) -> str:
            return "Van"

    VehicleFactory.register("van", Van)
    assert "van" in VehicleFactory.supported_types()

    van = VehicleFactory.create_vehicle("van", "V01", sample_graph.get_location("K01"))
    assert isinstance(van, Van)
    assert van.capacity == 300


def test_register_invalid(restore_registry: None) -> None:
    with pytest.raises(DispatchError):
        VehicleFactory.register("   ", Drone)

    with pytest.raises(DispatchError):
        VehicleFactory.register("not_callable", 123)  # type: ignore[arg-type]

    with pytest.raises(DispatchError):
        VehicleFactory.register("bad", str)  # type: ignore[arg-type]


def test_load_from_file_errors(sample_graph: Graph, tmp_path: Path) -> None:
    with pytest.raises(MapDataError):
        VehicleFactory.load_from_file(tmp_path / "missing.json", sample_graph)

    not_list = tmp_path / "not_list.json"
    not_list.write_text('{"vehicle_id": "D01"}', encoding="utf-8")
    with pytest.raises(DispatchError):
        VehicleFactory.load_from_file(not_list, sample_graph)

    bad_item = tmp_path / "bad_item.json"
    bad_item.write_text('["not_an_object"]', encoding="utf-8")
    with pytest.raises(DispatchError):
        VehicleFactory.load_from_file(bad_item, sample_graph)

    dup_file = tmp_path / "dup.json"
    dup_file.write_text(
        '[{"vehicle_id": "D01", "type": "drone", "position_id": "K01"}, '
        '{"vehicle_id": "D01", "type": "truck", "position_id": "K02"}]',
        encoding="utf-8",
    )
    with pytest.raises(DispatchError):
        VehicleFactory.load_from_file(dup_file, sample_graph)


def test_load_sample_data_and_dispatch() -> None:
    """Nạp đồng bộ data/map.json, data/vehicles.json và data/orders.json."""
    manager = MapLoader().load("data/map.json")
    graph = manager.get_graph()
    vehicles = VehicleFactory.load_from_file("data/vehicles.json", graph)
    assert len(vehicles) == 6
    assert {v.kind() for v in vehicles} == {"Drone", "Motorbike", "Truck"}

    orders = Order.load_from_file("data/orders.json", graph)
    plans, unassigned = Dispatcher(manager).dispatch(orders, vehicles)
    assert not unassigned
    assert len(plans) == 5
