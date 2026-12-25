"""Kiểm tra điểm dừng và lộ trình giao hàng."""

import pytest

from delivery_sim.common.exceptions import DispatchError
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location
from delivery_sim.routing.route import Route, Stop

POSITIONS = {"K": 0.0, "A": 2.0, "B": 5.0, "C": 8.0, "W": 10.0}


def Point(loc_id: str) -> Location:
    return Location(loc_id, f"Điểm {loc_id}", POSITIONS.get(loc_id, 0.0), 0.0)


# Dựng đường thẳng 4 cạnh
def make_graph() -> Graph:
    graph = Graph()
    for loc_id in POSITIONS:
        graph.add_location(Point(loc_id))
    for a, b in [("K", "A"), ("A", "B"), ("B", "C"), ("C", "W")]:
        graph.add_edge(a, b)
    return graph


def make_route(departure: float = 0) -> Route:
    """Tạo tuyến cho drone xuất phát từ kho K."""
    depot = Point("K")
    drone = Drone("D", depot)
    return Route(make_graph(), drone, depot, departure)


@pytest.fixture
def start_route() -> Route:
    """Fixture tạo tuyến rỗng cho drone xuất phát từ kho K."""
    return make_route()


def test_invalid_departure() -> None:
    with pytest.raises(DispatchError):
        make_route(-1)  # Giờ xuất phát không được âm.


def test_stop_location() -> None:
    depot = Point("K")
    # Đơn pickup ở B, deliver ở C.
    order = Order("1", 1, Point("C"), (0, 10), Point("B"))

    assert Stop(order, Point("B"), "pickup").is_valid(depot)
    assert not Stop(order, depot, "pickup").is_valid(depot)  # Lấy nhầm ở K là sai.
    assert Stop(order, Point("C"), "delivery").is_valid(depot)
    assert not Stop(order, Point("B"), "delivery").is_valid(depot)


def test_invalid_stop(start_route: Route) -> None:  # Dùng fixture start_route ở trên.
    order = Order("1", 1, Point("A"), (0, 20))
    wrong_place = Stop(order, Point("X"), "pickup")
    wrong_action = Stop(order, Point("K"), "other")

    assert start_route.evaluate((wrong_place,)) is None
    assert start_route.evaluate((wrong_action,)) is None


def test_evaluate() -> None:
    start = make_route(3)  # Xuất phát ở phút thứ 3.
    order = Order("1", 5, Point("B"), (10, 12))
    pickup = Stop(order, Point("K"), "pickup")
    delivery = Stop(order, Point("B"), "delivery")

    route = start.evaluate((pickup, delivery))

    assert route is not None
    assert len(route) == 2
    assert pickup in route
    assert delivery in route
    assert tuple(route) == (pickup, delivery)
    assert route.stops == (pickup, delivery)
    assert route.distance == 5

    assert route.times == (3, 10)  # Xuất phát phút 3, đến B phút 8 và chờ đến phút 10.

    # Xem trước tuyến không làm xe di chuyển hay đổi trạng thái đơn.
    assert len(start) == 0
    assert start.times == ()
    assert start.distance == 0
    assert order.status == Order.PENDING
    assert start.vehicle.position == Point("K")


def test_split() -> None:
    start = make_route()
    first = Order("1", 5, Point("A"), (0, 3))
    second = Order("2", 4, Point("C"), (10, 12), Point("B"))

    # initial chứa pickup first, còn lại ở remaining.
    initial, remaining = start.split((first, second))

    assert initial is not None
    assert initial.stops == (Stop(first, Point("K"), "pickup"),)
    assert len(remaining) == 2
    assert remaining[0] == (Stop(first, Point("A"), "delivery"),)

    pickup = Stop(second, Point("B"), "pickup")
    delivery = Stop(second, Point("C"), "delivery")
    assert remaining[1] == (pickup, delivery)


def test_partial_route() -> None:
    start = make_route()
    order = Order("1", 5, Point("A"), (0, 3))  # Tuyến chỉ có pickup.
    pickup = Stop(order, Point("K"), "pickup")

    assert start.evaluate((pickup,)) is None
    assert start.evaluate((pickup,), partial=True) is not None
    assert start.evaluate((pickup, pickup), partial=True) is None


def test_delivery_before_pickup() -> None:
    start = make_route()
    order = Order("1", 1, Point("B"), (0, 10))
    delivery = Stop(order, Point("B"), "delivery")

    # Giao đơn khi chưa lấy lên xe.
    assert start.evaluate((delivery,), partial=True) is None


def test_late_delivery() -> None:
    start = make_route()
    order = Order("1", 1, Point("B"), (0, 4))
    pickup = Stop(order, Point("K"), "pickup")
    delivery = Stop(order, Point("B"), "delivery")

    # Từ K đến B mất 5 phút, quá hạn giao ở phút thứ 4.
    assert start.evaluate((pickup, delivery)) is None


def test_route_capacity() -> None:
    start = make_route()
    first = Order("1", 5, Point("A"), (0, 20))
    second = Order("2", 4, Point("C"), (10, 20), Point("B"))
    k = Stop(first, Point("K"), "pickup")
    a = Stop(first, Point("A"), "delivery")
    b = Stop(second, Point("B"), "pickup")
    c = Stop(second, Point("C"), "delivery")

    # Xe chỉ chở được 5 kg nên phải giao đơn đầu trước khi lấy thêm 4 kg.
    assert start.evaluate((k, b, a, c)) is None

    route = start.evaluate((k, a, b, c))
    assert route is not None
    assert route.distance == 8
    assert route.times == (0, 2, 5, 10)
