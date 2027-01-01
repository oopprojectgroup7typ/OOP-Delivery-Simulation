"""Kiểm tra khởi tạo và cập nhật trạng thái đơn hàng."""

from pathlib import Path

import pytest

from delivery_sim.common.exceptions import MapDataError, OrderError
from delivery_sim.logistics.order import Order
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location
from delivery_sim.map.map_loader import MapLoader

LOC_A = Location("A", "Điểm A", 1.0, 2.0)
LOC_B = Location("B", "Điểm B", 4.0, 7.0)


def test_from_dict() -> None:
    locations: dict[str, Location] = {"A": LOC_A, "B": LOC_B}
    data: dict[str, object] = {
        "order_id": "O1",
        "weight": 7,
        "pickup_id": "A",
        "delivery_id": "B",
        "time_window": [12, 20],
    }

    order = Order.from_dict(data, locations)  # Tạo đơn bằng @classmethod.

    assert order.pickup_location == locations["A"]
    assert order.delivery_location == locations["B"]
    assert order.delivery_time_range == (12, 20)
    assert order.weight == 7
    assert "O1" in str(order)


def test_from_dict_with_location() -> None:
    location = Location.from_dict({"id": "B", "name": "Điểm B", "x": 5, "y": 0})
    locations = {"B": location}

    order = Order.from_dict(
        {"order_id": "O2", "weight": 1, "delivery_id": "B", "time_window": [0, 5]},
        locations,
    )

    # Tham chiếu đến chính đối tượng location đó.
    assert order.delivery_location is location


def test_from_dict_with_graph() -> None:
    graph = Graph()
    graph.add_location(LOC_A)
    graph.add_location(LOC_B)
    data: dict[str, object] = {
        "order_id": "O1",
        "weight": 2,
        "delivery_id": "B",
        "time_window": [0, 15],
    }

    order = Order.from_dict(data, graph)

    assert order.pickup_location is None  # Test việc pickup location là None vẫn đúng.
    assert isinstance(order.delivery_location, Location)
    assert order.delivery_location is graph.get_location("B")

    data["pickup_id"] = "A"
    order = Order.from_dict(data, graph)

    assert order.pickup_location is graph.get_location("A")


def test_invalid_status() -> None:
    order = Order("O", 1, LOC_A, (0, 10))

    with pytest.raises(OrderError):
        # Đơn mới đang PENDING mà nhảy sang DELIVERED, ném OrderError.
        order.set_status(Order.DELIVERED, 2)
    assert order.status == Order.PENDING


def test_status_and_pickup_delivery() -> None:
    order = Order("O", 1, LOC_B, (5, 10), LOC_A)
    assert not order.is_delivered()  # Ban đầu chưa giao.

    order.set_status(Order.ASSIGNED, 2)
    order.set_status(Order.PICKED_UP, 3)
    order.set_status(Order.DELIVERED, 10)

    assert order.is_delivered()  # Kiểm tra vòng đời của đơn và đơn đã được giao.
    assert order.delivered_at == 10
    # Kiểm tra đơn không bị giao trễ, vì giao đúng phút thứ 10.
    assert not order.is_late(100)


def test_late_delivery() -> None:
    order = Order("O", 1, LOC_A, (0, 10))
    order.set_status(Order.ASSIGNED, 0)
    order.set_status(Order.PICKED_UP, 0)

    assert not order.is_late(10)
    assert order.is_late(11)  # Giao hơn phút thứ 10 là trễ.

    order.set_status(Order.DELIVERED, 11)
    assert order.is_late(12)


def test_invalid_time_window() -> None:
    locations: dict[str, Location] = {"A": LOC_A}
    data: dict[str, object] = {
        "order_id": "O1",
        "weight": 1,
        "delivery_id": "A",
        "time_window": ["0", "10"],  # Truyền chuỗi không phải số thì ném OrderError
    }
    with pytest.raises(OrderError):
        Order.from_dict(data, locations)


def test_load_from_file_sample_data() -> None:
    graph = MapLoader().load("data/map.json").get_graph()
    orders = Order.load_from_file("data/orders.json", graph)

    assert len(orders) == 12
    by_id = {order.order_id: order for order in orders}
    assert by_id["O07"].pickup_location is not None
    assert by_id["O07"].pickup_location.id == "P05"
    assert by_id["O08"].pickup_location is not None
    assert by_id["O08"].pickup_location.id == "P12"


def test_load_from_file_errors(tmp_path: Path) -> None:
    locations: dict[str, Location] = {"A": LOC_A, "B": LOC_B}

    with pytest.raises(MapDataError):
        Order.load_from_file(tmp_path / "missing.json", locations)

    not_list = tmp_path / "not_list.json"
    not_list.write_text('{"order_id": "O1"}', encoding="utf-8")
    with pytest.raises(OrderError):
        Order.load_from_file(not_list, locations)

    bad_item = tmp_path / "bad_item.json"
    bad_item.write_text('["invalid"]', encoding="utf-8")
    with pytest.raises(OrderError):
        Order.load_from_file(bad_item, locations)

    dup = tmp_path / "dup.json"
    dup.write_text(
        '[{"order_id": "O1", "weight": 1, "delivery_id": "A", "time_window": [0, 10]}, '
        '{"order_id": "O1", "weight": 2, "delivery_id": "B", "time_window": [0, 10]}]',
        encoding="utf-8",
    )
    with pytest.raises(OrderError):
        Order.load_from_file(dup, locations)
