"""Kiểm thử SimulationStatistics cho thống kê quãng đường, chi phí và đơn hàng."""

import pytest

from delivery_sim.common.exceptions import SimulationError
from delivery_sim.logistics.dispatcher import Dispatcher
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone, Motorbike
from delivery_sim.map.location import Location
from delivery_sim.map.map_manager import MapManager
from delivery_sim.map.warehouse import Warehouse
from delivery_sim.simulation.statistics import SimulationStatistics


def build_simple_map() -> MapManager:
    manager = MapManager()
    manager.add_location(Location("K", "Kho K", 0.0, 0.0))
    manager.add_location(Location("A", "Điểm A", 3.0, 0.0))
    manager.add_location(Location("B", "Điểm B", 6.0, 0.0))
    graph = manager.get_graph()
    graph.add_edge("K", "A")
    graph.add_edge("A", "B")
    manager.add_warehouse(Warehouse("WH1", graph.get_location("K"), 20.0))
    return manager


@pytest.mark.parametrize("bad_time", [-1.0, float("nan"), float("inf")])
def test_invalid_end_time_raises(bad_time: float) -> None:
    with pytest.raises(SimulationError):
        SimulationStatistics([], [], [], end_time=bad_time)


def test_empty_statistics() -> None:
    stats = SimulationStatistics([], [], [], end_time=10.0)
    summary = stats.generate_summary()
    assert stats.end_time == 10.0
    assert summary == {
        "end_time_min": 10.0,
        "total_distance_km": 0.0,
        "total_cost_vnd": 0.0,
        "total_orders": 0,
        "delivered_orders": 0,
        "late_orders": 0,
        "unassigned_orders": 0,
        "vehicles": [],
    }
    assert "0/0 đơn giao" in str(stats)


def test_statistics_summary_and_vehicle_breakdown() -> None:
    manager = build_simple_map()
    graph = manager.get_graph()
    bike = Motorbike("M1", graph.get_location("K"))
    idle_drone = Drone("D1", graph.get_location("K"))

    o1 = Order("O1", 5.0, graph.get_location("A"), (0, 10))
    o2 = Order("O2", 5.0, graph.get_location("B"), (0, 15))
    unassigned_order = Order("O3", 50.0, graph.get_location("A"), (0, 12))

    plans, unassigned = Dispatcher(manager).dispatch(
        [o1, o2, unassigned_order], [bike, idle_drone], now=0.0
    )
    assert unassigned == [unassigned_order]

    # Mô phỏng giao xong O1 đúng hạn, giao O2 trễ 1 phút (sau 15 phút).
    for i, stop in enumerate(plans[0].route):
        bike.move(stop.location)
        t = plans[0].route.times[i]
        if stop.action == "pickup":
            stop.order.set_status(Order.PICKED_UP, t)
        elif stop.order is o2:
            stop.order.set_status(Order.DELIVERED, 16.0)
        else:
            stop.order.set_status(Order.DELIVERED, t)

    stats = SimulationStatistics(
        plans, [o1, o2, unassigned_order], [bike, idle_drone], end_time=16.0
    )
    summary = stats.generate_summary()

    assert summary["total_distance_km"] == pytest.approx(6.0)
    assert summary["total_cost_vnd"] == pytest.approx(18000.0)
    assert summary["total_orders"] == 3
    assert summary["delivered_orders"] == 2
    # O2 giao lúc 16 > 15 và O3 chưa giao lúc end_time=16 > 12 -> 2 đơn trễ
    assert summary["late_orders"] == 2
    assert summary["unassigned_orders"] == 1
    assert summary["vehicles"] == [
        {
            "vehicle_id": "D1",
            "kind": "Drone",
            "trips": 0,
            "orders_count": 0,
            "distance_km": 0.0,
            "cost_vnd": 0.0,
        },
        {
            "vehicle_id": "M1",
            "kind": "Motorbike",
            "trips": 1,
            "orders_count": 2,
            "distance_km": 6.0,
            "cost_vnd": 18000.0,
        },
    ]
    assert "SimulationStatistics(" in repr(stats)


def test_vehicle_not_in_fleet_list_still_counted() -> None:
    """Nếu truyền assignments có xe chưa liệt kê trong vehicles, vẫn thống kê đúng."""
    manager = build_simple_map()
    graph = manager.get_graph()
    drone = Drone("D9", graph.get_location("K"))
    order = Order("O1", 1.0, graph.get_location("A"), (0, 10))
    plans, _ = Dispatcher(manager).assign_orders([order], [drone])

    stats = SimulationStatistics(plans, [order], [], end_time=5.0)
    vstats = stats.get_vehicle_statistics()
    assert len(vstats) == 1
    assert vstats[0]["vehicle_id"] == "D9"
    assert vstats[0]["distance_km"] == pytest.approx(3.0)
    assert vstats[0]["cost_vnd"] == pytest.approx(15000.0)
