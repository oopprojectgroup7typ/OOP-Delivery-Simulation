from dataclasses import dataclass

import pytest

from delivery_sim.common.exceptions import DispatchError, InvalidLocationError
from delivery_sim.logistics.dispatcher import Dispatcher
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone, Motorbike, Truck
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location
from delivery_sim.map.map_manager import MapManager
from delivery_sim.map.warehouse import Warehouse
from delivery_sim.routing.algorithms import CheapestInsertion

POSITIONS = {"K": 0.0, "A": 2.0, "B": 5.0, "C": 8.0, "W": 10.0}


def Point(loc_id: str) -> Location:
    return Location(loc_id, f"Điểm {loc_id}", POSITIONS.get(loc_id, 0.0), 0.0)


@dataclass
class FakeWarehouse:
    """Kho giả phục vụ unit test Dispatcher."""

    point: Location
    active: bool = True
    blocked: str = ""

    def get_location(self) -> Location:
        return self.point

    def is_available(self) -> bool:
        return self.active

    def can_serve(self, destination: Location) -> bool:
        return self.blocked != destination.id


class FakeMapManager:
    """Bộ quản lý bản đồ giả gồm 5 điểm K–A–B–C–W và 2 kho K, W."""

    def __init__(self) -> None:
        self.graph = Graph()
        for loc_id in POSITIONS:
            self.graph.add_location(Point(loc_id))
        for a, b in [("K", "A"), ("A", "B"), ("B", "C"), ("C", "W")]:
            self.graph.add_edge(a, b)
        self.warehouses = [
            FakeWarehouse(self.graph.get_location("K")),
            FakeWarehouse(self.graph.get_location("W")),
        ]

    def get_graph(self) -> Graph:
        return self.graph

    def get_warehouses(self) -> list[FakeWarehouse]:
        return self.warehouses.copy()


def test_preview_then_dispatch() -> None:
    truck = Truck("T", Point("K"))
    order = Order("O", 4, Point("B"), (12, 15), Point("A"))

    dispatcher = Dispatcher(FakeMapManager(), CheapestInsertion())
    # Chỉ xem thử assign đơn thế nào.
    preview, pending = dispatcher.assign_orders([order], [truck])
    assert order.status == Order.PENDING and truck.orders == () 

    # Chốt chuyến trùng với lộ trình xem thử.
    assignments, unassigned = dispatcher.dispatch([order], [truck])
    assert pending == unassigned == []
    assert preview[0].route.stops == assignments[0].route.stops

    plan = assignments[0]
    assert plan.route.times == (4, 12)
    assert plan.route.distance == 5 and plan.cost == 50000
    assert plan.orders[0].status == Order.ASSIGNED
    assert not truck.is_available()

    # Xe chạy qua từng điểm dừng.
    for i, stop in enumerate(plan.route):
        truck.move(stop.location)
        status = Order.PICKED_UP if stop.action == "pickup" else Order.DELIVERED
        stop.order.set_status(status, plan.route.times[i])

    assert truck.is_available() and order.is_delivered()
    assert truck.position == Point("B")


def test_multiple_warehouses() -> None:
    manager = FakeMapManager()
    vehicles = [Drone("D1", Point("K")), Drone("D2", Point("W"))]
    order = Order("O", 1, Point("C"), (0, 20))

    dispatcher = Dispatcher(manager)
    assignments, _ = dispatcher.assign_orders([order], vehicles)
    plan = assignments[0]
    # Chọn warehouse D2 gần hơn.
    assert plan.vehicle is vehicles[1] and plan.warehouse is manager.warehouses[1]

    # Nếu đóng kho D2 thì tự chuyển sang D1.
    manager.warehouses[1].active = False
    assignments, _ = dispatcher.assign_orders([order], vehicles)
    assert assignments[0].vehicle is vehicles[0]

    # CHặn luôn điểm giao C ở kho còn lại
    manager.warehouses[0].blocked = "C"
    assert dispatcher.assign_orders([order], vehicles) == ([], [order])


def test_overload_and_unreachable() -> None:
    manager = FakeMapManager()
    vehicle = Motorbike("M", Point("K"))
    manager.graph.remove_edge("B", "C")
    manager.graph.remove_edge("C", "W")

    orders = [
        Order("1", 20, Point("A"), (0, 30)),
        Order("2", 20, Point("B"), (0, 30)),
        Order("3", 5, Point("C"), (0, 30)),
    ]

    _, unassigned = Dispatcher(manager).dispatch(orders, [vehicle])

    assert vehicle.orders == (orders[0],) # Đơn 1 được nhận
    assert unassigned == orders[1:] # Đơn 2 quá tải, Đơn 3 không thể tới C vì xóa cạnh.

    for order in unassigned:
        assert order.status == Order.PENDING


def test_fallback_warehouse() -> None: 
    """Tự chuyển sang kho tiếp theo khi kho trước không còn hợp lệ."""
    manager = FakeMapManager()
    manager.graph.remove_edge("K", "A")

    first = Motorbike("M1", Point("K"))
    second = Motorbike("M2", Point("W"))

    order = Order("O", 1, Point("A"), (0, 15))
    plans, pending = Dispatcher(manager).dispatch([order], [first, second])

    assert pending == [] and first.orders == ()
    assert plans[0].vehicle is second and second.orders == (order,)
    assert plans[0].route.distance == 8


def test_shortest_road_distance() -> None:
    """Tuyến qua A dài 7 km, ngắn hơn đường trực tiếp K đến B dài 9 km."""
    manager = FakeMapManager()
    graph = manager.get_graph()
    graph.remove_edge("K", "A")
    graph.add_edge("K", "A", 4.0)
    graph.add_edge("K", "B", 9.0)

    vehicle = Motorbike("M", graph.get_location("K"))
    order = Order.from_dict(
        {"order_id": "O", "weight": 1, "delivery_id": "B", "time_window": [0, 11]},
        graph,
    )

    plans, pending = Dispatcher(manager).dispatch([order], [vehicle])
    assert pending == []
    assert plans[0].route.distance == 7
    assert plans[0].route.times == (0, 10.5)
    assert plans[0].cost == 21000
    # Đi qua A, không dừng nên stops chỉ có K và B.
    assert [stop.location.id for stop in plans[0].route] == ["K", "B"]


@pytest.fixture
def sample_map() -> FakeMapManager:
    return FakeMapManager()


def test_unknown_location(sample_map: FakeMapManager) -> None:
    vehicle = Drone("D", Point("K"))
    order = Order("O", 1, Point("UNKNOWN"), (0, 10))

    with pytest.raises(InvalidLocationError, match="UNKNOWN"):
        Dispatcher(sample_map).dispatch([order], [vehicle])
    assert order.status == Order.PENDING and vehicle.orders == ()


def test_duplicate_vehicle_id(sample_map: FakeMapManager) -> None:
    fleet = [Drone("D", Point("K")), Drone("D", Point("W"))]
    order = Order("O", 1, Point("A"), (0, 10))

    with pytest.raises(DispatchError):
        Dispatcher(sample_map).dispatch([order], fleet)
    assert order.status == Order.PENDING


@pytest.mark.parametrize(
    ("now", "accepted"),
    [(5, True), (6, False), (16, False)],
)
def test_delivery_time_range(
    sample_map: FakeMapManager, now: float, accepted: bool
) -> None:
    order = Order("1", 4, Point("B"), (12, 15), Point("A"))
    truck = Truck("T", Point("K"))

    dispatcher = Dispatcher(sample_map)
    assignments, _ = dispatcher.assign_orders([order], [truck], now)
    assert bool(assignments) == accepted


def test_busy_vehicle() -> None:
    bike = Motorbike("V", Point("K"))
    order = Order("1", 1, Point("A"), (0, 10))

    dispatcher = Dispatcher(FakeMapManager())
    dispatcher.dispatch([order], [bike])

    other = Order("2", 1, Point("A"), (0, 10))
    assert dispatcher.dispatch([other], [bike]) == ([], [other])


def test_choose_cheaper_vehicle() -> None:
    order = Order("1", 1, Point("A"), (0, 10))
    bike = Motorbike("V", Point("K"))

    assignments, _ = Dispatcher(FakeMapManager()).dispatch(
        [order], [Drone("D", Point("K")), bike]
    )
    assert assignments[0].vehicle is bike


def test_two_vehicles() -> None:
    fleet = [Drone("K1", Point("K")), Drone("W1", Point("W"))]
    first = Order("1", 5, Point("A"), (0, 2))
    second = Order("2", 5, Point("C"), (0, 2))

    orders = [first, second]
    plans, pending = Dispatcher(FakeMapManager(), optimize=False).dispatch(
        orders, fleet
    )

    # Chia đều mỗi xe mỗi đơn.
    assert not pending
    assert [plan.vehicle for plan in plans] == fleet
    assert plans[0].orders == (first,) and plans[1].orders == (second,)

    for plan in plans:
        assert plan.route.distance == 2
    for order in orders:
        assert order.status == Order.ASSIGNED


def test_new_trip_after_delivery() -> None:
    manager = FakeMapManager()
    truck = Truck("T", Point("K"))
    dispatcher = Dispatcher(manager)

    first = Order("O1", 4, Point("B"), (0, 15))
    plans, pending = dispatcher.dispatch([first], [truck], now=0)
    assert pending == [] and len(plans) == 1

    for i, stop in enumerate(plans[0].route):
        truck.move(stop.location)
        status = Order.PICKED_UP if stop.action == "pickup" else Order.DELIVERED
        stop.order.set_status(status, plans[0].route.times[i])

    assert truck.is_available() and truck.position == Point("B")

    # Xe đang ở B (không phải kho), nhận chuyến mới lấy hàng từ kho gần hơn (W).
    second = Order("O2", 4, Point("C"), (15, 30))
    plans2, pending2 = dispatcher.dispatch([second], [truck], now=10)

    assert pending2 == [] and len(plans2) == 1
    assert plans2[0].warehouse is manager.warehouses[1]
    assert [stop.location.id for stop in plans2[0].route] == ["W", "C"]
    assert plans2[0].route.distance == 7
    assert plans2[0].route.times == (20, 24)
    assert plans2[0].cost == 70000

    for i, stop in enumerate(plans2[0].route):
        truck.move(stop.location)
        status = Order.PICKED_UP if stop.action == "pickup" else Order.DELIVERED
        stop.order.set_status(status, plans2[0].route.times[i])

    assert truck.is_available() and truck.position == Point("C")

    # Tiếp tục nhận chuyến có điểm lấy hàng riêng.
    third = Order("O3", 4, Point("A"), (30, 50), Point("B"))
    plans3, pending3 = dispatcher.dispatch([third], [truck], now=24)

    assert pending3 == [] and len(plans3) == 1
    assert [stop.location.id for stop in plans3[0].route] == ["B", "A"]
    assert plans3[0].route.distance == 6
    assert plans3[0].route.times == (30, 36)


def test_drone_straight_flight() -> None: 
    """Drone bay thẳng theo khoảng cách Euclid, dù xóa cạnh đồ thị."""
    manager = FakeMapManager()
    manager.graph.remove_edge("B", "C")
    manager.graph.remove_edge("C", "W")

    drone = Drone("D1", Point("K"))
    order = Order("O1", 1, Point("C"), (0, 10))

    plans, pending = Dispatcher(manager).dispatch([order], [drone])
    assert pending == []
    assert plans[0].route.distance == 8
    assert plans[0].route.times == (0, 8)

    weighted = FakeMapManager()
    graph = weighted.get_graph()
    graph.remove_edge("K", "A")
    graph.add_edge("K", "A", 4.0)
    graph.add_edge("K", "B", 9.0)

    drone2 = Drone("D2", graph.get_location("K"))
    order2 = Order("O2", 1, graph.get_location("B"), (0, 5))
    
    plans2, pending2 = Dispatcher(weighted).dispatch([order2], [drone2])
    assert pending2 == []
    assert plans2[0].route.distance == 5
    assert plans2[0].route.times == (0, 5)
    assert plans2[0].cost == 25000


def test_real_warehouse_and_map_manager() -> None:
    """Dispatcher hoạt động trực tiếp với Warehouse và MapManager thật."""
    manager = MapManager()
    for loc_id in POSITIONS:
        manager.add_location(Point(loc_id))
    graph = manager.get_graph()
    for a, b in [("K", "A"), ("A", "B"), ("B", "C"), ("C", "W")]:
        graph.add_edge(a, b)

    wh_k = Warehouse("WH1", graph.get_location("K"), service_radius_km=6.0)
    wh_w = Warehouse(
        "WH2", graph.get_location("W"), service_radius_km=10.0, available=False
    )
    manager.add_warehouse(wh_k)
    manager.add_warehouse(wh_w)

    drone = Drone("D1", graph.get_location("K"))
    near = Order("O1", 1, graph.get_location("B"), (0, 15))
    far = Order("O2", 1, graph.get_location("C"), (0, 15))

    plans, unassigned = Dispatcher(manager).dispatch([near, far], [drone])
    assert len(plans) == 1
    assert plans[0].warehouse is wh_k
    assert plans[0].orders == (near,)
    assert unassigned == [far]
