"""Kiểm tra các loại xe, tải trọng và danh sách đơn được phân công."""

from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone, Motorbike, Truck, Vehicle
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location

LOC_K = Location("K", "Kho K", 0.0, 0.0)
LOC_A = Location("A", "Điểm A", 2.0, 0.0)
LOC_B = Location("B", "Điểm B", 5.0, 0.0)


def test_polymorphism() -> None:
    fleet: list[Vehicle] = [Motorbike("M", LOC_K), Truck("T", LOC_K), Drone("D", LOC_K)]

    # Với quãng đường 20 km, chi phí tương ứng và thời gian tương ứng.
    assert [vehicle.kind() for vehicle in fleet] == ["Motorbike", "Truck", "Drone"]
    assert [vehicle.calculate_cost(20) for vehicle in fleet] == [60000, 200000, 100000]
    assert [vehicle.calculate_travel_time(20) for vehicle in fleet] == [30, 40, 20]


def test_capacity() -> None:
    drone = Drone("D", LOC_K)

    assert drone.can_carry(5)
    assert not drone.can_carry(5, 1)  # Thêm 5 kg vào 1 kg có sẵn trả về False.
    assert not drone.can_carry(6)


def test_orders_are_copied() -> None:
    drone = Drone("D", LOC_K)
    order = Order("1", 3, LOC_B, (0, 10))
    orders = [order]

    drone.assign_orders(orders, 0)  # Giao orders cho Drone.
    orders.clear()  # Xóa list gốc bên ngoài

    assert drone.orders == (order,)  # Kiểm tra defensive copy, vẫn còn order của Drone.
    assert not drone.is_available()


def test_travel_distance() -> None:
    graph = Graph()
    for loc in (LOC_K, LOC_A, LOC_B):
        graph.add_location(loc)
    graph.add_edge("K", "A", 4.0)
    graph.add_edge("A", "B", 3.0)
    graph.add_edge("K", "B", 9.0)
    fleet: list[Vehicle] = [Motorbike("M", LOC_K), Truck("T", LOC_K), Drone("D", LOC_K)]

    assert [vehicle.travel_distance(graph, LOC_K, LOC_B) for vehicle in fleet] == [
        7.0,
        7.0,
        5.0,
    ]  # Motorbike và Truck trả về đường bộ ngắn nhất, Drone bay thẳng.
